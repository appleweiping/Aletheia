---
title: "Compilation & Maintenance Log"
type: log
status: active
created: 2026-04-21
updated: 2026-12-03
tags:
  - log
  - aletheia
---

# Compilation & Maintenance Log

Append-only chronological record of major corpus ingests, epistemic verifications, and architectural milestones.

## [2026-04-21 10:00] bootstrap | Initial three-layer Markdown knowledge base

- Established `raw/`, `wiki/`, and `.wiki-schema.md` separation alongside [[llm-wiki]] and [[llm-wiki-vs-rag]].

## [2026-05-15 14:20] batch-ingest | Public AI, Agentic Reasoning & Cookbook Corpora

- Compiled public technical corpora into `wiki/sources/`: [[karpathy-public-work]], [[shunyu-yao-public-corpora]], [[openai-cookbook]], [[codex-prompt-corpus]], and [[frontend-frameworks-public]].

## [2026-06-19 20:25] upgrade | Typed relations, crystallization & privacy scrub

- Added initial typed wikilinks, crystallization workflows, and secret scrubbing across [[2026-06-19-llm-wiki-v2-pattern]].

## [2026-12-03 23:05] architecture | Aletheia v1.0.0 Epistemic Compiler Overhaul

- Refactored engine into `src/aletheia/` (`aletheia` v1.0.0) with zero-dependency PEP 517/660 packaging (`pyproject.toml`).
- Implemented Tarjan-SCC Merkle Dependency DAG & Normalized Compact Catalog v3 ([[incremental-merkle-compilation]]), shrinking catalog footprint by ~88%.
- Implemented signed contradiction triangle detection, claim polarity divergence auditing, supersession chain verification, Hub-Penalized Typed Personalized PageRank, and multi-source corroboration retention ([[epistemic-contradiction-and-drift]]).
- Implemented lazy-greedy Submodular Budgeted Context Packaging with live SHA-256 rebinding ([[submodular-context-packaging]]) and a native JSON-RPC 2.0 Stdio MCP server (`aletheia mcp`).
- Added [[aletheia-architecture]], [[agentic-knowledge-systems-2026]], and [[aletheia-corpus-benchmark]].
