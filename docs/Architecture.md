# Architecture
## Personal AI Stylist — v1 (Local-First MVP)

**Document version:** 1.0
**Date:** June 28, 2026
**Derived from:** PRD_AI_Stylist_v1.md, SRS_AI_Stylist_v1.md, DB_Schema_AI_Stylist_v1.md
**Status:** Confirmed — Phase 2/3 design, ready for implementation planning

---

## 1. Deployment Model

**Hybrid local-cloud.**

- **Local (Docker, on the developer's Ubuntu machine):** React frontend, FastAPI backend, MySQL database, local image filesystem. None of this is exposed to the public internet (NFR-5).
- **Cloud (free-tier only):**
  - **OpenRouter** — LLM reasoning (generation only, never rule invention)
  - **Open-Meteo** — live weather, free, no API key
  - **Transactional email provider** (Brevo/Mailgun free tier) — password reset only

**Why hybrid:** the target GPU (GTX 1650, 4GB VRAM) cannot run a capable LLM locally alongside normal study workloads. Offloading reasoning to free cloud APIs keeps the local app lightweight while wardrobe/profile data never leaves the machine — only small, structured, anonymized payloads go outbound.

See `Architecture_Diagram.md` for the visual.

---

## 2. Tech Stack

| Layer | Technology | Reasoning |
|---|---|---|
| Backend | Python + FastAPI | AI-tooling-native, async-friendly, beginner-readable |
| Database | MySQL | Relational structure fits wardrobe/profile/outfit relationships; prior user experience |
| Frontend | React | Builds on existing HTML/CSS knowledge; industry standard for eventual commercial product |
| Containerization | Docker + docker-compose | Reproducible, production-style local environment |
| LLM Provider | OpenRouter (free-tier: Llama, Qwen, Mistral, DeepSeek) | Free, model-swappable, no vendor lock-in |
| Weather | Open-Meteo | Free, keyless, reliable |
| Email | Free-tier transactional provider | Required only for password reset (FR-1.3) |
| Image storage | Local filesystem, path-only in MySQL | Binary blobs never belong in a relational DB; swaps cleanly to S3/Cloudinary later |

---

## 3. The CKPL Recommendation Pipeline

A **layered decision system**, not a single LLM call. Each layer is independently inspectable and tunable.

| Layer | Type | Responsibility |
|---|---|---|
| 1. Constraint Engine | Rule-based, hard filter | Weather, occasion, dress code, wardrobe availability, season, item condition — eliminates impossible/inappropriate options |
| 2. Fashion Knowledge Engine | Rule-based, weighted scoring | Color harmony, skin undertone, body proportion, layering, fabric/pattern compatibility — scores valid combinations |
| 3. Personalization Layer | Weighted, auto-adjusting | Favorite colors, comfort, style goals, confidence, feedback history — re-ranks for the individual user; weights auto-learn, manual override supported, reversible |
| 4. LLM Reasoning Layer | Generative (OpenRouter) | Personalizes language, explains reasoning on demand, fills creative gaps within already-valid options — **never invents styling rules or color theory** |

See `Flowchart.md` for the visual decision flow including the feedback loop back into Layer 3.

**Why not fine-tuning:** fashion logic lives in Layers 1–3 as inspectable code/data, not in model weights — there's nothing to fine-tune, and the system stays free, swappable, and explainable.

**Why not pure RAG or multi-agent:** pure RAG over fashion documents would be less consistent and harder to guarantee explainability; a multi-agent framework (LangGraph/CrewAI) is unnecessary overhead for v1's deterministic pipeline — revisit only if v3 features need genuine autonomous multi-step behavior (e.g. capsule wardrobe planning).

**Architectural guarantee:** the backend's import graph enforces this — `LLMReasoningClient` is only reachable through `PersonalizationLayer`, never called directly by the API router, and Layers 1–3 never import from the LLM client. This is a structural constraint, not just a convention. See `Mermaid_Diagrams.md` (class diagram).

---

## 4. Data Flow Summary

1. Frontend sends a recommendation request to the FastAPI backend.
2. Backend loads wardrobe, profile, and settings from MySQL.
3. Backend fetches live weather from Open-Meteo (or uses last-known weather on timeout — NFR-10).
4. Constraint Engine filters; Fashion Knowledge Engine scores; Personalization Layer re-ranks using the latest `preference_weights` row per factor.
5. Top-ranked, already-valid outfits are sent to OpenRouter for language generation only.
6. Outfits are logged to `outfits` with `status=suggested`; response returns to the frontend.
7. User feedback (explicit rating or implicit "confirm worn") writes to `feedback` and eventually a new `preference_weights` row — append-only, full audit trail.

See `Mermaid_Diagrams.md` (sequence diagram) for the full request lifecycle.

---

## 5. Security Model

- Passwords: bcrypt (cost ≥10), never logged or stored in plain text.
- Sensitive profile fields (body measurements, skin tone, hair/eye color, face shape, age, gender): **application-level encryption (AES-GCM/Fernet) before insert** — MySQL only ever stores ciphertext (`_enc` columns).
- Encryption key lives in an environment variable, never in the repo or DB.
- MySQL not exposed beyond the local Docker network in v1.
- Email provider used only for password reset.
- Password reset endpoint always returns 200 (anti-enumeration), regardless of whether the email exists.

---

## 6. Resolved Design Decisions Log

| Decision | Resolution |
|---|---|
| Onboarding gate | Allow recommendations with a "profile incomplete" warning, driven by `user_profile.profile_completed_at` |
| Repeat-avoidance cooldown | Configurable per user, default 5 days (`user_settings.repeat_avoidance_days`) |
| Encryption-at-rest mechanism | Application-level, before DB insert |
| Password reset response | Always 200, anti-enumeration |
| Recommendation response time | Target ≤5s; loading state past 2s; LLM-skip fallback past 8s (NFR-10) |
| Color similarity matching | Lookup-table synonym matching (`color_synonyms`), not fuzzy string distance |
| Weight learning threshold | 3 negative signals on the same factor within a rolling 30-day window |

---

## 7. Related Documents

- `PRD_AI_Stylist_v1.md` — product requirements, roadmap, vision
- `SRS_AI_Stylist_v1.md` — functional/non-functional requirements, API contracts, acceptance criteria
- `DB_Schema_AI_Stylist_v1.md` — full column-level schema, DDL, migration strategy
- `Architecture_Diagram.md` — system architecture (mermaid)
- `Flowchart.md` — CKPL pipeline decision flow (mermaid)
- `Mermaid_Diagrams.md` — ER diagram, sequence diagram, class diagram (mermaid)
