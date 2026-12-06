---
title: "Overview"
type: overview
status: active
created: 2026-04-21
updated: 2026-12-03
tags:
  - overview
  - architecture
  - aletheia
---

# Overview

This page describes the architecture and domain layout of **Aletheia**.

## System Layers

1. **Raw Layer (`raw/`)** — Immutable public-safe primary materials and manifests.
2. **Compiled Public Wiki (`wiki/`)** — Interlinked Markdown pages (`concept`, `entity`, `topic`, `source`, `analysis`, `comparison`, `query`, `synthesis`, `timeline`) compiled into Normalized Compact Catalog v3 (`wiki/catalog.json`).
3. **Compiler & Runtime (`src/aletheia/`)** — Pure Python 3.10+ zero-dependency engine implementing Epistemic IR, Tarjan-SCC Merkle DAG incremental compilation, contradiction/supersession verification, submodular budgeted context packaging, codebase AST causal analysis, and a JSON-RPC 2.0 Stdio MCP server.
4. **Dual-Stack Publishing (`site/`, `.obsidian/`)** — Quartz static web publisher and Obsidian-compatible vault metadata.

## Active Public Domains

- [[aletheia-architecture]]
- [[llm-wiki]]
- [[agentic-knowledge-systems-2026]]
- [[llm-based-recommendation]]
- [[2026-04-21-llm-rec-research-map]]
- [[karpathy-public-work]]
- [[shunyu-yao-public-corpora]]
- [[openai-cookbook]]
- [[codex-prompt-corpus]]
- [[frontend-frameworks-public]]

## Section Entrypoints

- [[home]]
- [[index]]
- [[queries-home]]
- [[comparisons-home]]
- [[topics-home]]
- [[synthesis-home]]
- [[timelines-home]]
