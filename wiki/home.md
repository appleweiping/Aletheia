---
title: "Aletheia"
type: overview
status: active
created: 2026-04-21
updated: 2026-12-03
tags:
  - aletheia
  - overview
  - knowledge-compiler
cssclasses:
  - dashboard
---

# Aletheia

**Provenance-Bound Incremental Epistemic Knowledge Compiler & Submodular Context Engine for AI Agents.**

**Language:** English · [中文](./zh/) · [日本語](./ja/) · **[Interactive Compiler Studio](https://appleweiping.github.io/Aletheia/studio/)**

> [!tip] Start here
> Press `Ctrl+K` or `/` to search the compiled public knowledge graph, or open the **[Interactive Compiler Studio](https://appleweiping.github.io/Aletheia/studio/)** to test submodular context packaging, Tarjan-SCC Merkle dirty wavefronts, and belief retention curves live.

## Command Center

| Stage / Lane | Role in Aletheia | Entry Points |
| --- | --- | --- |
| **Epistemic Architecture** | Four-stage compiler design, Merkle DAG, contradiction auditing, and submodular context packaging. | [[aletheia]], [[aletheia-architecture]], [[incremental-merkle-compilation]], [[epistemic-contradiction-and-drift]], [[submodular-context-packaging]] |
| **System Comparisons & Benchmarks** | Side-by-side evaluation against Chunk RAG, Prompt-Only LLM Wikis, GraphRAG, and Temporal Memory Graphs. | [[agentic-knowledge-systems-2026]], [[llm-wiki-vs-rag]], [[aletheia-corpus-benchmark]] |
| **Fast Grounded Queries** | Reusable technical Q&A compiled from maintained pages with live SHA-256 provenance. | [[queries-home]], [[how-aletheia-prevents-silent-cascade-drift]], [[when-to-use-submodular-context-packaging-over-top-k-rag]], [[how-to-connect-aletheia-mcp-server-to-coding-agents]] |
| **AI & Systems Knowledge Corpus** | Curated public corpora across LLMs, Agentic Reasoning, Uncertainty-Aware Recommendation, OpenAI Cookbook, and Modern Web Frameworks. | [[index|Catalog]], [[topics-home]], [[overview]], [[log]] |

## Active Technical Domains

- **Epistemic Knowledge Compilation** — [[aletheia-architecture]], [[llm-wiki]], [[personal-knowledge-systems]], [[obsidian-feature-parity]]
- **LLM-Based Recommendation & Calibrated Uncertainty** — [[llm-based-recommendation]], [[2026-04-21-llm-rec-research-map]], [[uncertainty]], [[truce-rec]], [[tgl-rec]]
- **Agentic Reasoning & Benchmarks** — [[shunyu-yao-public-corpora]], [[shunyu-yao-paper-map]], [[donebench]], [[analog-agent]], [[paper-orchestra]]
- **Foundational AI & Prompt Engineering** — [[karpathy-public-work]], [[karpathy-idea-map]], [[openai-cookbook]], [[codex-prompt-corpus]]
- **Modern Documentation & Web Shells** — [[frontend-frameworks-public]], [[frontend-framework-reuse-map]], [[quartz]], [[astro]], [[nextjs]]

## Quick Navigation

| I want to... | Open |
| --- | --- |
| launch the interactive Compiler Studio | [Aletheia Compiler Studio](https://appleweiping.github.io/Aletheia/studio/) |
| browse every compiled public page | [[index|Master Catalog]] |
| inspect Aletheia's compiler stages | [[aletheia-architecture]] |
| compare RAG vs. GraphRAG vs. Aletheia | [[agentic-knowledge-systems-2026]] |
| read compiled technical Q&A | [[queries-home]] |
| explore domain clusters | [[topics-home]] |
| inspect recent compilation logs | [[log]] |

## Operating Principles

- **Compile once, verify continuously**: Raw sources compile into provenance-bound Markdown pages tracked by a Tarjan-SCC Merkle DAG.
- **Explicit epistemic status**: Non-trivial claims declare `EXTRACTED`, `INFERRED`, `AMBIGUOUS`, or `UNVERIFIED`, and debated pages preserve `## Counterpoints and Gaps`.
- **Budgeted submodular grounding**: Agent context packs (`[W1..Wk]`) maximize IDF query coverage while penalizing pairwise redundancy and rebinding live SHA-256 digests.
- **Strict public/private isolation**: Physical confinement, symlink rejection, and pre-ingest secret scrubbing keep private data out of public builds.
