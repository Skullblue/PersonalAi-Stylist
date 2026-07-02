# Personal AI Stylist

A local-first AI-powered personal stylist. Knows your real wardrobe and body profile, then recommends outfits you can actually wear — grounded in real context (weather, occasion, your taste).

## Architecture

**CKPL pipeline** — 4 deterministic layers: Constraint Engine → Fashion Knowledge Engine → Personalization Layer → LLM (language only).

**Hybrid deployment:** local Docker network (React + FastAPI + PostgreSQL + image filesystem), free-tier cloud egress only (OpenRouter for LLM, Open-Meteo for weather, transactional email for password reset).

## Project structure

```
├── backend/            # Python + FastAPI application
│   ├── app/
│   │   ├── api/v1/     # API routers (auth, wardrobe, profile, recommendations, feedback, chat)
│   │   ├── models/     # SQLAlchemy ORM models (13 tables)
│   │   └── ...         # config, database, logging, dependencies
│   ├── alembic/        # Database migrations
│   └── tests/          # pytest suite
├── docker/             # Dockerfile and Docker-related config
├── docs/               # Design documents (PRD, SRS, Architecture, diagrams, schema)
├── frontend/           # React + TypeScript (Vite) — coming in later milestone
├── models/             # AI model weights — for v2 image pipeline
├── scripts/            # Utility scripts
├── docker-compose.yml  # Local dev environment
├── pyproject.toml      # Python dependencies (uv)
└── .env.example        # Environment variables template
```

## Quick start

```bash
cp .env.example .env   # edit secrets
docker compose up -d   # starts PostgreSQL + backend
```

## Roadmap

- **v1 (current):** Manual wardrobe entry, CKPL recommendation pipeline, auth, chat, feedback learning
- **v2:** Image AI — automatic clothing detection, color/pattern/material extraction
- **v3:** Capsule wardrobe, travel planning, shopping suggestions, trend awareness

See `docs/` for full design documentation.
