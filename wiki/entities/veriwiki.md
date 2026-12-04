---
title: "VeriWiki"
type: entity
status: active
created: 2026-12-03
updated: 2026-12-03
confidence: EXTRACTED
tags:
  - veriwiki
  - knowledge-compiler
  - epistemic-verification
  - mcp
aliases:
  - veriwiki-engine
  - WEIPING_WIKI
source_pages:
  - concepts/veriwiki-architecture
  - concepts/llm-wiki
source_files:
  - pyproject.toml
  - src/veriwiki/compiler.py
  - src/veriwiki/verifier.py
  - src/veriwiki/packager.py
---

# VeriWiki

**VeriWiki** is a provenance-bound incremental epistemic knowledge compiler and submodular context runtime for AI agents.

extends [[llm-wiki]]
compares [[llm-wiki-vs-rag]]

## Summary

- EXTRACTED: VeriWiki compiles plain Markdown sources into a content-addressed Intermediate Representation (`PageIR`, `SectionSpan`, `ClaimRecord`, `TypedEdge`) stored in Normalized Compact Catalog v3 (`wiki/catalog.json`).
- EXTRACTED: Unlike prompt-only LLM Wiki templates or chunk-based RAG pipelines, VeriWiki computes Tarjan SCC-safe Merkle dependency digests (`merkle_sha256`), audits cross-page epistemic contradictions and supersession chains, and optimizes retrieval budgets via monotone submodular marginal gain.
- EXTRACTED: VeriWiki exposes a zero-dependency JSON-RPC 2.0 Stdio MCP server (`veriwiki mcp`), a unified CLI (`veriwiki`), an Obsidian-compatible local vault layer, and a Quartz static publishing pipeline.

## Core Subsystems

1. **Incremental Merkle Compiler** — [[incremental-merkle-compilation]] (`src/veriwiki/compiler.py`)
2. **Epistemic Verifier & Belief Lifecycle Engine** — [[epistemic-contradiction-and-drift]] (`src/veriwiki/verifier.py`)
3. **Submodular Budgeted Context Packager** — [[submodular-context-packaging]] (`src/veriwiki/packager.py`)
4. **Protocol-Native MCP & Dual-Stack Publishing** — [[veriwiki-architecture]] (`src/veriwiki/mcp_server.py`, `site/`)

## Related Pages

- [[veriwiki-architecture]]
- [[agentic-knowledge-systems-2026]]
- [[veriwiki-corpus-benchmark]]
- [[obsidian-feature-parity]]
