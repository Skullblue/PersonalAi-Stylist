# Mermaid Diagrams
## Personal AI Stylist — v1

Three diagrams: entity-relationship model, recommendation request sequence, and backend module class structure.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
  USERS ||--|| USER_PROFILE : has
  USERS ||--|| USER_SETTINGS : configures
  USERS ||--o{ WARDROBE_ITEMS : owns
  USERS ||--o{ OUTFITS : receives
  USERS ||--o{ PREFERENCE_WEIGHTS : tunes
  USERS ||--o{ CHAT_HISTORY : sends
  CATEGORIES ||--o{ WARDROBE_ITEMS : classifies
  OUTFITS ||--o{ OUTFIT_ITEMS : contains
  WARDROBE_ITEMS ||--o{ OUTFIT_ITEMS : included_in
  OUTFITS ||--o{ FEEDBACK : receives

  USERS {
    bigint id PK
    varchar email
    varchar password_hash
  }
  USER_PROFILE {
    bigint user_id FK
    varchar body_shape
    varbinary skin_tone_enc
    varbinary measurements_enc
    datetime profile_completed_at
  }
  USER_SETTINGS {
    bigint user_id FK
    smallint repeat_avoidance_days
  }
  CATEGORIES {
    smallint id PK
    varchar name
  }
  WARDROBE_ITEMS {
    bigint id PK
    bigint user_id FK
    smallint category_id FK
    varchar color
    varchar image_path
    enum condition_status
  }
  OUTFITS {
    bigint id PK
    bigint user_id FK
    enum status
    decimal score
    json weather_snapshot
  }
  OUTFIT_ITEMS {
    bigint outfit_id FK
    bigint item_id FK
  }
  FEEDBACK {
    bigint id PK
    bigint outfit_id FK
    enum type
    varchar value
  }
  PREFERENCE_WEIGHTS {
    bigint id PK
    bigint user_id FK
    varchar factor_name
    decimal weight_value
    enum source
    datetime created_at
  }
  CHAT_HISTORY {
    bigint id PK
    bigint user_id FK
    enum sender
    text message
  }
```

---

## 2. Recommendation Request — Sequence Diagram

```mermaid
sequenceDiagram
  participant FE as React frontend
  participant API as FastAPI backend
  participant DB as MySQL
  participant OM as Open-Meteo
  participant OR as OpenRouter

  FE->>API: POST /recommendations
  API->>DB: fetch wardrobe + profile + settings
  API->>OM: get current weather
  OM-->>API: temp + condition
  API->>API: Layer 1 — constraint filter
  API->>API: Layer 2 — knowledge scoring
  API->>DB: fetch latest preference_weights
  API->>API: Layer 3 — personalization re-rank
  API->>OR: structured top outfits, generate language
  OR-->>API: outfit descriptions
  API->>DB: insert outfits, status=suggested
  API-->>FE: ranked outfits + reasoning placeholder

  Note over API,OM: On timeout, fall back to last-known weather (NFR-10)
  Note over API,OR: On timeout, skip language gen, return "AI explanation unavailable"
```

---

## 3. Backend Module — Class Diagram

```mermaid
classDiagram
  class RecommendationRouter {
    +post_recommendations()
    +get_reasoning()
  }
  class ConstraintEngine {
    +filter(items, context)
  }
  class FashionKnowledgeEngine {
    +score(items)
  }
  class PersonalizationLayer {
    +rerank(scored_items, weights)
  }
  class LLMReasoningClient {
    +generate_language(structured_outfits)
  }
  class WeatherClient {
    +get_current(lat, lon)
  }
  class WardrobeRepository {
    +get_by_user(user_id)
  }
  class WeightsRepository {
    +get_latest(user_id)
    +insert(weight_row)
  }

  RecommendationRouter --> ConstraintEngine
  RecommendationRouter --> WeatherClient
  RecommendationRouter --> WardrobeRepository
  ConstraintEngine --> FashionKnowledgeEngine
  FashionKnowledgeEngine --> PersonalizationLayer
  PersonalizationLayer --> WeightsRepository
  PersonalizationLayer --> LLMReasoningClient
```

**Note:** the arrows are a one-way dependency chain. `LLMReasoningClient` is reachable only through `PersonalizationLayer`, never called directly by `RecommendationRouter` — this is the structural enforcement of "the LLM never invents styling rules."
