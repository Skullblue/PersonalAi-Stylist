# Product Requirements Document (PRD)
## Personal AI Stylist — v1 (Local-First MVP)

**Document version:** 1.0
**Date:** June 28, 2026
**Status:** Approved for build — Phase 1 (Requirement Gathering) complete

---

## 1. Project Overview

### 1.1 Vision
A personal AI Stylist that knows the user's actual wardrobe and physical/style profile, and recommends outfits the user can genuinely wear — never recommending items the user doesn't own (unless explicitly asked for shopping suggestions). Built first as a local, single-user tool on the user's own hardware, architected from day one so it can be productized into a multi-user commercial product later without a rewrite.

### 1.2 Problem Statement
Generic fashion advice ignores what's actually in a person's closet, their body, their preferences, and the day's real context (weather, occasion, mood). This product grounds AI styling advice in the user's real wardrobe and real profile, using a transparent, explainable reasoning process rather than opaque LLM guesswork.

### 1.3 Target User (v1)
The product owner — a single user, technically capable but new to software engineering and AI system design, running the app locally on Ubuntu (Victus D16, Intel i5, NVIDIA GTX 1650 4GB VRAM).

### 1.4 Guiding Principles
- Never skip planning; confirm before building.
- Modular, well-documented, beginner-friendly code with reasoning explained at each design decision.
- Free/open-source tools and models prioritized; paid services used only when no viable free alternative exists, and only with explicit confirmation.
- Local-first, cloud-migration-ready architecture throughout (data, images, auth).
- Explainable AI: every recommendation must be traceable to a reason, on demand.

---

## 2. Roadmap & Scope

| Phase | Scope |
|---|---|
| **v1 (this PRD)** | Manual wardrobe entry, profile setup, full auth (incl. password reset), layered recommendation engine (CKPL pipeline), hybrid dashboard+chat UI, feedback learning, outfit history |
| **v2** | Image AI: automatic clothing recognition, color/pattern/material detection, background removal, segmentation, duplicate detection |
| **v3** | Capsule wardrobe generation, packing/travel assistant, shopping suggestions, missing-wardrobe analysis, fashion calendar, trend awareness, virtual try-on (GPU/cost dependent — flagged as advanced/exploratory) |

This PRD covers **v1 only**. v2/v3 are tracked as Future Features (Section 11) and will get their own PRDs when scoped.

---

## 3. System Architecture Overview

### 3.1 Deployment Model
**Hybrid local-cloud:**
- **Local (your Ubuntu machine, via Docker):** FastAPI backend, MySQL database, React frontend, local image file storage.
- **Cloud (free-tier APIs):** LLM reasoning via OpenRouter (free open-source models), weather via Open-Meteo (free, no API key), email delivery via a free-tier transactional email service (for password reset).

**Why hybrid:** Your GTX 1650 (4GB VRAM) cannot comfortably run a capable LLM locally alongside your study workloads. Offloading AI reasoning to free cloud APIs keeps the local app lightweight and your data (wardrobe, profile) stored locally, while still getting quality AI output at $0 cost.

### 3.2 Tech Stack

| Layer | Technology | Reasoning |
|---|---|---|
| Backend | Python + FastAPI | Python is AI-tooling-native and beginner-readable; FastAPI is modern, fast, well-documented, async-friendly |
| Database | MySQL | User already has MySQL experience; relational structure fits wardrobe/profile/outfit relationships well |
| Frontend | React | User can already write HTML/CSS; React components build naturally on that; industry-standard for eventual commercial product |
| Containerization | Docker + docker-compose | User has prior Docker experience (n8n, Kali); standard for reproducible, production-style environments |
| LLM Provider | OpenRouter (free-tier open-source models: e.g. Llama, Qwen, Mistral, DeepSeek) | Free, flexible, multi-model access through one API; no vendor lock-in |
| Weather | Open-Meteo | Free, no API key required, reliable |
| Email (password reset) | Free-tier transactional email service (selected at build time, e.g. Brevo/Mailgun free tier) | Needed for v1 full-auth requirement |
| Image storage | Local filesystem (`/wardrobe_images/user_{id}/...`) | Images are binary blobs — never stored in MySQL directly; only file paths stored in DB. Cloud object storage (e.g. Cloudinary/S3) is a drop-in swap later |

### 3.3 AI Reasoning Architecture — The CKPL Pipeline

A **layered decision system**, not a single LLM call. Four distinct layers, each independently inspectable and tunable:

```
┌─────────────────────────────────────────────────────────────┐
│ 1. CONSTRAINT ENGINE (hard filters, rule-based)              │
│    Weather • Occasion • Dress Code • Wardrobe Availability   │
│    Season • Item Condition (e.g. "in laundry")               │
│    → Eliminates impossible/inappropriate options              │
├─────────────────────────────────────────────────────────────┤
│ 2. FASHION KNOWLEDGE ENGINE (weighted scoring, rule-based)    │
│    Color Harmony • Skin Undertone Matching                   │
│    Body Proportion Rules • Layering Logic                     │
│    Fabric/Pattern Compatibility                               │
│    → Scores remaining valid combinations on styling quality   │
├─────────────────────────────────────────────────────────────┤
│ 3. PERSONALIZATION LAYER (weighted, auto-adjusting)           │
│    Favorite Colors • Comfort • Style Goals • Confidence       │
│    Past Feedback (explicit + implicit)                        │
│    → Re-ranks/adjusts scores to fit the individual user       │
│    → Weights auto-learn from feedback; manual override        │
│      supported; "Reset to Learned Preferences" reverts         │
│      manual changes to last clean auto-generated snapshot      │
├─────────────────────────────────────────────────────────────┤
│ 4. LLM REASONING LAYER (OpenRouter, generation only)          │
│    Takes the already-scored, structured output from layers     │
│    1–3. Personalizes language, explains reasoning on demand,   │
│    fills creative gaps (e.g. accessory pairing within already- │
│    valid options). NEVER invents styling rules or color theory.│
└─────────────────────────────────────────────────────────────┘
```

**Key architectural decision:** Layers 2 and 3 use **independently tunable weight profiles** rather than a single merged score. This allows future natural-language adjustments (e.g. "prioritize comfort over trend today") to shift numeric weights without code changes or retraining, and makes every recommendation's reasoning traceable to a specific weighted factor — which directly powers the "Why this one?" explainability feature.

**Why not fine-tuning:** Fine-tuning retrains model weights on custom data — costly, GPU-intensive (infeasible on a GTX 1650), and brittle (locks you to one model version). Since fashion logic lives in Layers 1–3 as inspectable code/data rather than buried in model weights, the LLM never needs to "learn" styling rules — it only needs structured input and good prompting each time. This keeps the system free, swappable (any OpenRouter model can be dropped in), and fully explainable.

**Why not pure RAG or pure multi-agent:** Pure RAG (retrieval-augmented generation) would let the LLM "reason" loosely over retrieved fashion documents — less consistent, harder to guarantee explainability. A multi-agent framework (LangGraph/CrewAI) is unnecessary overhead for v1's deterministic pipeline; revisit if v3 features (e.g. capsule wardrobe planning, multi-step travel planning) genuinely need autonomous multi-step agent behavior.

---

## 4. Functional Requirements

### FR-1: User Authentication
- FR-1.1: Email + password signup and login.
- FR-1.2: Passwords stored hashed (bcrypt or equivalent) — never plain text.
- FR-1.3: Password reset via email (free-tier transactional email service).
- FR-1.4: Single-user in v1, but `user_id` foreign key present on all relevant tables from day one.

### FR-2: Wardrobe Management
- FR-2.1: Add clothing item with minimal required fields (Category, Photo, Color, Season/Occasion).
- FR-2.2: Database schema supports full optional field set: Fabric, Texture, Fit, Brand, Style, Pattern, Condition, Purchase Date, Favorite Level, Tags, Material.
- FR-2.3: Edit/enrich any item's fields at any time, no restructuring required.
- FR-2.4: Categories include but are not limited to: Shirts, T-Shirts, Pants, Jeans, Trousers, Shorts, Jackets, Hoodies, Suits, Shoes, Sneakers, Boots, Watches, Bracelets, Rings, Chains, Belts, Sunglasses, Bags, Hats — extensible to future categories.
- FR-2.5: Image upload supports phone capture (via browser on home network), laptop file upload, and direct camera capture.
- FR-2.6: Image files stored on local filesystem; MySQL stores only the file path/reference.
- FR-2.7: Natural-language wardrobe search (e.g. "show my black shirts," "what matches my brown loafers").

### FR-3: User Profile
- FR-3.1: Onboarding captures style-impacting basics: Height, Weight, Body Shape, Skin Tone, Preferred Fits, Colors to Avoid.
- FR-3.2: Extended/optional fields enrichable later: Body Measurements (Shoulder/Waist/Chest), Hair Color, Eye Color, Face Shape, Age, Gender, Style Preferences, Budget Preferences, Favorite Brands, Lifestyle, Profession, Weather Preferences, Confidence Level, Fashion Goals.

### FR-4: Outfit Recommendation
- FR-4.1: Recommends only from items the user actually owns, unless shopping suggestions are explicitly requested (v3).
- FR-4.2: Default/general queries ("what should I wear today?") return 2–3 ranked options.
- FR-4.3: Specific requests (e.g. "generate 5 outfits") return the requested quantity.
- FR-4.4: Each recommendation includes a "Why this one?" toggle that reveals the reasoning on demand (hidden by default).
- FR-4.5: Recommendations factor in: Weather (auto-fetched), Occasion, Dress Code, Color Harmony, Contrast, Layering, Body Proportion, Skin Tone, Personal Preferences, Comfort, Laundry Availability/Item Condition, Repeated Outfit History, Season, Accessories, Footwear.
- FR-4.6: User can override auto-fetched weather conditions via plain chat instruction (e.g. "I feel cold today") for that session/request.

### FR-5: Weather Integration
- FR-5.1: Auto-detect location and fetch live weather via Open-Meteo (free, no API key).
- FR-5.2: Allow conversational override of perceived temperature/condition without requiring a UI control.

### FR-6: Chat Interface
- FR-6.1: Natural-language interaction for wardrobe queries and outfit requests.
- FR-6.2: Chat history persists across sessions for user reference/continuity.
- FR-6.3: AI reasoning relies on structured data (CKPL pipeline output), not raw chat memory — chat history is for the user's reference only, not a hidden input to recommendation logic.

### FR-7: Feedback & Learning
- FR-7.1: Explicit feedback (ratings/reactions) on recommended outfits.
- FR-7.2: Implicit feedback (which suggestions are selected vs. ignored), tracked automatically.
- FR-7.3: Personalization Layer weights auto-adjust based on both feedback types over time.
- FR-7.4: Manual weight adjustment supported.
- FR-7.5: "Reset to Learned Preferences" button reverts manual changes to the last clean auto-generated snapshot.
- FR-7.6: Weight changes are stored with timestamps (audit trail), not just as a single current value.

### FR-8: Outfit History
- FR-8.1: Every recommended outfit is auto-logged as "suggested" with a timestamp.
- FR-8.2: A separate manual "Confirm I wore this" action logs an outfit as actually worn.
- FR-8.3: Both signals (suggested vs. worn) are used for repeated-outfit avoidance and feedback learning.

### FR-9: UI Model — Hybrid
- FR-9.1: Visual dashboard for wardrobe browsing/management and profile management.
- FR-9.2: Chat interface for outfit requests and styling questions.
- FR-9.3: Outfit cards display real photos of the user's actual items (flat-lay style), not a rendered mockup of the user wearing the outfit (see Section 11 — Virtual Try-On is a future, GPU-dependent feature, not in v1).

---

## 5. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-1 | All code modular, documented, and explained in beginner-accessible language at each major design decision |
| NFR-2 | Free/open-source tools prioritized; any paid service requires explicit user confirmation before adoption |
| NFR-3 | Local-first data storage (wardrobe, profile, images, chat history) with architecture supporting future cloud migration without redesign |
| NFR-4 | Passwords hashed at rest; sensitive profile fields (e.g. body measurements) encrypted at rest where feasible |
| NFR-5 | Database accessible only within the local Docker network in v1 — not exposed to the public internet |
| NFR-6 | System must run acceptably on the target hardware (Victus D16, i5, GTX 1650, 4GB VRAM) without requiring local GPU inference for LLM tasks |
| NFR-7 | All AI recommendation reasoning must be explainable/traceable to specific weighted factors — no unexplainable "black box" outputs |
| NFR-8 | Architecture must support future multi-user productization without a full rewrite (e.g. `user_id` foreign keys present from day one) |

---

## 6. User Stories (Sample — v1)

- As a user, I want to add a clothing item with just a photo, category, and color so that data entry feels fast, not tedious.
- As a user, I want to enrich an item's details later (brand, fabric, etc.) without redoing the whole entry.
- As a user, I want to ask "what should I wear today?" and get 2–3 outfit options that account for today's real weather.
- As a user, I want to override the weather assumption conversationally if I feel colder/warmer than the forecast suggests.
- As a user, I want to see why an outfit was recommended, but only when I ask — not by default.
- As a user, I want the system to learn what I like over time from my feedback, without me having to rate everything explicitly.
- As a user, I want to manually adjust my style weights and be able to revert to the system's learned version if my changes don't work out.
- As a user, I want to confirm which outfit I actually wore, separate from what was merely suggested, so the system avoids recommending repeats too soon.
- As a user, I want my login and personal appearance data to be stored securely, even though I'm the only user right now.

*(Full user story backlog to be expanded during sprint planning.)*

---

## 7. Database Schema (High-Level — Detailed ERD in Section 8)

**Core tables (v1):**
- `users` — id, email, password_hash, created_at, ...
- `user_profile` — user_id (FK), height, weight, body_shape, skin_tone, preferred_fits, colors_to_avoid, [extended fields...]
- `wardrobe_items` — id, user_id (FK), category, color, image_path, season, occasion, [extended optional fields: fabric, fit, brand, style, pattern, condition, purchase_date, favorite_level, tags, material]
- `outfits` — id, user_id (FK), created_at, status (suggested/worn), item_ids (linked via join table)
- `outfit_items` — outfit_id (FK), wardrobe_item_id (FK) — many-to-many join
- `feedback` — id, user_id (FK), outfit_id (FK), type (explicit/implicit), value, timestamp
- `preference_weights` — id, user_id (FK), factor_name, weight_value, source (auto/manual), timestamp (for audit trail)
- `chat_history` — id, user_id (FK), message, sender (user/ai), timestamp

*(Full column-level schema with data types, indexes, and constraints to be finalized in the Database Design phase, not this PRD.)*

---

## 8. Diagrams

The following will be produced in the **System Design phase** (next phase after this PRD is approved), not within this document:
- ER Diagram (entity relationships across all tables above)
- Sequence Diagrams (e.g. "user requests outfit" flow through the CKPL pipeline)
- Class Diagrams (backend service/module structure)
- System Architecture Diagram (Docker services, data flow between FastAPI/MySQL/React/OpenRouter/Open-Meteo)
- Flowcharts (recommendation decision flow, feedback learning loop)

---

## 9. Security Model (v1)

- Passwords: hashed (bcrypt or equivalent), never stored or logged in plain text.
- Sensitive profile data (body measurements, appearance details): encryption at rest where feasible.
- Database: not exposed beyond the local Docker network in v1.
- Email service: used only for password reset; no marketing/other use.
- Backups (once implemented): encrypted.
- Productization note: HTTPS, secrets management, and stricter access policies to be added when moving to multi-user/cloud — current foundation (hashed passwords, separated sensitive data, parameterized `user_id`) is designed to extend cleanly into that model.

---

## 10. Testing Plan (Outline)

- Unit tests for Constraint Engine rules (weather/occasion/availability filtering logic).
- Unit tests for Fashion Knowledge Engine scoring functions (color harmony, layering logic).
- Integration tests for the full CKPL pipeline (constraint → knowledge → personalization → LLM).
- Manual UAT (user acceptance testing) by the product owner for chat interaction quality and dashboard usability.
- Auth flow testing (signup, login, password reset).
- Data integrity tests (image path references resolve correctly; no orphaned records on item deletion).

*(Detailed test cases to be written during the Testing phase, alongside feature development.)*

---

## 11. Future Features (Tracked, Not in v1 Scope)

| Feature | Target Phase | Notes |
|---|---|---|
| Image AI (auto-recognition, color/pattern/material detection, background removal, segmentation) | v2 | Requires vision model via free-tier cloud inference |
| Duplicate detection | v2 | Builds on image AI |
| Capsule wardrobe generation | v3 | |
| Packing assistant / travel wardrobe planner | v3 | |
| Shopping suggestions (recommends items not owned) | v3 | Explicit opt-in only, per FR-4.1 |
| Missing wardrobe analysis | v3 | |
| Fashion calendar | v3 | |
| Trend awareness | v3 | Direct scraping of Instagram/X/Facebook is not feasible (ToS restrictions, no reliable free API). Alternative: fashion-specific RSS/blog feeds, Google Trends API, or periodic general-knowledge queries to the LLM itself |
| Virtual try-on (rendered image of user wearing recommended outfit) | v3+ (exploratory) | Requires GPU-intensive try-on models (e.g. IDM-VTON, OOTDiffusion) beyond current hardware capability; likely needs rented cloud GPU or paid API. Also raises distinct privacy considerations (creating realistic images of the user) requiring its own dedicated scoping discussion before commitment |

---

## 12. Risk Analysis

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Free-tier OpenRouter model quality insufficient for nuanced styling reasoning | Medium | Medium | Architecture allows swapping models freely; CKPL pipeline keeps core logic independent of any one LLM's quality |
| Free-tier rate limits interrupt usage | Medium | Low | Multiple free models/providers available as fallback; not single-provider locked |
| Scope creep (given the large total feature wishlist) | High | High | Strict phased roadmap (v1/v2/v3); this PRD covers v1 only |
| User (learning-in-progress) struggles with unfamiliar concepts mid-build | Medium | Medium | Standing instruction to explain all design decisions in plain language throughout |
| Sensitive personal data exposure | Low (local-only v1) | High if it occurred | Hashing, encryption at rest for sensitive fields, no public network exposure in v1 |

---

## 13. Maintenance Plan (v1)

- Documentation updated alongside each implemented feature (no "doc later" debt).
- Database schema changes tracked via migration scripts (not manual edits) once implementation begins.
- Dependencies (Python/Node packages, Docker images) reviewed periodically for security updates.
- Model selection on OpenRouter periodically reviewed as new free models become available.

---

## 14. Approval

This PRD reflects all decisions confirmed during Phase 1 (Requirement Gathering) as of June 28, 2026. Upon your confirmation, the project proceeds to **Phase 2: System Design** (Database Schema design, API contract design, detailed diagrams) before any code is written.

**Status: Awaiting your confirmation to proceed to Phase 2.**
