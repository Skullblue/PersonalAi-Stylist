# Recommendation Engine Design
## Personal AI Stylist — v1 (Local-First MVP)

**Document version:** 1.0
**Date:** July 3, 2026
**Derived from:** PRD_AI_Stylist_v1.md, SRS_AI_Stylist_v1.md, Architecture.md, AI_Architecture.md, Flowchart.md, Mermaid_Diagrams.md, schema.sql
**Status:** Design draft — no code in this document, awaiting confirmation before implementation
**Author:** AI Engineering Team (Claude) on behalf of Product Owner

---

## 1. Purpose

`AI_Architecture.md` already decided **what kind of system** produces recommendations (the CKPL workflow, not an agent/RAG/fine-tune). This document is the next layer down: **exactly how Layers 1–3 turn a wardrobe + context into a ranked, scored, explainable list of outfits.** It defines candidate generation, every hard filter, every scoring formula, how scores combine, how learning adjusts weights, and how the final number traces back to a human-readable reason (NFR-7).

No architecture decisions are reopened here — this document operates strictly inside the CKPL pipeline already confirmed.

---

## 2. Where This Fits

```
Request → [Step 0: Candidate Generation] → [Layer 1: Constraint Engine] →
[Layer 2: Fashion Knowledge Engine] → [Layer 3: Personalization Layer] →
[Layer 4: LLM — language only] → Ranked outfits, logged as suggested
```

Layers 1–3 are the subject of this document. Layer 4 is out of scope here — it only phrases what Layers 1–3 already decided (per `Flowchart.md` and the class diagram in `Mermaid_Diagrams.md`).

---

## 3. Inputs to the Engine

| Input | Source | Used in |
|---|---|---|
| Wardrobe items (active, owned) | `wardrobe_items`, `wardrobe_item_tags` | Step 0, Layer 1 |
| Item condition (Clean / In Laundry / Needs Repair / Donated) | `wardrobe_items.condition_status` | Layer 1 |
| Season / occasion tags per item | `wardrobe_items.season`, `.occasion` | Layer 1 |
| Live or overridden weather | Open-Meteo, or `weather_override` in request | Layer 1, Layer 2 |
| Occasion / dress code for this request | Request `occasion_override`, or inferred default | Layer 1 |
| User profile (body shape, skin tone, colors to avoid, preferred fits) | `user_profile` (decrypted at app layer) | Layer 1, Layer 2 |
| Repeat-avoidance cooldown | `user_settings.repeat_avoidance_days` | Layer 3 |
| Outfit history (suggested vs. worn) | `outfits`, `confirmed_worn_at` | Layer 3 |
| Explicit + implicit feedback | `feedback` | Layer 3 (via learned weights) |
| Current weight per factor | `preference_weights` (latest row per factor) | Layer 3 |
| Favorite-level flags | `wardrobe_items.favorite_level` | Layer 3 |

Chat history is **never** an input to scoring (SRS-FR-6.3) — only the current request's structured fields are.

---

## 4. Step 0 — Candidate Outfit Generation

Before any filtering or scoring, the engine needs a bounded set of *candidate* outfits to evaluate — combinatorics across a full wardrobe (e.g. 40 tops × 15 bottoms × 10 shoes × accessories) can explode quickly, so generation is structured, not brute-forced blindly.

**Outfit slot model** (an outfit is a set of filled slots, not a fixed-length list):

| Slot | Required? | Example categories |
|---|---|---|
| Top | Required (unless a Suit/one-piece fills both) | Shirts, T-Shirts, Hoodies |
| Bottom | Required (unless a Suit/one-piece fills both) | Pants, Jeans, Trousers, Shorts |
| Footwear | Required | Shoes, Sneakers, Boots |
| Outerwear | Optional, weather-dependent | Jackets |
| Accessory (0–N) | Optional | Watches, Belts, Bags, Sunglasses, Hats, Bracelets, Rings, Chains |

**Generation order (cheapest filters first, to prune before combining):**
1. Pull only `is_active = TRUE` items.
2. Apply the item-level parts of Layer 1 (condition, season, occasion tag) **per item**, before combining — this shrinks each slot's candidate pool first.
3. Combine remaining items slot-by-slot into full outfit candidates (Top × Bottom × Footwear, then Outerwear/Accessories layered on).
4. Cap total candidates evaluated per request (e.g. top-N per slot by favorite_level/recency as a pre-filter) if the combinatorial count is large — exact cap is a tuning-phase constant, not fixed here (see Section 12, open question).

Only after this pruned candidate set exists do Layers 1 (outfit-level rules)–3 run.

---

## 5. Layer 1 — Constraint Engine (Hard Filters, Pass/Fail Only)

Layer 1 never scores — every rule is binary. An outfit that fails any rule is discarded before Layer 2 ever sees it. This is deliberate: styling *quality* (Layer 2) should never be able to compensate for an outfit that is factually impossible or inappropriate.

| Rule | Logic | Source |
|---|---|---|
| Item availability | `condition_status = 'Clean'` and `is_active = TRUE` for every item in the outfit | SRS-FR-4.5 |
| Season match | Item's `season` is the current season or `'All-Season'` | PRD §3.3 |
| Weather compatibility | Item's season/fabric weight class is compatible with fetched (or overridden) temperature/condition band — e.g. shorts excluded below a cold threshold, heavy jacket excluded above a warm threshold | SRS-FR-5.x |
| Occasion / dress code match | Item's `occasion` tag matches the requested occasion (or a compatible broader category, e.g. "Business Casual" items are valid for a "Casual" request but not vice versa — directionality is a tuning decision, see Section 12) | SRS-FR-4.5 |
| Colors-to-avoid exclusion | Item's `color` (resolved through `color_synonyms`) is not in `user_profile.colors_to_avoid` | PRD §FR-3.1 |
| Slot completeness | Outfit has at minimum Top + Bottom (or Suit) + Footwear filled | Section 4 |
| No duplicate slot conflict | Not more than one item per exclusive slot (e.g. not two tops) | Section 4 |

**Weather override behavior:** if `weather_override` is present in the request (e.g. "I feel cold today"), it replaces the fetched Open-Meteo value for this rule only, for this request only — never persisted (SRS-FR-4.6).

Outfits surviving every rule above proceed to Layer 2. If zero candidates survive, see Section 11 (Edge Cases).

---

## 6. Layer 2 — Fashion Knowledge Engine (Weighted Scoring)

Each surviving candidate outfit is scored on five sub-factors. Each sub-factor produces a normalized score in **[0, 1]**; these are not yet personalized (that's Layer 3) — this layer represents codified, universal styling knowledge, the same for every user.

| Factor | Method | How it's computed |
|---|---|---|
| Color Harmony | Rule-based color-wheel logic | Convert each item's canonical color to a hue value; classify the outfit's color relationship as monochromatic, analogous, complementary, triadic, or neutral-anchored (using a lookup, extending `color_synonyms`). Each relationship type has a base score (e.g. neutral-anchored and analogous score high by default; high-contrast complementary scores high *if* deliberate, low if accidental/clashing — determined by hue-distance thresholds, not guesswork) |
| Skin Undertone Matching | Lookup table | `user_profile.skin_tone` maps to an undertone category (warm / cool / neutral); each undertone maps to a set of flattering vs. muddying colors; score reflects how many outfit items fall in the flattering set |
| Body Proportion | Rule-based silhouette guidance | `user_profile.body_shape` (e.g. Rectangle, Pear/Triangle, Inverted Triangle, Hourglass, Oval/Apple) maps to a small rule set per shape (e.g. "balance shoulders and hips," "define the waist," "avoid boxy layering on top of an already broad silhouette"); outfit's silhouette (fit values of top/bottom, layering) is scored against the applicable rules for the user's shape |
| Layering Logic | Rule-based | Checks garment order makes physical/thermal sense (base → mid → outer), that layered pieces don't conflict in bulk/fabric weight, and that layering matches the weather band from Layer 1 |
| Fabric / Pattern Compatibility | Rule-based | Penalizes clashing bold patterns worn together (unless one is small-scale/subtle), and flags formality mismatches between fabrics (e.g. denim paired with formal suiting fabric) |

**Layer 2 sub-score combination:** the five factors are averaged (or weighted — see Section 12 open question on whether Layer 2 itself needs internal weights, or is treated as equally-weighted "objective" styling knowledge, with all personalization deferred entirely to Layer 3) into a single `layer2_score ∈ [0,1]` per outfit.

---

## 7. Layer 3 — Personalization Layer (Weighted, Learning)

This is where the *same* outfit can score differently for different users, and differently for the same user over time, without touching Layers 1–2's logic at all.

### 7.1 Personalization factors

| Factor (`preference_weights.factor_name`) | Signal source | What it captures |
|---|---|---|
| `color_harmony` | Re-weight of Layer 2's color score | How much *this user* cares about color harmony vs. other factors |
| `comfort` | `user_profile.style_preferences`, fit history | Preference for looser/structured fits, certain fabrics |
| `style_goals` | `user_profile.fashion_goals` | Nudges toward outfits matching stated goals (e.g. "look more formal") |
| `confidence` | `user_profile.confidence_level` | Items/combinations the user has rated highly get a boost proportional to stated confidence in that style |
| `favorite_items` | `wardrobe_items.favorite_level` | Outfits containing higher `favorite_level` items score higher |
| `favorite_combinations` | Repeated positive feedback on the *same* item pairing | If a specific item pairing has been explicitly liked or frequently confirmed-worn, that pairing gets a direct boost, independent of individual item scores |
| `feedback_explicit` | `feedback` where `type='explicit'` | Ratings/reactions feed weight adjustment (SRS-FR-7.3) |
| `feedback_implicit` | `feedback` where `type='implicit'` | Selected-vs-ignored signal, weighted more lightly than explicit feedback |
| `repeat_avoidance` | `outfits.confirmed_worn_at` + `user_settings.repeat_avoidance_days` | **Penalty**, not a boost — outfits worn within the cooldown window are down-ranked or excluded (configurable per Architecture.md §6: default 5 days) |

Every factor above corresponds 1:1 to a row family in `preference_weights` (`user_id`, `factor_name`, `weight_value`, `source`, `created_at`) — this is why the schema is append-only: each learning update is a new weighted snapshot, never an overwrite, preserving full audit history (SRS-FR-7.6).

### 7.2 Weight learning rule

- Weights start at a sensible default set (`source='auto'`, seeded at onboarding).
- Per SRS-FR-7.3 and the resolved threshold in `Architecture.md` §6: **3 negative signals on the same factor within a rolling 30-day window** trigger a measurable downward adjustment to that factor's weight.
- Positive signals (explicit likes, confirmed-worn selections) incrementally reinforce the relevant factor's weight upward, at a slower rate than negative adjustments decay it — intentional asymmetry, since one bad outfit shouldn't be over-corrected for, but consistent good signal should compound.
- Manual overrides (SRS-FR-7.4) insert a `source='manual'` row and are used immediately; "Reset to Learned Preferences" (SRS-FR-7.5) inserts a new `source='auto'` row copying the last clean auto snapshot — it does not delete manual history, preserving the audit trail.

### 7.3 Repeat-avoidance mechanics

Not a soft score reduction alone — it's a two-tier rule:
1. **Hard exclusion** if the *exact same item combination* was confirmed worn within the cooldown window.
2. **Soft penalty** if a *highly overlapping* combination (e.g. same top + different bottom) was recently worn, to encourage variety without being overly rigid — penalty magnitude is a tuning constant (Section 12).

---

## 8. Score Combination Formula

```
layer2_score   = average(color_harmony, skin_tone, body_proportion, layering, fabric_pattern)   ∈ [0,1]

layer3_adjustment =
      Σ (factor_score_i × weight_i)             for boost factors
    − (repeat_avoidance_penalty)                 for repeat-avoidance
    where weight_i comes from the user's latest preference_weights row per factor

final_score = normalize( layer2_score × Σ(applicable Layer-2-related weights)
                        + layer3_adjustment ) × 100
```

- `final_score` is stored in `outfits.score` (`DECIMAL(6,2)`), on a 0–100 scale for human readability in the UI.
- Weights are normalized so they sum to 1 across all *active* factors for a given request, preventing score inflation as more factors get non-zero weights over time.
- Ties are broken by favorite-item count, then by least-recently-suggested (not just least-recently-worn), to keep rotation feeling fresh even among un-worn suggestions.

---

## 9. Worked Example

**Request:** "What should I wear today?" — Business Casual, 18°C, light rain (Open-Meteo).
**User:** Body shape = Rectangle, undertone = Cool, `colors_to_avoid = ["Neon Green"]`.

**Candidate outfit A:** Navy shirt (Business Casual, Clean, All-Season) + Grey trousers (Business Casual, Clean, All-Season) + Brown leather loafers + Navy light jacket.

1. **Layer 1:** All items Clean, occasion matches, season matches, no colors-to-avoid present, weather band (18°C + rain) permits a light jacket and closed shoes → **passes**.
2. **Layer 2:**
   - Color harmony: Navy + Grey + Brown = neutral-anchored, low-clash → 0.85
   - Skin undertone: Navy and Grey both flatter a cool undertone → 0.80
   - Body proportion: Rectangle shape benefits from structured shoulders (shirt) and straight trouser leg — matches → 0.75
   - Layering: Light jacket appropriate for 18°C + rain, correct base→outer order → 0.90
   - Fabric/pattern: All solids, no clash, formality-consistent → 0.95
   - `layer2_score` = average(0.85, 0.80, 0.75, 0.90, 0.95) = **0.85**
3. **Layer 3:** User's current weights: `color_harmony=0.30`, `comfort=0.20`, `favorite_items=0.15`, `style_goals=0.15`, `confidence=0.10`, `repeat_avoidance` active. Navy shirt has `favorite_level=5`. No recent repeat conflict.
   - Weighted boost ≈ (0.85 × 0.30) + (0.9 comfort-fit-score × 0.20) + (1.0 favorite × 0.15) + (0.7 style-goal-match × 0.15) + (0.8 confidence-alignment × 0.10) = 0.255 + 0.18 + 0.15 + 0.105 + 0.08 = **0.77**
   - No repeat-avoidance penalty (not worn in the last 5 days).
4. **Final score:** normalized combination → **87.4 / 100** (matches the example already shown in `SRS_AI_Stylist_v1.md` §5.4's sample response — consistent numbering, not coincidental).

This candidate would rank in the top 2–3 returned for a default request (SRS-FR-4.2).

---

## 10. Explainability — "Why this one?" Mapping

Per NFR-7 and SRS-FR-4.4, the reasoning shown on demand is **not** LLM-generated content deciding *what* mattered — it's the actual stored numbers, phrased by Layer 4. The `reasoning_snapshot` JSON on the `outfits` row captures exactly what fed the score:

```json
[
  { "factor": "color_harmony", "layer": 2, "raw_score": 0.85, "weight": 0.30, "explanation_hint": "neutral-anchored navy/grey/brown pairing" },
  { "factor": "favorite_items", "layer": 3, "raw_score": 1.0, "weight": 0.15, "explanation_hint": "navy shirt is a 5/5 favorite" },
  { "factor": "repeat_avoidance", "layer": 3, "penalty": 0.0, "explanation_hint": "not worn in the last 5 days" }
]
```

Layer 4 (LLM) is only permitted to turn this structured array into natural sentences — it cannot introduce a factor that isn't in the array, and it cannot change the numbers (structural enforcement already specified in `Architecture.md` §3 and `Mermaid_Diagrams.md` §3).

---

## 11. Edge Cases & Fallbacks

| Case | Behavior |
|---|---|
| Zero candidates survive Layer 1 | Return a clear message identifying which rule caused the widest exclusion (e.g. "12 items excluded — In Laundry"), not a silent empty result |
| Fewer valid outfits than `requested_count` | Return the maximum available and state the shortfall explicitly (SRS-FR-4.3) — never pad with rule-violating combinations |
| Weather API unreachable | Fall back to last-known weather, flagged in the response (SRS-NFR-10) |
| No `preference_weights` rows yet (new user) | Use system default weights (`source='auto'`, seeded at onboarding) — never an unweighted/equal-blend fallback, so the audit trail always has a defined starting point |
| Profile incomplete (skin tone / body shape missing) | Layer 2 skips the sub-factors that depend on missing fields (does not zero them out or guess) and re-normalizes the remaining sub-factors' average — flagged in the response per the onboarding-gate decision in `Architecture.md` §6 |

---

## 12. Open Questions (Flagging Before Implementation)

1. **Fashion trend awareness:** the original project brief lists "current fashion trends" as a recommendation factor. Per `PRD_AI_Stylist_v1.md` §11 and `AI_Architecture.md` §6, trend awareness is explicitly a **v3** feature (requires a live, shifting external corpus — a genuinely different architecture, RAG over fashion feeds, not the CKPL scoring model above). **This document does not include a trend factor in v1 scoring**, consistent with existing scope decisions. Flagging directly: if trend-awareness is wanted sooner, that's a scope change to the PRD, not something this document should quietly add as a fake/static factor.
2. **Layer 2 internal weighting:** are the five Layer 2 sub-factors equally averaged (as designed above), or should some (e.g. color harmony) count more than others even before personalization? Currently treated as equal, universal "styling knowledge."
3. **Occasion directionality:** should a "Business Casual"-tagged item be valid for a stricter "Casual" request (broader-to-narrower), and not the reverse? Needs a concrete compatibility table, not just an example.
4. **Candidate cap:** what's the actual pre-filter cap per slot before combinatorics run, for wardrobes large enough to make full enumeration slow?
5. **Soft repeat-avoidance penalty magnitude:** how much should a highly-overlapping (not identical) recent outfit be down-ranked, as a specific number, not just "some penalty"?

These mirror the open-question pattern already used in `SRS_AI_Stylist_v1.md` §10 — recorded, not silently assumed.

---

## 13. Relationship to Existing Documents

- Operates entirely inside the CKPL architecture confirmed in `PRD_AI_Stylist_v1.md` §3.3, `Architecture.md` §3, and justified against alternatives in `AI_Architecture.md`.
- Directly implements `SRS_AI_Stylist_v1.md` §4.4 (SRS-FR-4.x) and §7 (NFR-7).
- Every factor named here maps to an existing column: `preference_weights.factor_name`, `outfits.score`, `outfits.reasoning_snapshot`, `wardrobe_items.favorite_level`, `wardrobe_items.condition_status` — **no schema changes required** (`schema.sql` is unchanged by this document).
- Consistent with the sequence diagram in `Mermaid_Diagrams.md` §2 (weights fetched after Layer 2 scoring, before Layer 3 re-rank).

---

## 14. Approval

**Status: Design draft — recommendation-engine scoring logic fully specified. No code to be written until the open questions in Section 12 are answered and this document is explicitly confirmed, per standing project rules.**
