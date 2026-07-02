# Software Requirements Specification (SRS)
## Personal AI Stylist — v1 (Local-First MVP)

**Document version:** 1.0
**Date:** June 28, 2026
**Derived from:** PRD_AI_Stylist_v1.md (v1.0, approved)
**Status:** Draft — Phase 2 (System Design), awaiting confirmation
**Format:** Hybrid IEEE 830 structure, trimmed for single-developer/single-user v1 scope

---

## Document Control

| Field | Value |
|---|---|
| Project | Personal AI Stylist |
| Phase | v1 — Local-First MVP |
| Author | AI Engineering Team (Claude) on behalf of Product Owner |
| Source document | PRD_AI_Stylist_v1.md |
| Traceability | Every requirement below carries an ID (`SRS-FR-x.x` / `SRS-NFR-x`) traceable back to the PRD's FR/NFR numbering. New IDs introduced here (not in the PRD) are marked **[NEW]**. |

---

## 1. Introduction

### 1.1 Purpose
This SRS translates the approved PRD into precise, verifiable, implementation-ready requirements: functional behavior, data contracts, API shapes, and acceptance criteria. It is the contract between "what we agreed to build" (PRD) and "what gets coded" (implementation). No feature is implemented unless it traces to a requirement in this document or an approved revision of it.

### 1.2 Scope
Covers v1 only: manual wardrobe entry, user profile, the CKPL recommendation pipeline, hybrid dashboard+chat UI, auth, feedback learning, outfit history. Image AI (v2) and capsule/travel/shopping/trend/try-on features (v3) are explicitly out of scope — see Section 9.

### 1.3 Intended Audience
Single developer (product owner) and any future contributor or AI engineering assistant working on this codebase. Written to be unambiguous enough for direct implementation, not just discussion.

### 1.4 Definitions, Acronyms, Abbreviations

| Term | Meaning |
|---|---|
| CKPL | Constraint → Knowledge → Personalization → LLM (the 4-layer recommendation pipeline) |
| FR / NFR | Functional / Non-Functional Requirement |
| GWT | Given/When/Then acceptance criteria format |
| Suggested outfit | An outfit returned by the recommendation engine, not yet confirmed as worn |
| Worn outfit | An outfit explicitly confirmed by the user as actually worn |
| Implicit feedback | Behavioral signal (selection, ignoring) inferred without an explicit rating |

### 1.5 References
- PRD_AI_Stylist_v1.md (v1.0)

---

## 2. Overall Description

### 2.1 Product Perspective
Standalone, locally-hosted, single-user web application (Dockerized FastAPI + MySQL + React) with two outbound cloud dependencies: OpenRouter (LLM reasoning, free-tier) and Open-Meteo (weather, free, keyless). A free-tier transactional email provider handles password reset. No other external dependency.

### 2.2 Product Functions (Summary)
1. Authenticate a single user (commercial-ready multi-user schema underneath).
2. Manage a structured wardrobe (CRUD + natural-language search).
3. Maintain a style/body profile.
4. Generate explainable outfit recommendations via the 4-layer CKPL pipeline.
5. Fetch and allow conversational override of weather.
6. Provide a persistent chat interface for styling queries.
7. Record explicit/implicit feedback and auto-tune personalization weights.
8. Track outfit history (suggested vs. worn) to prevent repetition.

### 2.3 User Classes
Single class in v1: **Owner/Admin user** (full access to own data). Schema design anticipates a future **Standard User** class for multi-tenant v2+, but no role-based access control (RBAC) logic is built in v1 beyond `user_id` scoping.

### 2.4 Operating Environment
- Host: Ubuntu (developer's Victus D16, i5, GTX 1650 4GB VRAM) — GPU not used for inference.
- Runtime: Docker + docker-compose, local network only.
- Browser: any modern evergreen browser (Chrome/Firefox/Edge) on desktop and mobile (for phone image capture).

### 2.5 Design and Implementation Constraints
- No local LLM inference (hardware-insufficient); all generative reasoning via OpenRouter free-tier models.
- MySQL is the system of record; images are filesystem blobs referenced by path, never stored as binary in the DB.
- All tables carry `user_id` from day one, even though v1 is single-user, to avoid a v2 schema rewrite.
- No paid service may be integrated without explicit, separate confirmation from the product owner.

### 2.6 Assumptions and Dependencies
- OpenRouter free-tier models remain available and adequate; architecture assumes model-swappability, not a specific model.
- Open-Meteo remains free and keyless.
- User has a stable home network for phone-to-laptop image upload.
- Single user, single location at a time (no multi-location weather context in v1).

---

## 3. System Architecture (Reference)

Full diagrams (ER, sequence, class, architecture, flowcharts) are tracked separately per PRD Section 8 and will be appended to this SRS as Section 12 once produced. Architecture decision summary (CKPL 4-layer pipeline, hybrid local-cloud deployment, MySQL+FastAPI+React+Docker stack) is inherited unchanged from PRD Sections 3.1–3.3 and is not repeated here in full; this SRS assumes that architecture as a constraint on all requirements below.

---

## 4. Functional Requirements

Each requirement: **ID | Statement | Priority | Acceptance Criteria (GWT)**. Priority: **M**=Must, **S**=Should, **C**=Could (MoSCoW), all v1 items are M unless noted.

### 4.1 Authentication (SRS-FR-1.x)

**SRS-FR-1.1** — Email + password signup and login. (M)
- *GWT:* Given a new email not in the system, when the user submits a valid email + password (min. policy met), then an account is created and the user is logged in with a session/JWT issued.
- *GWT:* Given an existing email, when signup is attempted with that email, then the system rejects it with a clear "email already registered" error (no account enumeration leakage beyond this single explicit case, per product owner's UX choice for a single-user app).

**SRS-FR-1.2** — Passwords stored hashed (bcrypt or equivalent), never plain text. (M)
- *GWT:* Given any password is set or changed, when it is persisted, then only a bcrypt (or equivalent, cost factor ≥ 10) hash is stored — verified by inspecting the DB column directly during testing.

**SRS-FR-1.3** — Password reset via email. (M)
- *GWT:* Given a registered email, when the user requests a reset, then a single-use, time-limited (≤30 min) token is emailed via the configured free-tier provider, and submitting a new password with a valid unexpired token successfully updates the password hash.
- *GWT:* Given an expired or already-used token, when reset is attempted, then the request is rejected and no password change occurs.

**SRS-FR-1.4** — `user_id` FK present on all relevant tables from day one. (M) — *Design constraint, verified at schema review, not user-facing behavior.*

### 4.2 Wardrobe Management (SRS-FR-2.x)

**SRS-FR-2.1** — Add item with minimal required fields (Category, Photo, Color, Season/Occasion). (M)
- *GWT:* Given the minimal fields are filled and a photo attached, when the user saves, then the item is created and appears in the wardrobe list within the same session.

**SRS-FR-2.2** — Schema supports full optional field set (Fabric, Texture, Fit, Brand, Style, Pattern, Condition, Purchase Date, Favorite Level, Tags, Material). (M)
- *GWT:* Given an item exists, when the user opens "edit," then all optional fields are presented and may be left blank without validation error.

**SRS-FR-2.3** — Edit/enrich any field at any time without restructuring. (M)
- *GWT:* Given an item with only minimal fields, when the user adds a brand and fabric later, then the update persists without affecting other fields or requiring item re-creation.

**SRS-FR-2.4** — Extensible category list (≥20 named categories, see PRD §FR-2.4). (M)
- *GWT:* Given the category list is stored as data (not hardcoded enum in business logic), when a new category is added via the category table/config, then it becomes selectable in the UI without a code deployment.

**SRS-FR-2.5** — Image upload via phone (home network browser), laptop file upload, direct camera capture. (M)
- *GWT:* Given the user is on the home network on a phone browser, when they open the add-item form, then they can capture a photo directly and upload it successfully.

**SRS-FR-2.6** — Images stored on filesystem; MySQL stores only path/reference. (M)
- *GWT:* Given an image is uploaded, when inspecting the `wardrobe_items` row, then the `image_path` column contains a filesystem-relative path only, and the binary file exists at `/wardrobe_images/user_{id}/...`.

**SRS-FR-2.7** — Natural-language wardrobe search. (M)
- *GWT:* Given wardrobe items exist, when the user asks "show my black shirts" in chat, then the system returns exactly the items matching category=Shirt AND color≈black, with no items outside that filter.

### 4.3 User Profile (SRS-FR-3.x)

**SRS-FR-3.1** — Onboarding captures core fields: Height, Weight, Body Shape, Skin Tone, Preferred Fits, Colors to Avoid. (M)
- *GWT:* Given a new user has not completed onboarding, when they reach the dashboard, then they are prompted to complete these core fields before receiving a recommendation (recommendations may be blocked or degraded gracefully until then — see open question in Section 10).

**SRS-FR-3.2** — Extended optional fields enrichable later. (M)
- *GWT:* Given onboarding is complete, when the user visits "Profile," then all extended fields (measurements, hair/eye color, face shape, age, gender, style/budget prefs, favorite brands, lifestyle, profession, weather preference, confidence level, fashion goals) are editable individually, with no forced "complete all" gate.

### 4.4 Outfit Recommendation (SRS-FR-4.x)

**SRS-FR-4.1** — Recommends only owned items unless shopping explicitly requested (v3 feature, gated off in v1). (M)
- *GWT:* Given any outfit recommendation request in v1, when results are returned, then every item referenced has a corresponding `wardrobe_items` row owned by the requesting user — zero externally-sourced items.

**SRS-FR-4.2** — Default/general query returns 2–3 ranked options. (M)
- *GWT:* Given the user asks "what should I wear today?", when the CKPL pipeline completes, then between 2 and 3 outfit options are returned, ranked by total score descending.

**SRS-FR-4.3** — Specific quantity requests honored. (M)
- *GWT:* Given the user asks "generate 5 outfits," when sufficient valid combinations exist after Layer 1 filtering, then exactly 5 are returned; if fewer than 5 valid combinations exist, then the system returns the maximum available and states the shortfall explicitly rather than padding with invalid combinations.

**SRS-FR-4.4** — "Why this one?" toggle, hidden by default. (M)
- *GWT:* Given an outfit recommendation is displayed, when the user has not clicked "Why this one?", then no reasoning text is shown; when clicked, then the reasoning naming the specific weighted factors (from Layers 2–3) that drove the ranking is displayed.

**SRS-FR-4.5** — Recommendations factor in the full listed context set (weather, occasion, dress code, color harmony, contrast, layering, body proportion, skin tone, personal preferences, comfort, laundry/condition, repeat-history, season, accessories, footwear). (M)
- *GWT:* Given an item is marked "in laundry" (condition flag), when recommendations are generated, then that item is excluded from all outfit options until the flag is cleared.
- *GWT:* Given an outfit was marked "worn" within the configured cool-down window (default value TBD — see open question), when new recommendations are generated, then that exact combination is deprioritized/excluded per the repeat-avoidance rule.

**SRS-FR-4.6** — Conversational weather override for current session/request. (M)
- *GWT:* Given auto-fetched weather says 24°C, when the user states "I feel cold today," then the Constraint Engine uses the user-stated condition (not the auto-fetched one) for that request only, without persisting the override to future sessions.

### 4.5 Weather Integration (SRS-FR-5.x)

**SRS-FR-5.1** — Auto-detect location, fetch live weather via Open-Meteo. (M)
- *GWT:* Given the user has granted/has a stored location, when a recommendation is requested, then current temperature and condition are fetched from Open-Meteo and passed into Layer 1 with no manual entry required.

**SRS-FR-5.2** — Conversational override without dedicated UI control. (M)
- *Covered by SRS-FR-4.6 GWT above; no separate UI element required by design.*

### 4.6 Chat Interface (SRS-FR-6.x)

**SRS-FR-6.1** — Natural-language interaction for wardrobe queries and outfit requests. (M)
- *GWT:* Given the chat input, when the user types any of the example query patterns from PRD §"natural language search" list, then a relevant structured response (not a generic fallback) is returned.

**SRS-FR-6.2** — Chat history persists across sessions. (M)
- *GWT:* Given a user logs out and back in, when they open chat, then prior messages are visible in chronological order.

**SRS-FR-6.3** — AI reasoning relies on structured CKPL output, not raw chat memory, as the recommendation input. (M)
- *GWT:* Given a long unrelated chat history exists, when a new recommendation is requested, then the recommendation output is identical to what it would be with empty chat history (excluding any explicit in-message override like FR-4.6) — i.e., chat history is not silently injected as hidden ranking input.

### 4.7 Feedback & Learning (SRS-FR-7.x)

**SRS-FR-7.1** — Explicit feedback (ratings/reactions) on recommended outfits. (M)
- *GWT:* Given a recommended outfit card, when the user taps a rating/reaction control, then a `feedback` row is created with type=explicit and the given value.

**SRS-FR-7.2** — Implicit feedback (selected vs. ignored) tracked automatically. (M)
- *GWT:* Given 3 outfit options are shown and the user marks one "worn," when feedback is processed, then the worn option is logged as positive implicit signal and the other two as neutral/ignored — without requiring any explicit user action on the ignored ones.

**SRS-FR-7.3** — Personalization weights auto-adjust from both feedback types over time. (M)
- *GWT:* Given a pattern of repeated negative feedback on a specific color across ≥N occurrences (N to be defined in tuning phase), when the Personalization Layer recalculates, then that color's weight measurably decreases in subsequent rankings.

**SRS-FR-7.4** — Manual weight adjustment supported. (M)
- *GWT:* Given the weights settings panel, when the user manually changes a weight value and saves, then a new `preference_weights` row is created with source=manual and it is used in the next recommendation.

**SRS-FR-7.5** — "Reset to Learned Preferences" reverts manual changes. (M)
- *GWT:* Given manual weight changes have been made, when the user clicks "Reset to Learned Preferences," then the active weight set reverts to the last snapshot with source=auto, and a new audit row records the reset event.

**SRS-FR-7.6** — Weight changes stored with timestamps (audit trail). (M)
- *GWT:* Given any weight change (auto or manual), when persisted, then a new row is appended to `preference_weights` (never an in-place update) with a timestamp, preserving full history.

### 4.8 Outfit History (SRS-FR-8.x)

**SRS-FR-8.1** — Every recommended outfit auto-logged as "suggested" with timestamp. (M)
- *GWT:* Given any outfit is returned to the user, when the response is generated, then an `outfits` row is created with status=suggested and created_at set, with no user action required.

**SRS-FR-8.2** — Separate manual "Confirm I wore this" action. (M)
- *GWT:* Given a suggested outfit, when the user clicks "Confirm I wore this," then the row's status updates to worn (or a new linked event is created — implementation detail for design phase) and this is distinguishable from "suggested" in all history views.

**SRS-FR-8.3** — Both signals used for repeat-avoidance and feedback learning. (M)
- *Covered by SRS-FR-4.5 and SRS-FR-7.2 GWTs above.*

### 4.9 UI Model — Hybrid (SRS-FR-9.x)

**SRS-FR-9.1** — Visual dashboard for wardrobe/profile management. (M)
- *GWT:* Given the user navigates to the dashboard, when wardrobe items exist, then they are browsable/filterable visually (grid view, category filter) without requiring chat.

**SRS-FR-9.2** — Chat interface for outfit requests/styling questions. (M)
- *Covered by SRS-FR-6.1.*

**SRS-FR-9.3** — Outfit cards show real photos (flat-lay), not rendered try-on mockups. (M)
- *GWT:* Given an outfit recommendation, when displayed, then each item shown is the user's actual uploaded photo, with no AI-generated or composited "worn" image present in v1.

---

## 5. External Interface Requirements (API Specifications)

Base URL (local): `http://localhost:8000/api/v1`
Auth: Bearer JWT in `Authorization` header for all endpoints except `/auth/*`.
All timestamps: ISO 8601 UTC. All monetary/measurement fields: numeric, units documented per field.

### 5.1 Auth

**POST /auth/signup**
```json
// Request
{ "email": "user@example.com", "password": "string (min 8 chars)" }
// 201 Response
{ "user_id": 1, "email": "user@example.com", "access_token": "jwt...", "token_type": "bearer" }
// 409 Response (email exists)
{ "error": "email_already_registered" }
```

**POST /auth/login**
```json
// Request
{ "email": "user@example.com", "password": "string" }
// 200 Response
{ "user_id": 1, "access_token": "jwt...", "token_type": "bearer" }
// 401 Response
{ "error": "invalid_credentials" }
```

**POST /auth/password-reset/request**
```json
// Request
{ "email": "user@example.com" }
// 200 Response (always 200 to avoid enumeration, per security best practice — flagged for confirmation, see Section 10)
{ "message": "If this email exists, a reset link has been sent." }
```

**POST /auth/password-reset/confirm**
```json
// Request
{ "token": "string", "new_password": "string (min 8 chars)" }
// 200 Response
{ "message": "password_updated" }
// 400 Response
{ "error": "invalid_or_expired_token" }
```

### 5.2 Wardrobe

**POST /wardrobe/items** (multipart/form-data — includes image file)
```json
// Required fields: category, color, season_or_occasion, image (file)
// Optional fields: fabric, texture, fit, brand, style, pattern, condition,
//   purchase_date, favorite_level, tags[], material
// 201 Response
{
  "id": 101, "user_id": 1, "category": "Shirt", "color": "Black",
  "image_path": "/wardrobe_images/user_1/101.jpg",
  "season": "All-Season", "occasion": "Business Casual",
  "fabric": null, "fit": null, "brand": null, "style": null,
  "pattern": null, "condition": "Clean", "purchase_date": null,
  "favorite_level": null, "tags": [], "material": null,
  "created_at": "2026-06-28T10:00:00Z"
}
```

**GET /wardrobe/items?category=&color=&search=&page=&page_size=**
```json
// 200 Response
{ "items": [ { "...item fields as above..." } ], "total": 47, "page": 1, "page_size": 20 }
```

**PATCH /wardrobe/items/{id}** (partial update, any subset of fields)
```json
// Request
{ "brand": "Uniqlo", "fabric": "Cotton" }
// 200 Response — full updated item object
```

**DELETE /wardrobe/items/{id}**
```json
// 204 No Content
```

**POST /wardrobe/search** (natural-language search)
```json
// Request
{ "query": "show my black shirts" }
// 200 Response
{ "matched_items": [ "...item objects..." ], "interpreted_filter": { "category": "Shirt", "color": "Black" } }
```

### 5.3 Profile

**GET /profile**
```json
// 200 Response
{
  "user_id": 1, "height_cm": 178, "weight_kg": 75, "body_shape": "Rectangle",
  "skin_tone": "Medium-Warm", "preferred_fits": ["Slim", "Regular"],
  "colors_to_avoid": ["Neon Green"],
  "shoulder_cm": null, "waist_cm": null, "chest_cm": null,
  "hair_color": null, "eye_color": null, "face_shape": null,
  "age": null, "gender": null, "style_preferences": [],
  "budget_preferences": null, "favorite_brands": [], "lifestyle": null,
  "profession": null, "weather_preference": null, "confidence_level": null,
  "fashion_goals": []
}
```

**PUT /profile** (full or partial update — upsert semantics)
```json
// Request: any subset of the fields above
// 200 Response: full updated profile object
```

### 5.4 Recommendations

**POST /recommendations**
```json
// Request
{
  "query": "what should I wear today?",
  "requested_count": null,            // null = default 2-3; integer if explicit
  "weather_override": null,           // e.g. {"feels_like": "cold"} or null
  "occasion_override": null           // e.g. "Business Casual" or null
}
// 200 Response
{
  "outfits": [
    {
      "outfit_id": 5001,
      "score": 87.4,
      "items": [ { "...wardrobe item summary..." } ],
      "weather_used": { "temp_c": 24, "condition": "Clear", "source": "open-meteo" },
      "reasoning": null              // populated only when explicitly requested
    }
  ],
  "requested_count_honored": true,
  "shortfall_note": null
}
```

**GET /recommendations/{outfit_id}/reasoning**
```json
// 200 Response
{
  "outfit_id": 5001,
  "reasoning": [
    { "factor": "color_harmony", "weight": 0.8, "explanation": "Navy and white form a high-contrast neutral pairing suited to your skin undertone." },
    { "factor": "personal_preference", "weight": 0.6, "explanation": "You've rated navy items positively 4 times in the last 30 days." }
  ]
}
```

### 5.5 Feedback & History

**POST /feedback**
```json
// Request
{ "outfit_id": 5001, "type": "explicit", "value": "liked" }
// 201 Response — created feedback row
```

**POST /outfits/{id}/confirm-worn**
```json
// 200 Response
{ "outfit_id": 5001, "status": "worn", "confirmed_at": "2026-06-28T18:00:00Z" }
```

**GET /outfits/history?status=&from=&to=**
```json
// 200 Response
{ "outfits": [ { "outfit_id": 5001, "status": "worn", "created_at": "...", "confirmed_at": "..." } ] }
```

### 5.6 Weights

**GET /preferences/weights**
```json
// 200 Response
{ "weights": [ { "factor_name": "color_harmony", "weight_value": 0.8, "source": "auto", "timestamp": "..." } ] }
```

**PUT /preferences/weights**
```json
// Request
{ "factor_name": "comfort", "weight_value": 0.9 }
// 201 Response — new audit row, source forced to "manual" server-side
```

**POST /preferences/weights/reset-to-learned**
```json
// 200 Response — confirms revert, returns new active weight set, source="auto"
```

### 5.7 Chat

**POST /chat/messages**
```json
// Request
{ "message": "what matches my brown loafers?" }
// 200 Response
{ "sender": "ai", "message": "...", "timestamp": "..." }
```

**GET /chat/history?page=&page_size=**
```json
// 200 Response
{ "messages": [ { "sender": "user|ai", "message": "...", "timestamp": "..." } ] }
```

---

## 6. Data Requirements (Summary)

Full column-level schema, types, indexes, and constraints are produced in the dedicated Database Design step (next artifact after this SRS). This SRS fixes the **entity list and required relationships** as a constraint on that design:

`users`, `user_profile` (1:1 with users), `wardrobe_items` (1:many), `outfits` (1:many), `outfit_items` (many:many join), `feedback` (many:1 to outfits), `preference_weights` (1:many, append-only/audit), `chat_history` (1:many).

All tables: `user_id` FK present (NFR-8). All weight and feedback tables: append-only, no destructive updates (SRS-FR-7.6).

---

## 7. Non-Functional Requirements

| ID | Requirement | Verification Method |
|---|---|---|
| SRS-NFR-1 | All code modular, documented, beginner-accessible explanations at major design decisions | Code review checklist |
| SRS-NFR-2 | Free/open-source tools prioritized; paid service requires explicit prior confirmation | Architecture review gate before any new dependency is added |
| SRS-NFR-3 | Local-first storage; architecture supports cloud migration without redesign | Design review: no hardcoded local-only assumptions in data access layer |
| SRS-NFR-4 | Passwords hashed at rest; sensitive profile fields encrypted at rest where feasible | DB inspection; encryption-at-rest config check |
| SRS-NFR-5 | Database accessible only within local Docker network in v1 | Docker network config audit (no published MySQL port to host/public) |
| SRS-NFR-6 | Runs acceptably on target hardware without local GPU inference for LLM tasks | Manual performance test on target machine |
| SRS-NFR-7 | All recommendation reasoning explainable/traceable to weighted factors | "Why this one?" output always references real Layer 2/3 weight values, never freeform LLM invention |
| SRS-NFR-8 | Supports future multi-user productization without full rewrite | Schema review: `user_id` FK present on every relevant table |
| SRS-NFR-9 **[NEW]** | API response times for recommendation requests should complete within a reasonable interactive window even with cloud LLM round-trip | Manual timing test; target threshold to be set in Section 10 |
| SRS-NFR-10 **[NEW]** | Graceful degradation if OpenRouter or Open-Meteo is unreachable | Simulated outage test: system returns Layer 1–3 output with a clear "AI explanation unavailable" / "using last known weather" fallback rather than failing the whole request |

---

## 8. Acceptance Criteria Summary

This SRS is considered **accepted** when:
1. Every SRS-FR-x.x item above has been reviewed and confirmed by the product owner (no silent assumptions remain).
2. The open questions in Section 10 are resolved.
3. The API specs in Section 5 are confirmed as the binding contract for backend/frontend integration.
4. The product owner explicitly approves moving to the Database Design + Diagrams phase.

---

## 9. Out of Scope (v1)

Inherited unchanged from PRD Section 11: Image AI, duplicate detection, capsule wardrobe, packing/travel assistant, shopping suggestions, missing-wardrobe analysis, fashion calendar, trend awareness, virtual try-on. No requirement in this SRS implies any of these are implicitly required for v1 — any code or schema "hook" for them must be explicitly proposed and approved, not assumed.

---

## 10. Open Questions (Must Be Resolved Before Implementation Begins)

1. **Onboarding gate:** Should outfit recommendations be fully blocked until core profile fields (SRS-FR-3.1) are complete, or allowed with a "recommendations may be less accurate" warning?
2. **Repeat-avoidance cool-down:** What is the actual cool-down window (e.g., 3 days? 7 days?) before a worn outfit can be re-suggested? Configurable or fixed for v1?
3. **Password reset email response:** Confirm the "always return 200" anti-enumeration pattern in Section 5.1 is acceptable, given this is currently single-user (enumeration risk is arguably moot today, but matters for future multi-user).
4. **Recommendation response time target:** What's an acceptable max wait (e.g., 3s? 8s?) for a `/recommendations` call including the OpenRouter round-trip, to set SRS-NFR-9 concretely?
5. **Color similarity matching:** For natural-language search ("black shirts"), what's the matching strategy — exact stored color value, or fuzzy/synonym matching (e.g. "charcoal" matches "black" query)? Affects both DB color field design and search logic.
6. **Weight learning trigger threshold (N in SRS-FR-7.3):** What count/frequency of negative signals should trigger a measurable weight shift, to avoid overreacting to one bad rating?
7. **Encryption-at-rest mechanism (NFR-4):** Column-level encryption in MySQL, application-level encryption before insert, or full-disk encryption on the Docker volume? Needs a concrete decision before schema design.

---

## 11. Approval

This SRS is derived directly from the approved PRD with no scope changes — only precision added (acceptance criteria, API contracts, NFR verification methods). It does not proceed to Database Schema / Diagram design until:
- Section 10's open questions are answered, and
- The product owner confirms this SRS as the binding spec.

**Status: Awaiting your review, answers to Section 10, and confirmation to proceed to Phase 3 (Database Schema + Diagrams).**
