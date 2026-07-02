# AI Architecture Decision Document
## Personal AI Stylist — v1 (Local-First MVP)

**Document version:** 1.0
**Date:** June 29, 2026
**Derived from:** PRD_AI_Stylist_v1.md, SRS_AI_Stylist_v1.md, Architecture.md, schema.sql, Flowchart.md, Mermaid_Diagrams.md
**Status:** Decision record — no code in this document
**Author:** AI Engineering Team (Claude) on behalf of Product Owner

---

## 1. Purpose

This document answers one question rigorously, before any AI code is written:

> **What AI system architecture should actually generate outfit recommendations — and why not any of the other popular options?**

Every prior document (PRD, SRS, Architecture.md) has already *referenced* the chosen architecture — the **CKPL pipeline** (Constraint → Knowledge → Personalization → LLM). This document is the formal comparison that justifies that choice against every alternative, so the decision is traceable and not just asserted.

**No architecture change is being proposed here.** This document confirms and deepens the existing decision with explicit criteria, trade-off tables, and failure-mode analysis — and explicitly flags where a different architecture *would* become correct later (v2/v3), so the decision doesn't need to be re-litigated from scratch.

---

## 2. Decision Criteria

| Criterion | Why it matters here |
|---|---|
| **Explainability** | NFR-7: every recommendation must be traceable to a specific weighted factor, on demand. "The LLM thought it looked good" is not an acceptable answer. |
| **Determinism / consistency** | Same wardrobe + same context should not produce wildly different rankings on different runs. Styling rules (color theory, layering) are *known*, not probabilistic. |
| **Cost** | Must run on free-tier APIs. No paid orchestration tooling, no GPU inference (NFR-6). |
| **Hardware fit** | GTX 1650, 4GB VRAM — cannot run a capable LLM locally, and cannot afford heavy agent-loop token usage against a free-tier model with low rate limits. |
| **Latency** | Recommendation requests are interactive (SRS-NFR-9, target ≤5s). Multi-step agent loops with several LLM round-trips per request risk blowing this budget. |
| **Complexity vs. actual task shape** | The task — score and rank a *finite, already-enumerable* set of wardrobe combinations — is fundamentally a filtering + scoring problem, not an open-ended reasoning or tool-orchestration problem. |
| **Maintainability for a learning developer** | NFR-1: every design decision must be explainable in plain language; the system should be debuggable by stepping through code, not by interpreting opaque agent transcripts. |
| **Future extensibility (v2/v3)** | Architecture must not force a rewrite when Image AI (v2) or capsule/travel/agentic planning (v3) arrive. |

---

## 3. Why This Is Not a "Pick an LLM Framework" Problem First

The instinct when building "an AI that does X" is to reach for an agent framework. But the first question is always: **what part of this task is actually open-ended, tool-using, multi-step reasoning — and what part is just deterministic logic that happens to need a fashion knowledge base?**

Breaking down what "recommend an outfit" actually requires:

1. **Eliminate impossible options** (wrong season, item in laundry, wrong occasion) — pure rule filtering, zero ambiguity, zero need for an LLM.
2. **Score remaining options on styling quality** (color harmony, proportion, layering) — this is *codified fashion knowledge*, not something to be reasoned about fresh every time. Color theory doesn't change between requests.
3. **Adjust for the individual user's taste** — weighted re-ranking using stored, learned numbers. Still not generative.
4. **Phrase the result naturally and fill small creative gaps** (e.g., "pair the navy blazer with the brown belt, not black, for warmer-tone harmony") — *this* is the only part that benefits from a language model, and even then only as a writer, not a decision-maker.

Only step 4 needs an LLM at all. Steps 1–3 are 90% of the actual "intelligence" in this system, and they're deterministic. This reframing is the reason a full agent framework is the wrong tool by default — **the task doesn't have the shape that agent frameworks are built to solve** (open-ended multi-step tool use with uncertain branching). Agent frameworks earn their overhead when the system needs to decide *what to do next* dynamically. Here, what to do next is always the same four steps, in the same order, every time.

---

## 4. Architecture Options Compared

### 4.1 Fine-Tuned LLM
**What it would mean:** train/fine-tune an open model on fashion-styling examples so it "knows" styling rules internally.

| | |
|---|---|
| Explainability | ❌ Poor — knowledge is baked into weights, not inspectable per-decision |
| Determinism | ❌ Same risk profile as any LLM — sampling variance, hallucination risk on edge cases |
| Cost | ❌ Fine-tuning is GPU-intensive; infeasible on a 4GB VRAM card; cloud fine-tuning has real cost |
| Hardware fit | ❌ Directly violates NFR-6 |
| Maintainability | ❌ "Why did it pick this?" has no good answer; updating a rule means retraining |
| Lock-in | ❌ Tied to one base model version; can't swap freely |

**Verdict: Rejected.** This is the worst fit on every criterion that matters for this project. Styling rules belong in inspectable code/data, not in opaque weights (consistent with Architecture.md §3).

### 4.2 Pure RAG (Retrieval-Augmented Generation)
**What it would mean:** store fashion knowledge (color theory, styling guides) as documents in a vector store; retrieve relevant chunks per request; let the LLM reason over them plus the wardrobe.

| | |
|---|---|
| Explainability | ⚠️ Partial — you can show *which document* was retrieved, but not *which specific rule* drove the final ranking; the LLM's reasoning over retrieved text is still a black box |
| Determinism | ❌ Retrieval relevance + LLM reasoning over loosely-structured text introduces variance run-to-run |
| Cost | ⚠️ Needs a vector DB (extra infra) and an embedding model (extra free-tier dependency or local compute) |
| Hardware fit | ⚠️ Workable but adds a component with no clear payoff here |
| Maintainability | ❌ "Why this outfit" now requires explaining both retrieval *and* LLM reasoning over it — two black boxes instead of one |

**Verdict: Rejected for the core scoring task.** Fashion color-harmony and proportion rules are not a large corpus of unstructured documents requiring semantic search — they're a known, finite, well-understood rule set (~dozens of rules, not thousands of documents). RAG is the right tool when knowledge is large, unstructured, and shifting. This isn't that.

*(Note: RAG could become relevant later for v3 "trend awareness" — retrieving from fashion blogs/RSS feeds is a legitimately unstructured, large, shifting corpus. Flagged in Section 6, not adopted now.)*

### 4.3 Single Agent (LLM with tool-calling, deciding its own steps)
**What it would mean:** one LLM, given tools (wardrobe lookup, weather fetch, scoring functions), decides at runtime which tools to call and in what order to answer "what should I wear today?"

| | |
|---|---|
| Explainability | ⚠️ Depends entirely on the model choosing to call the right scoring tools and report honestly — not guaranteed |
| Determinism | ❌ A free-tier model might skip a step, call tools in a different order, or skip the weather check on one run vs. another |
| Cost | ⚠️ Multiple LLM round-trips per request (one per tool-call decision) against a rate-limited free tier — directly risks SRS-NFR-9 latency and rate-limit risk |
| Hardware fit | ✅ Fine, no local inference either way |
| Maintainability | ⚠️ Debugging means reading agent transcripts instead of stepping through deterministic code |

**Verdict: Rejected.** The control flow here is *always the same four steps*. Giving an LLM the freedom to "decide" that flow at runtime adds risk (it might do it wrong, slowly, or inconsistently) with zero benefit, since there's no actual decision-making about *which* steps to take — only about *how to score* within them, which is exactly what Layers 1–3 already do deterministically.

### 4.4 Multi-Agent (e.g. a "Constraint Agent," "Stylist Agent," "Personalization Agent," "Writer Agent" coordinating)
**What it would mean:** decompose the same four layers into autonomous agents that communicate/negotiate, instead of a single deterministic pipeline calling functions in sequence.

| | |
|---|---|
| Explainability | ⚠️ No worse than single-agent, but no better either — and now there's inter-agent communication to also explain |
| Determinism | ❌ Same per-agent variance as single-agent, multiplied by the number of agents |
| Cost | ❌ Multiple LLM calls (one or more per agent) per single recommendation request — directly threatens both free-tier rate limits and the ≤5s latency target |
| Complexity vs. task shape | ❌ Multi-agent systems earn their cost when sub-tasks genuinely need independent judgment and negotiation. Here, the four steps are not independent autonomous decision-makers — they are a strict, fixed pipeline where each stage's output is the next stage's input. There's no negotiation happening; "negotiation" is already fully captured by numeric weights. |
| Maintainability | ❌ Hardest to debug of all options considered — emergent multi-agent behavior is notoriously difficult to predict and test deterministically |

**Verdict: Rejected.** This is the most expensive and least appropriate option for a deterministic, fixed-order pipeline. Multi-agent frameworks solve a coordination problem this project doesn't have.

### 4.5 LangGraph
**What it would mean:** use LangGraph specifically to model the CKPL stages as a graph of nodes with conditional edges, checkpointing, and state passing.

| | |
|---|---|
| Explainability | ✅ LangGraph state can be logged/inspected, which is a genuine point in its favor |
| Determinism | ✅ Neutral — LangGraph doesn't introduce nondeterminism itself; the nodes you write are as deterministic as you make them |
| Cost | ✅ Free/open-source library itself |
| Complexity vs. task shape | ❌ LangGraph's value is in conditional branching, cycles, retries, and multi-step agent orchestration with complex state. The CKPL pipeline is a **straight line**: Constraint → Knowledge → Personalization → LLM, with one feedback edge back to Layer 3 (already diagrammed in Flowchart.md). A straight line with one feedback loop does not need a graph orchestration library — it needs four function calls in sequence, which is what `RecommendationRouter` already does in Architecture.md's class diagram. |
| Maintainability | ❌ Adds a dependency, a learning curve, and a layer of abstraction over what is currently four plain Python classes calling each other — actively works against NFR-1's beginner-accessible-code goal for no corresponding benefit at v1's complexity level |

**Verdict: Rejected for v1.** Not rejected because LangGraph is bad — rejected because the CKPL pipeline's actual shape (linear, four stages, one feedback edge) doesn't need a graph engine to express. **Flagged in Section 6** as the natural choice *if* v3's capsule-wardrobe/travel-planning features require genuine multi-step, branching, stateful agent behavior.

### 4.6 CrewAI
**What it would mean:** model the four layers as a "crew" of role-playing agents (e.g. "Stylist," "Critic," "Personalizer") that hand off work to each other.

Same core verdict as Multi-Agent (4.4) — CrewAI is a specific implementation of the multi-agent pattern, with the same mismatch: it's built for tasks needing role-based collaboration and negotiation between autonomous agents, not a fixed four-stage scoring pipeline.

**Verdict: Rejected for v1**, for the same reasons as 4.4.

### 4.7 MCP (Model Context Protocol)
**What it would mean:** use MCP to expose wardrobe data, weather, or other tools to an LLM client in a standardized, interoperable way.

| | |
|---|---|
| What MCP actually solves | A standardized way for an LLM client to discover and call external tools/data sources across different applications — valuable when you want *interoperability* (e.g. letting another MCP-aware client query your wardrobe) |
| Relevance to the core recommendation engine | ❌ Not relevant — the recommendation engine isn't an LLM deciding which tools to call; it's a fixed pipeline that happens to call an LLM at the very end for language generation only |
| Relevance to the project more broadly | ⚠️ Genuinely interesting as a *future* interoperability layer — e.g., exposing your own wardrobe data as an MCP server so any MCP-aware client could query "what black shirts do I own" — but that's a product/integration question, not a core recommendation-architecture question |

**Verdict: Not applicable to the core decision.** MCP solves a different problem (tool interoperability across clients) than what's being decided here. **Flagged in Section 6** as a possible future integration point, not a recommendation-engine architecture.

### 4.8 Workflow / Hybrid System (the actual chosen pattern)
**What it means:** a fixed, deterministic, code-defined sequence of stages — three rule-based/scoring stages followed by exactly one bounded LLM call for language generation — with no autonomous agent decision-making about control flow at any point. This is the **CKPL pipeline** already specified in PRD §3.3, SRS §3, and Architecture.md §3.

| | |
|---|---|
| Explainability | ✅ Best possible — every score is a named weighted factor with a real numeric value, stored and queryable (SRS-FR-4.4, NFR-7). The "Why this one?" feature is trivial to implement honestly because there's nothing to hide — it's just printing the numbers that already drove the ranking. |
| Determinism | ✅ Layers 1–3 are 100% deterministic given the same inputs. Only Layer 4 (language phrasing) uses an LLM, and it cannot change *which* outfits were chosen or *why* — only how the explanation reads. |
| Cost | ✅ Exactly one LLM call per recommendation request (batched across the top-ranked outfits), not one call per decision step — minimizes free-tier rate-limit exposure and directly supports the ≤5s latency target |
| Hardware fit | ✅ Zero local inference required (NFR-6) |
| Complexity vs. task shape | ✅ Matches the task exactly — a fixed four-step pipeline for a fixed four-step problem |
| Maintainability | ✅ Four plain, testable, independently unit-testable Python classes/functions (already named in Mermaid_Diagrams.md's class diagram: `ConstraintEngine`, `FashionKnowledgeEngine`, `PersonalizationLayer`, `LLMReasoningClient`). A beginner can read the code top to bottom and understand the full decision process — directly satisfies NFR-1. |
| Future extensibility | ✅ Each layer is independently swappable/tunable — new constraint rules, new scoring factors, new LLM models, or even a different weighting scheme can all be changed without touching the other layers |

**Verdict: Confirmed as the correct architecture for v1.**

---

## 5. Side-by-Side Summary

| Architecture | Explainable | Deterministic | Free-tier cost-safe | Matches task shape | Beginner-maintainable |
|---|---|---|---|---|---|
| Fine-tuned LLM | ❌ | ❌ | ❌ | ❌ | ❌ |
| Pure RAG | ⚠️ | ❌ | ⚠️ | ❌ | ⚠️ |
| Single Agent (tool-calling) | ⚠️ | ❌ | ⚠️ | ❌ | ⚠️ |
| Multi-Agent | ⚠️ | ❌ | ❌ | ❌ | ❌ |
| LangGraph | ✅ | ✅ | ✅ | ❌ (overkill) | ⚠️ |
| CrewAI | ⚠️ | ❌ | ❌ | ❌ | ❌ |
| MCP | n/a (different problem) | n/a | n/a | n/a | n/a |
| **CKPL workflow/hybrid (chosen)** | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## 6. When This Decision Should Be Revisited (Not Now — Recorded for Later)

| Trigger | What would become relevant |
|---|---|
| v3 capsule wardrobe / multi-day travel planning requires genuine multi-step planning with branching and backtracking (e.g. "plan 5 days of outfits that don't repeat, pack-light-optimized, weather-uncertain") | **LangGraph** — this is exactly the conditional, stateful, multi-step shape LangGraph is built for |
| v3 trend awareness needs to reason over a large, shifting corpus of fashion blogs/RSS content | **RAG** — unstructured, large, changing knowledge base is RAG's actual use case |
| You want other MCP-aware applications (not just this app's own chat UI) to query your wardrobe data | **MCP server** exposing wardrobe/profile as standardized tools — an integration layer, not a recommendation-engine change |
| A future feature genuinely needs autonomous negotiation between independent decision-makers with conflicting goals (not just weighted scoring) | **Multi-agent (CrewAI or similar)** — note: most apparent "conflicts" in styling (comfort vs. trend, budget vs. preference) are already fully expressible as weights, so this bar is intentionally high |

Until one of these triggers is actually hit, introducing any of these tools would be solving a problem the project doesn't have yet, at a real cost in complexity, latency, and free-tier budget.

---

## 7. Relationship to Existing Documents

This document does not introduce a new architecture — it formalizes and justifies the decision already made in:
- `PRD_AI_Stylist_v1.md` §3.3 — initial CKPL pipeline definition and "why not fine-tuning / RAG / multi-agent" reasoning
- `Architecture.md` §3 — CKPL layer responsibilities and structural enforcement guarantee
- `Flowchart.md` — the actual linear decision flow with the single feedback edge
- `Mermaid_Diagrams.md` §3 — the class diagram showing the one-way dependency chain (`LLMReasoningClient` reachable only through `PersonalizationLayer`)

No changes are required to the PRD, SRS, Architecture, or schema as a result of this document. This document exists so the *reasoning* behind the architecture is recorded explicitly, comparison-by-comparison, rather than only asserted.

---

## 8. Approval

**Status: Recommendation confirmed — CKPL workflow/hybrid architecture. No code to be written until you confirm this document, per standing project instructions.**
