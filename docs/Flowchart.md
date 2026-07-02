# Flowchart
## CKPL Recommendation Pipeline — decision flow

```mermaid
flowchart TD
  A["Request + full wardrobe"] --> B

  subgraph L1["Layer 1 — Constraint engine (rule-based, hard filter)"]
    B["Filter: weather, occasion,<br/>laundry/condition, season"]
  end

  B --> C

  subgraph L2["Layer 2 — Fashion knowledge engine (rule-based, scoring)"]
    C["Score: color harmony, proportion,<br/>skin tone, layering, fabric"]
  end

  C --> D

  subgraph L3["Layer 3 — Personalization layer (weighted, learning)"]
    D["Re-rank using latest<br/>preference_weights per factor"]
  end

  D --> E

  subgraph L4["Layer 4 — LLM reasoning layer (generation only)"]
    E["Generate language for the<br/>already-valid, already-ranked outfits"]
  end

  E --> F["Ranked outfits returned,<br/>logged as status=suggested"]

  F -. "explicit + implicit feedback" .-> D
```

**Why the loop only touches Layer 3:** feedback changes *how much* an existing rule matters (its weight), never *what the rule is*. Layers 1, 2, and 4 are not feedback targets — Layer 4 in particular can never learn a new styling rule from feedback, since it never sees raw feedback at all, only the already-reranked output of Layer 3.
