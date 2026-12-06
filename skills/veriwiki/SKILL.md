---
name: veriwiki
description: Operate, compile, verify, query, and crystallize knowledge in a VeriWiki repository using the deterministic `veriwiki` CLI or native Stdio MCP server (`veriwiki mcp`). Use whenever answering questions from `wiki/`, ingesting new sources from `raw/`, auditing contradictions/supersession/links, assembling budgeted L0-L3 context packs, or maintaining the knowledge graph.
---

# VeriWiki Agent Skill

Use **VeriWiki** as a deterministic knowledge compiler and context engine rather than scanning raw Markdown files ad hoc.

## Two-Lane Operating Contract

1. **Fast Grounded Answer Lane (First)**:
   - Assemble a budgeted, live-rebound evidence pack (`[W1..Wk]`) via MCP tool `veriwiki_context_pack` or CLI:
     ```bash
     veriwiki context L2 --query "<question>" --graph --max-chars 8000
     ```
   - Cite `[W1]`, `[W2]`, ... with their authoritative `wiki/` paths. Escalate to `veriwiki context L3 --page <id>` only when full-page detail is needed.
2. **Durable Crystallization Lane (Second)**:
   - When an exchange produces reusable synthesis, comparisons, or technical Q&A, scrub sensitive paths (`veriwiki scrub <file>`) and crystallize into `wiki/`:
     ```bash
     veriwiki crystallize --title "<Title>" --type <query|analysis|comparison|concept|topic> --from-file <draft.md> --confidence <EXTRACTED|INFERRED>
     ```

## Core Compiler & Verification Commands

```bash
veriwiki status                             # Corpus scale & catalog freshness
veriwiki compile                            # Incremental Merkle IR -> Compact Catalog v3
veriwiki compile --plan                     # Preview dirty-propagation rebuild wavefront
veriwiki verify --strict-catalog            # Audit links, leaks, contradictions & supersession
veriwiki search "<query>" --graph           # BM25F + Hub-Penalized Typed-PPR search
veriwiki lifecycle --json                   # Corroboration-weighted belief retention audit
veriwiki graph stats                        # Typed knowledge-graph topology
veriwiki codegraph scan                     # Static AST codebase causal graph
veriwiki obsidian export                    # Refresh Obsidian vault, Canvas & Dashboard
veriwiki studio                             # Serve or --export interactive Compiler Studio workbench
veriwiki mcp                                # Launch zero-dependency JSON-RPC 2.0 Stdio MCP server
```

## Epistemic & Safety Rules

- Declare claim status with `EXTRACTED`, `INFERRED`, `AMBIGUOUS`, or `UNVERIFIED`.
- Include `## Counterpoints and Gaps` on `concept`, `topic`, `comparison`, `analysis`, and `synthesis` pages.
- Encode semantic relations explicitly (`extends [[...]]`, `supports [[...]]`, `contradicts [[...]]`, `compares [[...]]`, `supersedes [[...]]`).
- Never expose secrets, local workstation user paths, `wiki-private/`, or `raw/private-*` in public pages.
