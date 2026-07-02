# Architecture Diagram
## Personal AI Stylist — v1

Hybrid local-cloud topology. Local Docker network is never exposed to the public internet; only structured, anonymized requests leave it.

```mermaid
flowchart TB
  subgraph LOCAL["Local Docker network — your Ubuntu machine"]
    FE["React frontend<br/>Dashboard + chat UI"]
    API["FastAPI backend<br/>Auth + CKPL pipeline"]
    DB["MySQL<br/>Structured data, encrypted fields"]
    FS["Local filesystem<br/>/wardrobe_images/user_id"]

    FE --> API
    API --> DB
    API --> FS
  end

  subgraph CLOUD["Free-tier cloud APIs"]
    OR["OpenRouter<br/>LLM reasoning layer"]
    OM["Open-Meteo<br/>Weather, no key required"]
    EM["Email provider<br/>Password reset only"]
  end

  API -. "structured outfit candidates" .-> OR
  API -. "lat/lon" .-> OM
  API -. "reset token" .-> EM
```

**Key boundary:** the local network never receives inbound traffic from the cloud — all three outbound arrows are request/response, initiated by the backend, carrying the minimum data needed (no raw images, no full profile dumps).
