---
title: "Agentic Knowledge Systems Comparison (2026)"
type: comparison
status: active
created: 2026-12-03
updated: 2026-12-03
confidence: INFERRED
tags:
  - comparison
  - graphrag
  - llm-wiki
  - veriwiki
  - mcp
source_pages:
  - concepts/veriwiki-architecture
  - concepts/llm-wiki
  - comparisons/llm-wiki-vs-rag
---

# Agentic Knowledge Systems Comparison (2026)

A structured architectural evaluation comparing **VeriWiki** against five dominant paradigms for AI agent knowledge management in 2026: **Chunk Vector RAG**, **Prompt-Only LLM Wikis** (`karpathy-llm-wiki`, `claude-obsidian`), **Entity-Extraction GraphRAG** (`GraphRAG`, `LightRAG`), **Temporal Memory Graphs** (`Graphiti`, `Cognee`), and **Full-Stack Cloud Knowledge Platforms** (`WeKnora`, `TencentDB-Agent-Memory`).

extends [[llm-wiki-vs-rag]]
supports [[veriwiki-architecture]]

## Side-by-Side Capability Matrix

| Capability | Chunk Vector RAG | Prompt-Only LLM Wiki | GraphRAG / LightRAG | Temporal Memory (`Graphiti`) | **VeriWiki** |
| --- | --- | --- | --- | --- | --- |
| **Canonical Storage** | Opaque vector DB | Plain Markdown + Git | Parquet / Neo4j / KV | Graph DB (Neo4j/FalkorDB) | **Plain Markdown + Git + Compact IR v3** |
| **Incremental Dirty-DAG** | Re-chunk per file | Manual LLM edits | Expensive LLM re-indexing | Episode append stream | **Tarjan-SCC Merkle DAG + Wavefront Plan** |
| **Claim Provenance** | Chunk offset only | Unverified prose links | LLM-extracted triplets | Episode timestamps | **Live SHA-256 Span Rebinding (`[W1..Wk]`)** |
| **Contradiction Audit** | None | Prompt-time instruction | Community summarization | Temporal edge invalidation | **Signed Triangles + Claim Polarity + Supersession** |
| **Context Assembly** | Top-K cosine | Read `index.md` + full files | Community + text budget | Hybrid BFS + rerank | **BM25F + Hub-Penalized PPR + Submodular Gain** |
| **Runtime Footprint** | Embedding API + DB | Zero code (prompt only) | Heavy LLM indexing cost | External graph DB + LLM | **Zero-Dependency Python Stdlib + Stdio MCP** |
| **Human Inspectability** | Low | High (Obsidian) | Low (opaque tables) | Medium | **High (Obsidian Vault + Quartz Static Web)** |

## Key Architectural Takeaways

- EXTRACTED: **Prompt-only LLM Wikis** solve persistence and human readability (`Obsidian is the IDE; the wiki is the codebase`), but lack compiler passes: once a vault reaches 500–1,500 pages, `index.md` exceeds single-turn budgets, upstream edits cause silent downstream drift, and untyped hubs pollute link traversal.
- EXTRACTED: **Entity-Extraction GraphRAG and Temporal Graph DBs** excel over unstructured raw enterprise dumps where no curated Markdown exists, but require heavy LLM token expenditure at index time and sacrifice Git-native human authorship.
- INFERRED: **VeriWiki** occupies the compiler sweet spot between both worlds: Markdown files remain 100% human-owned in Git/Obsidian/Quartz, while a zero-dependency deterministic compiler enforces Merkle freshness, epistemic consistency, and submodular context efficiency.

## Counterpoints and Gaps

- INFERRED: When ingesting millions of uncurated raw PDFs or enterprise logs where human-readable Markdown pages are unnecessary, distributed vector/graph databases (`WeKnora`, `LightRAG`, `Qdrant`) scale better than Git-tracked Markdown repositories.
- AMBIGUOUS: Hybridizing VeriWiki's deterministic Markdown compiler with an optional local dense vector index (`VERIWIKI_SEMANTIC_URL`) offers complementary recall for cross-lingual paraphrases without introducing mandatory cloud dependencies.
