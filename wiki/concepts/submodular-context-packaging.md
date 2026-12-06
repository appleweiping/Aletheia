---
title: "Submodular Context Packaging"
type: concept
status: active
created: 2026-12-03
updated: 2026-12-03
confidence: EXTRACTED
tags:
  - context-engineering
  - submodular-optimization
  - graphrag
  - aletheia
source_pages:
  - concepts/aletheia-architecture
  - comparisons/llm-wiki-vs-rag
source_files:
  - src/aletheia/packager.py
---

# Submodular Context Packaging

**Submodular Context Packaging** formulates agent context assembly as a budgeted facility-location and diversity optimization problem over heading-scoped wiki sections rather than naive top-$K$ document concatenation.

depends-on [[aletheia-architecture]]
compares [[llm-wiki-vs-rag]]

## Algorithmic Formulation

Given a query $q$ with IDF-weighted terms $\mathcal{T}(q)$, total character budget $B_{\text{total}}$, and per-source cap $B_{\text{source}}$:

1. **Candidate Pool Generation**: `search_bm25f` scores structured fields (`title` $3.5\times$, `tags` $2.5\times$, `headings` $2.0\times$, `claims` $1.8\times$, `body` $1.0\times$). When graph expansion is enabled, `typed_personalized_pagerank` propagates mass from top lexical seeds across relation-weighted, hub-penalized edges:
   $$w(u \to v) = \frac{\rho(\text{rel}(u, v))}{\big(\log_2(2 + d_{\text{in}}(v))\big)^\gamma}$$
2. **Cost-Normalized Greedy Marginal Gain**: Over live-rebound heading sections $s \in \mathcal{S}$, `submodular_select_excerpts` greedily maximizes query-term coverage while penalizing pairwise Jaccard overlap:
   $$\Delta F(s \mid S) = \text{Rel}(q, s) + \lambda_{\text{cov}}\!\!\sum_{t \in (\mathcal{T}(q)\cap s)\setminus \text{Cov}(S)}\!\!\text{idf}(t) - \lambda_{\text{red}}\max_{s' \in S}\text{Jaccard}(s, s')$$
   scaled by $\text{len}(s)^{-\eta}$ with seed-balanced discovery slots reserved for multi-hop graph evidence.
3. **Cryptographic Live Rebinding (`[W1..Wk]`)**: Every emitted citation re-verifies physical path confinement inside `wiki/`, computes live `page_sha256` and `section_sha256`, redacts unsafe local/private provenance, and attaches `epistemic_warnings` if the cited page has active `contradicts` or `superseded_by` edges.

## Counterpoints and Gaps

- INFERRED: Token-set Jaccard redundancy penalization captures lexical duplication deterministically in sub-millisecond latency, whereas paraphrased semantic duplication across multilingual notes requires an optional dense embedding adapter (`ALETHEIA_SEMANTIC_URL`).
