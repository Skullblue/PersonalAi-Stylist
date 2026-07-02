# Inconsistency & Missing-Decision Resolutions
## Personal AI Stylist — v1 (Local-First MVP)

**Document version:** 1.0
**Date:** July 3, 2026
**Derived from:** PRD_AI_Stylist_v1.md, SRS_AI_Stylist_v1.md, Architecture.md, Mermaid_Diagrams.md, schema.sql, Recommendation_Engine.md
**Status:** Decision record — resolves all items flagged in the July 3, 2026 consistency review
**Author:** AI Engineering Team (Claude) on behalf of Product Owner

---

## 1. Purpose

A review of the existing document set surfaced 5 internal inconsistencies and 11 missing design decisions that block a clean move into implementation. This document resolves every item explicitly, states the reasoning, and identifies which upstream document each resolution updates. **No code is written here** — per standing project rules, this is a planning artifact awaiting your confirmation like every prior document.

Each item below is numbered to match the original review list for traceability.

---

## 2. Inconsistencies — Resolutions

### 2.1 SRS vs. Architecture status conflict

**Problem:** SRS_AI_Stylist_v1.md is marked "Draft — awaiting confirmation" with 7 unresolved open questions (§10), while Architecture.md — which explicitly derives from the SRS — is marked "Confirmed — ready for implementation planning." A downstream document cannot be more final than its source.

**Resolution:** All 7 SRS open questions were, in fact, answered — but the answers live in Architecture.md §6 ("Resolved Design Decisions Log") instead of being written back into the SRS itself. The fix is procedural, not substantive:

1. Update `SRS_AI_Stylist_v1.md` §10: replace each open question with its resolution, cross-referencing Architecture.md §6 as the source of the decision (see §2.2 below for the encryption item specifically).
2. Change SRS status line to **"Confirmed — v1.1, all Section 10 questions resolved."**
3. Architecture.md's "Confirmed" status remains valid, but its derivation note should read "Derived from SRS_AI_Stylist_v1.md v1.1" (not v1.0), so version numbers track which SRS state each downstream document actually sat on top of.

**Rule going forward:** a document may only be marked "Confirmed" if every document it lists under "Derived from" is itself Confirmed at the version referenced. This becomes a standing checklist item before any status flip.

### 2.2 SRS open question #7 vs. Architecture.md §5 (encryption mechanism)

**Resolution:** Application-level encryption (AES-GCM/Fernet, before INSERT) is confirmed as final — this is already implemented in intent by `schema.sql`'s `*_enc` VARBINARY columns, so re-opening it would contradict a decision the schema already assumes. Folded into SRS §10 per §2.1 above with no change in substance:

> **Resolved:** Application-level encryption (Fernet, AES-128-CBC+HMAC under the hood) applied before INSERT on all `*_enc` columns in `user_profile`. Key stored in an environment variable (`PROFILE_ENCRYPTION_KEY`), never in the repo, DB, or logs. Key rotation is out of scope for v1 (single user, single machine) — flagged as a v2+ concern if multi-user productization proceeds.

### 2.3 ER diagram incomplete

**Problem:** `Mermaid_Diagrams.md`'s ER diagram omits `weight_learning_threshold` and `weight_learning_window_days` from `USER_SETTINGS`, and omits three whole tables that exist in `schema.sql`: `password_reset_tokens`, `color_synonyms`, `wardrobe_item_tags`.

**Resolution:** `schema.sql` is the source of truth (it's the actual DDL); the ER diagram is documentation of it and must be regenerated to match. Corrected entity block and relationships to add:

```mermaid
erDiagram
  USERS ||--o{ PASSWORD_RESET_TOKENS : requests
  WARDROBE_ITEMS ||--o{ WARDROBE_ITEM_TAGS : tagged_with
  CATEGORIES ||--o{ CATEGORIES : groups

  USER_SETTINGS {
    bigint user_id FK
    smallint repeat_avoidance_days
    smallint weight_learning_threshold
    smallint weight_learning_window_days
  }
  PASSWORD_RESET_TOKENS {
    bigint id PK
    bigint user_id FK
    varchar token_hash
    datetime expires_at
    datetime used_at
  }
  COLOR_SYNONYMS {
    bigint id PK
    varchar canonical_color
    varchar synonym
  }
  WARDROBE_ITEM_TAGS {
    bigint item_id FK
    varchar tag
  }
```

**Action:** `Mermaid_Diagrams.md` §1 to be regenerated in full with all 12 tables (not just the 8 currently shown) before Phase 3 diagrams are considered final. `COLOR_SYNONYMS` has no FK relationship to other tables (it's a standalone lookup) — shown unconnected, which is correct, not an omission to "fix" by forcing a relationship.

### 2.4 Recommendation_Engine.md — Layer 2 weighting open question vs. §8 formula

**Problem:** §12 open question #2 asks whether the five Layer 2 sub-factors should be equally averaged or internally weighted, but §8's formula already hard-codes `average(...)`, silently answering the question it claims is still open.

**Resolution:** **Confirmed as equal averaging for v1.** Reasoning: Layer 2 represents "universal styling knowledge" (same for every user, per document intent) — introducing internal weights here would blur the line between Layer 2 (objective) and Layer 3 (personalized), which is the entire point of separating them. If a real need emerges later to say "color harmony matters more than fabric compatibility, universally" — that's still a case for a tunable constant, not per-user weighting, and can be added as a single global config value without restructuring the layer.

**Action:** Remove open question #2 from `Recommendation_Engine.md` §12; add a resolution note in its place referencing this document. No formula change needed — §8 was already correct.

### 2.5 Project_State.md is empty

**Resolution:** This is a process gap, not a design gap, but it blocks continuity across sessions (a standing project requirement). Populate `Project_State.md` now and treat it as a **living document updated at the end of every phase**, not just at project start. Minimum required structure:

```markdown
# Project State — Personal AI Stylist v1

**Last updated:** [date]
**Current phase:** [e.g. "Phase 3 — Database & Diagrams, confirmed. Phase 4 — 
  Implementation Planning, in progress"]

## Confirmed documents (version, date)
- PRD_AI_Stylist_v1.md — v1.0, confirmed 2026-06-28
- SRS_AI_Stylist_v1.md — v1.1, confirmed [pending — see §2.1 above]
- Architecture.md — v1.0, confirmed 2026-06-28
- schema.sql — v1.0, confirmed 2026-06-28
- AI_Architecture.md — v1.0, confirmed 2026-06-29
- Recommendation_Engine.md — v1.0, [pending confirmation]
- Vision_Pipeline.md — v1.0, DESIGN DRAFT ONLY (v2 scope, not build-authorized)

## Open items blocking next phase
[list, pulled from each document's own open-questions section]

## Decisions made this session
[running log]

## Explicitly NOT started
[v2 image AI, v3 features, actual code]
```

**Action:** Create/populate this file immediately; update it as part of the "definition of done" for every future phase, same as the existing documentation-update discipline already practiced for PRD/SRS/Architecture.

---

## 3. Missing Design Decisions — Resolutions

### 3.1 Migration tool

**Decision: Alembic.** Reasoning: it's the standard companion to SQLAlchemy (which FastAPI projects use idiomatically for MySQL access), free/open-source, and — critically for NFR-1 (beginner-accessible) — generates human-readable migration scripts rather than opaque state. `schema.sql` becomes the "initial migration" baseline; all future schema changes go through Alembic revisions from this point forward, never hand-edited DDL.

### 3.2 Docker / docker-compose

**Decision:** A skeleton `docker-compose.yml` with four services — `frontend` (React, Vite dev server or Nginx-served build), `backend` (FastAPI/Uvicorn), `db` (MySQL 8), and a named volume for `/wardrobe_images`. Backend and frontend Dockerfiles use multi-stage builds (build stage + slim runtime stage) to keep images small on a laptop with limited disk. **This skeleton is scaffolding, not yet written** — to be produced as the first concrete artifact of the Implementation Planning phase, after this document is confirmed.

### 3.3 Backend project structure

**Decision:**
- **Dependency management: `uv`.** Faster than pip/poetry, single lockfile, increasingly standard for new Python projects, low learning overhead for a beginner (simpler mental model than Poetry's plugin ecosystem).
- **Package layout** (domain-oriented, matching the CKPL layer boundaries already established in the class diagram):
```
backend/
  app/
    main.py                  # FastAPI app entrypoint
    config.py                 # env var loading (pydantic-settings)
    api/                       # routers: auth, wardrobe, profile, recommendations, feedback, chat
    domain/
      constraint_engine.py
      knowledge_engine.py
      personalization_layer.py
      llm_client.py
    repositories/              # DB access layer (SQLAlchemy)
    models/                    # SQLAlchemy ORM models (mirrors schema.sql)
    schemas/                   # Pydantic request/response models (mirrors SRS §5)
    services/                  # weather_client.py, email_client.py, encryption.py
  alembic/
  tests/
  pyproject.toml
```
- **Env vars** loaded via `pydantic-settings` from a `.env` file (never committed — `.env.example` committed instead), covering: DB credentials, `PROFILE_ENCRYPTION_KEY`, OpenRouter API key, email provider key, JWT secret.

### 3.4 Frontend scaffold

**Decision: Vite + React + TypeScript.** Reasoning: Vite over Create React App (CRA is deprecated/unmaintained); TypeScript over plain JS because the API contracts in SRS §5 are already precisely typed — TS lets those contracts be enforced at compile time, catching integration bugs early, which matters more for a solo developer without a QA team to catch them otherwise.
- **Routing:** React Router.
- **State management:** Start with React Query (server state — wardrobe, profile, recommendations) + local component state; **no global client-state library (Redux/Zustand) unless a real cross-cutting state need emerges.** Matches the project's general "don't add infrastructure the task doesn't need yet" philosophy already used to reject LangGraph/CrewAI for v1 in `AI_Architecture.md`.
- **Component tree:** top-level `Dashboard` (wardrobe grid, profile) and `Chat` views under a shared `AppShell`, mirroring the hybrid UI model in PRD FR-9.

### 3.5 Image serving strategy

**Decision:** Backend serves images directly via a FastAPI static-files mount (`/media/wardrobe_images/...`) backed by the same Docker volume the upload endpoint writes to — not a separate file server. Frontend fetches images via full backend URLs, not by trying to reach the container filesystem directly. This keeps the "images never leave local infra" property intact and requires no new service. When cloud migration happens later (per NFR-3), this mount point is the one place that changes (swap to S3/Cloudinary + signed URLs) — everything else is unaffected, consistent with the "drop-in swap later" intent already stated in Architecture.md §2.

### 3.6 File upload limits

**Decision:**
- Max size: **10 MB per image** (generous for phone-camera photos, small enough to keep the pipeline responsive and disk usage predictable).
- Accepted formats: **JPEG, PNG, HEIC** (HEIC because iPhone camera captures default to it — auto-converted to JPEG server-side on upload so downstream storage/processing stays uniform).
- Server-side compression/resize on ingest: re-encode to a max long-edge of **2000px**, JPEG quality ~85 — keeps stored images sharp enough for the flat-lay display requirement (FR-9.3) without storing unnecessarily huge phone-camera originals.

### 3.7 CORS configuration

**Decision:** FastAPI `CORSMiddleware` allowing the frontend's dev origin (`http://localhost:5173` for Vite dev) and the Docker-network frontend origin in production-local mode, with credentials enabled (for JWT-bearer requests) and methods restricted to the actual set used (GET/POST/PATCH/PUT/DELETE). No wildcard origin, even though this is a local single-user app — good habit for the eventual multi-user productization path (NFR-8).

### 3.8 Logging / monitoring strategy

**Decision:** Python standard `logging` module, structured as JSON lines (via `python-json-logger` or similar), written to stdout (captured by Docker's own log driver — no separate log-shipping infra needed for a single-user local app). Log levels: `INFO` for request lifecycle (recommendation requests, timings), `WARNING` for fallback paths triggered (weather timeout, LLM timeout — both already defined in NFR-10), `ERROR` for unhandled exceptions. **No external monitoring service (e.g. Sentry) in v1** — adds an outbound dependency and, for paid tiers, cost, for a single-user local tool where the developer *is* the on-call engineer. Revisit if/when this productizes to multi-user.

### 3.9 JWT expiry / refresh policy

**Decision:** Access token expiry: **24 hours** (this is a local single-user app the owner uses daily — long-lived tokens minimize friction without meaningful security cost on a machine that's already NFR-5-isolated from the public internet). **No refresh-token flow in v1** — added complexity with low payoff at single-user local scale; re-login after 24h is an acceptable UX cost. Flagged as a required addition (proper refresh tokens, shorter access-token lifetime) before any multi-user/cloud productization, consistent with the Security Model's existing productization note in PRD §9.

### 3.10 Weather auto-detection mechanism

**Decision:** **Browser Geolocation API** (with user permission prompt) as primary, sending `lat/lon` to the backend per request. Fallback: **IP-based geolocation** (a free-tier service, or Open-Meteo's own IP-based lookup if available) if the user denies browser location or it's unavailable (e.g. non-browser client later). No static lat/lon config as the primary path — it would silently produce wrong weather if the developer travels with the laptop, undermining the entire weather-integration feature. Static config remains available as a manual override, consistent with the existing conversational override pattern (SRS-FR-4.6) — "just tell it a different context" is already the established UX for handling wrong assumptions.

### 3.11 Test framework

**Decision:**
- **Backend:** `pytest` (with `pytest-asyncio` for FastAPI's async routes, `httpx.AsyncClient` for endpoint tests, and a dedicated test MySQL database/schema — not mocked — for repository-layer tests, since the CKPL pipeline's correctness depends on real query behavior).
- **Frontend:** `Vitest` (pairs naturally with Vite, Jest-compatible API — low switching cost) + `React Testing Library` for component tests.
- **Fixtures:** a seed script producing a small deterministic wardrobe (e.g. 15–20 items spanning categories/colors/conditions) and a matching profile — used both for automated tests and for manual UAT sessions (Testing Plan §10 in the PRD already calls for both), so the two testing modes share one ground truth rather than drifting apart.

---

## 4. Summary Table

| # | Item | Resolution |
|---|---|---|
| Inconsistency 1 | SRS/Architecture status conflict | SRS updated to v1.1, all §10 items resolved and cross-referenced; "Confirmed" requires all upstream docs Confirmed |
| Inconsistency 2 | Encryption mechanism | Confirmed: application-level Fernet, folded into SRS §10 |
| Inconsistency 3 | ER diagram incomplete | Regenerate with all 12 tables incl. `password_reset_tokens`, `color_synonyms`, `wardrobe_item_tags`, full `user_settings` |
| Inconsistency 4 | Layer 2 weighting open question | Confirmed: equal averaging for v1; question closed |
| Inconsistency 5 | Project_State.md empty | Populated now; updated at end of every future phase |
| Missing 1 | Migration tool | Alembic |
| Missing 2 | Docker/docker-compose | 4-service skeleton (frontend/backend/db/volume), to be written in Implementation Planning |
| Missing 3 | Backend structure | `uv`, domain-oriented layout mirroring CKPL layers |
| Missing 4 | Frontend scaffold | Vite + React + TypeScript, React Router, React Query, no global state lib yet |
| Missing 5 | Image serving | FastAPI static mount over shared Docker volume |
| Missing 6 | Upload limits | 10MB max, JPEG/PNG/HEIC, server-side resize to 2000px/q85 |
| Missing 7 | CORS | Explicit origin allowlist, credentials on, no wildcard |
| Missing 8 | Logging/monitoring | Structured JSON logs to stdout; no external service in v1 |
| Missing 9 | JWT policy | 24h access token, no refresh flow in v1 |
| Missing 10 | Weather detection | Browser Geolocation API primary, IP geolocation fallback, manual override always available |
| Missing 11 | Test framework | pytest (+httpx, real test DB) backend; Vitest + RTL frontend; shared seed fixtures |

---

## 5. Impact on Existing Documents

| Document | Required update |
|---|---|
| `SRS_AI_Stylist_v1.md` | §10 rewritten as resolved, version bumped to v1.1, status changed |
| `Architecture.md` | "Derived from" note updated to reference SRS v1.1 |
| `Mermaid_Diagrams.md` | §1 ER diagram regenerated in full |
| `Recommendation_Engine.md` | §12 open question #2 removed, resolution noted |
| `Project_State.md` | Populated per §2.5 template above |
| All other documents | No content changes required |

No changes to `schema.sql`, `PRD_AI_Stylist_v1.md`, `AI_Architecture.md`, `Flowchart.md`, `Architecture_Diagram.md`, or `Vision_Pipeline.md` — none of the inconsistencies or missing decisions touch their content.

---

## 6. Approval

**Status: Decision record complete. Pending your confirmation before:**
1. The listed document updates (Section 5) are applied, and
2. Implementation Planning phase (Docker skeleton, backend/frontend scaffolding) begins.

No code is written from this document until confirmed, per standing project rules.
