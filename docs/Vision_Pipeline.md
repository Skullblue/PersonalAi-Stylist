# Vision Pipeline
## Personal AI Stylist — v2 (Image AI)

**Document version:** 1.0
**Date:** June 30, 2026
**Derived from:** PRD_AI_Stylist_v1.md §11 (Future Features), AI_Architecture.md (CKPL precedent), schema.sql
**Status:** Design draft — v2 scope, not yet approved for build (v1 is still the active build target)
**Author:** AI Engineering Team (Claude) on behalf of Product Owner

---

## 1. Purpose

Define the complete pipeline that takes a user-uploaded clothing photo and produces a structured `wardrobe_items` row (category, color, pattern, material, sleeve length, fit, season, brand, style) automatically, with a per-field confidence score — extending v1's manual-entry-only wardrobe (FR-2.1) without requiring a schema rewrite.

This document does **not** authorize implementation. Per project standing rules, v1 must reach build-confirmed status first; this is recorded now because it was requested, not because v2 is starting.

---

## 2. Design Constraints (inherited, not re-litigated)

| Constraint | Source |
|---|---|
| Free/open-source models only; no paid API without explicit confirmation | NFR-2 |
| Must run acceptably on Victus D16, i5, GTX 1650, 4GB VRAM | NFR-6 |
| Every automated value must be traceable/explainable, not a black box | NFR-7 |
| No code without confirmed plan | Standing project rule |

**Key difference from the CKPL/LLM reasoning layer:** the v1 LLM reasoning layer was deliberately pushed to free-tier *cloud* (OpenRouter) because a capable conversational LLM doesn't fit in 4GB VRAM. Vision models for detection/classification are a different weight class — several of the models below run comfortably **locally**, which is actually the better fit here: images never need to leave the machine, and there's no cloud rate-limit risk for what could be a bulk wardrobe-photographing session.

---

## 3. Pipeline Overview

```
Photo upload
   │
   ▼
Stage 1 — Preprocessing (orientation, resize, EXIF strip)
   │
   ▼
Stage 2 — Background removal / garment isolation
   │
   ▼
Stage 3 — Garment detection & category classification
   │
   ▼
Stage 4 — Attribute extraction (color, pattern, material, sleeve length, fit, season, style)
   │
   ▼
Stage 5 — Brand detection (best-effort, low-confidence expected)
   │
   ▼
Stage 6 — Confidence aggregation & review routing
   │
   ▼
Stage 7 — Write to wardrobe_items (auto-fill if confident, queue for confirm if not)
```

Every stage outputs **(value, confidence)** pairs, never just a value — this is what keeps the system explainable per NFR-7 and lets low-confidence fields be flagged for a one-tap human confirmation instead of silently guessing.

---

## 4. Stage-by-Stage Design

### Stage 1 — Preprocessing
- Auto-rotate via EXIF orientation tag, then strip EXIF (privacy — phone photos carry GPS by default).
- Resize/normalize to a model-friendly resolution (e.g. longest side 1024px) — keeps VRAM use predictable across all downstream models.
- Reject blurry/unusable uploads early via a simple Laplacian-variance blur check (cheap, no model needed) rather than wasting a detection pass on an unusable image.

### Stage 2 — Background Removal / Garment Isolation
**Model: `rembg` (U2-Net based) or Segment Anything Model (SAM / SAM-2, ViT-B checkpoint)**

- **Why:** flat-lay or worn-garment photos typically have background clutter (bed, floor, hanger). Isolating the garment improves every downstream stage's accuracy — especially color extraction, which is otherwise easily corrupted by background pixels.
- **Why `rembg` as the default, SAM as fallback for complex shots:** `rembg`'s U2-Net is tiny (~4-5M params), runs in under a second on CPU even, and is purpose-built for exactly this (product/clothing photo background removal). SAM-2 (ViT-B, ~94M params) is more general and accurate on cluttered or worn-on-body shots but heavier — reserve it for cases where `rembg`'s output mask looks suspicious (e.g. low mask confidence or implausible area ratio).
- **VRAM:** both fit comfortably in 4GB; SAM ViT-B is the larger of the two at roughly 1-2GB in fp16.

### Stage 3 — Garment Detection & Category Classification
**Model: YOLOv8 (small/nano variant) fine-tuned on DeepFashion2, or DeepFashion2's reference Mask R-CNN baseline**

- **Why YOLOv8n/s:** fast, small (nano ~3M params), well-documented, easy to fine-tune, and there are existing DeepFashion2-trained checkpoints in the open-source community covering the project's category list (shirts, pants, jackets, etc.) reasonably well out of the box — meaning a full from-scratch fine-tune isn't necessarily required to get started, only category-list alignment/fine-tuning for categories like watches/bracelets/rings/sunglasses/bags/hats, which standard fashion-detection datasets (DeepFashion2) don't cover well since they're accessory-focused rather than garment-focused.
- **Accessory gap — explicit limitation:** DeepFashion2 and most open fashion-detection datasets focus on garments, not accessories. Watches, rings, chains, sunglasses, etc. will likely need either (a) a separate lightweight classifier fine-tuned on a smaller accessory dataset, or (b) lower automated confidence + more manual confirmation for those categories in v2's first release. Flagging this now so it isn't assumed solved.
- **Output:** bounding box + category label + detection confidence. This confidence becomes the gate for whether category is auto-filled or left for manual selection.

### Stage 4 — Attribute Extraction
This stage splits into sub-tasks, deliberately using different tools for different attribute types rather than one model trying to do everything:

**4a. Color — algorithmic, not a model**
- K-means clustering (k=2-3) on the masked (background-removed) garment pixels, in LAB color space (perceptually closer to human color judgment than RGB).
- Dominant cluster → matched against the existing `color_synonyms` lookup table (already in `schema.sql`) to map to a canonical stored color name — reusing the exact mechanism v1 already built for search, instead of inventing a second color system.
- **Why not a model here:** color extraction from a clean, segmented image is a solved, deterministic problem — using an LLM or classifier would add cost and unpredictability for zero accuracy gain over k-means + LAB distance.

**4b. Pattern, Material, Fit, Sleeve Length, Style, Season — visual attribute classifier**
**Model: Fashion-CLIP (CLIP fine-tuned on fashion product data) used zero-shot, or a lightweight fine-tuned multi-label head on top of frozen CLIP image embeddings**

- **Why Fashion-CLIP over generic CLIP:** generic CLIP (OpenAI ViT-B/32) understands "a photo of a striped shirt" reasonably, but Fashion-CLIP was specifically trained on fashion product image-text pairs, giving materially better zero-shot accuracy on pattern (striped/plaid/floral/solid), material (denim/leather/cotton/wool), and fit (slim/regular/oversized) — exactly the attribute set needed here.
- **Why zero-shot first, fine-tune later:** zero-shot CLIP-style classification (compare image embedding against a fixed set of text-prompt embeddings like "a photo of a plaid shirt") needs zero training data to start, which matters a lot before any of your own wardrobe photos exist as training examples. Once enough confirmed/corrected items accumulate (user corrections become labels), a small fine-tuned classification head can be trained on top of frozen CLIP embeddings for a real accuracy bump — this is a natural, low-cost upgrade path, not a v2-day-one requirement.
- **Season inference is a special case:** season isn't always visually obvious from fabric alone (a black T-shirt could be any season). Treat season as a **suggested default with low confidence**, not a confident auto-fill, and bias toward "All-Season" when uncertain rather than guessing wrong.

### Stage 5 — Brand Detection (best-effort)
**Approach: OCR on logo/tag region via PaddleOCR or EasyOCR, not a dedicated brand-classifier model**

- **Why OCR instead of a brand-recognition model:** training/maintaining a closed-set brand classifier means re-training every time a new brand needs support — open-ended and high-maintenance. OCR reading visible text (tags, woven logos with text) is more general and free, at the cost of missing logo-only brands (e.g. Nike swoosh with no text in frame).
- **Expectation-setting:** this stage should be explicitly framed to the user as low-confidence/best-effort. Brand is an optional field in the schema already (`brand VARCHAR(100) NULL`) — this stage should rarely, if ever, auto-fill it with high confidence; it's a "we think this might say X, confirm?" suggestion, not an authoritative value.

### Stage 6 — Confidence Aggregation & Review Routing
Every field carries its own confidence score (not a single blended "image confidence"), because a photo can have a very confident category detection and a low-confidence material guess simultaneously — collapsing that into one number would hide exactly the kind of per-field traceability NFR-7 requires.

| Confidence band | Behavior |
|---|---|
| High (e.g. ≥0.85) | Auto-filled, shown to user as already-set but editable |
| Medium | Pre-filled but visually flagged ("AI suggested — please confirm") |
| Low | Left blank, field highlighted as "couldn't determine, please fill in" |

Exact thresholds are a tuning-phase decision, not fixed here — flagging this the same way SRS open questions were handled, so it isn't silently assumed.

### Stage 7 — Write to `wardrobe_items`
- High/medium-confidence fields populate the existing `wardrobe_items` columns directly (no schema change required — `fabric`, `pattern`, `fit`, `style`, `material`, `season`, `brand` already all exist as nullable columns in `schema.sql`).
- A new lightweight tracking concern emerges here that **does** need a small schema addition when v2 is actually scoped: per-field provenance (was this value AI-detected-and-confirmed, AI-detected-and-overridden, or manually entered?) — useful both for explainability and for building the future fine-tuning dataset mentioned in Stage 4b. Flagged for the v2 schema design phase, not added speculatively now.

---

## 5. Recommended Model Stack — Summary

| Task | Model | Why this one |
|---|---|---|
| Background removal | `rembg` (U2-Net) | Tiny, fast, purpose-built for product/clothing photos; CPU-viable |
| Background removal (fallback, complex shots) | SAM-2 (ViT-B) | More accurate on cluttered/worn-on-body images; still fits in 4GB VRAM |
| Garment detection + category | YOLOv8n/s fine-tuned on DeepFashion2 | Small, fast, fine-tunable, existing fashion-domain checkpoints available |
| Pattern / material / fit / style / sleeve length | Fashion-CLIP (zero-shot, later fine-tuned head) | Domain-tuned on fashion product data; zero-shot needs no training data to start |
| Color | K-means in LAB space + existing `color_synonyms` table | Deterministic, free, reuses v1's existing color infrastructure |
| Brand | PaddleOCR / EasyOCR on tag/logo region | General-purpose, free, no closed-set retraining needed; explicitly best-effort |

All models above are open-source, runnable without paid API calls, and fit within 4GB VRAM individually (not necessarily all loaded simultaneously — pipeline should load/unload sequentially per stage to stay within budget, especially if SAM-2 fallback triggers).

---

## 6. Explicit Limitations (recorded now, not discovered later)

1. **Accessories (watches, rings, chains, sunglasses, bags, hats) are weakly supported** by garment-focused detection datasets — expect lower auto-fill confidence and more manual confirmation for these categories at first.
2. **Brand detection is best-effort only** — logo-only brands without visible text will not be detected; this is a "nice if it works" field, not a reliable one.
3. **Season is inherently ambiguous from a single photo** for many garments — biased toward "All-Season" + low confidence rather than false precision.
4. **No fine-tuning on day one** — zero-shot Fashion-CLIP is the v2 launch approach; a fine-tuned attribute head is a flagged future upgrade once enough confirmed/corrected wardrobe data exists, consistent with the project's existing "no fine-tuning until there's a real reason" stance from `AI_Architecture.md`.
5. **This pipeline assumes single-garment-per-photo uploads** (per PRD's "flat-lay style" framing in FR-9.3). Multi-garment photos (e.g. an outfit photo) would need Stage 3's detector to return multiple boxes and route each to its own wardrobe entry — workable, but adds a disambiguation UI step not designed here.

---

## 7. Relationship to Existing Documents

- Does not modify v1 scope, schema, or the CKPL recommendation architecture — vision output simply becomes another way to populate `wardrobe_items`, alongside v1's manual entry form.
- Consistent with `AI_Architecture.md`'s general philosophy: use the simplest deterministic tool for each well-defined sub-task (k-means for color, OCR for text) and reserve learned models for tasks that genuinely need them (detection, visual attribute classification) — rather than one large model doing everything end-to-end.
- No conflict with NFR-2 (free/open-source), NFR-6 (hardware fit), or NFR-7 (explainability) as currently designed.

---

## 8. Approval

**Status: Design draft, recorded per request. Not approved for implementation — v1 must reach confirmed build status first, per standing project rules. No code to be written from this document until v2 is formally opened and this design is explicitly confirmed.**
