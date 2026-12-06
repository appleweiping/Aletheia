# Workflows

Operational command vocabulary for **VeriWiki** (`veriwiki`).

## CLI & MCP Operations

| Command | Stage | Behavior |
| --- | --- | --- |
| `veriwiki status [--json]` | Telemetry | Summarize page/claim/edge counts, section breakdown, and catalog freshness. |
| `veriwiki compile [--full] [--plan]` | Stage 1 | Incrementally compile `wiki/` into Compact Catalog v3 (`wiki/catalog.json`), or preview dirty-propagation wavefronts (`--plan`). |
| `veriwiki verify [--strict-catalog] [--json]` | Stage 2 | Enforce broken/ambiguous link, index, counterpoint, privacy-leak, signed contradiction triangle, claim polarity, and supersession gates. |
| `veriwiki lifecycle [--json] [--apply]` | Stage 2 | Run multi-source corroboration-weighted belief retention (`R(p, t)`) audit. |
| `veriwiki scrub <file> [--apply]` | Stage 1/2 | Scan candidate files for secrets, tokens, PEM keys, and local workstation paths. |
| `veriwiki search <query> [--graph] [--json]` | Stage 3 | Rank pages via 5-field BM25F and optional Hub-Penalized Typed-PPR RRF. |
| `veriwiki context <L0\|L1\|L2\|L3> ...` | Stage 3 | Assemble progressive context packs; `L2` runs submodular marginal-gain optimization with live SHA-256 rebinding (`[W1..Wk]`). |
| `veriwiki crystallize --title ...` | Stage 4 | Scrub, format, write, index, log, and incrementally compile a new durable page. |
| `veriwiki graph <stats\|neighbors\|path\|export>` | Stage 2/4 | Traverse the typed knowledge graph. |
| `veriwiki codegraph <scan\|blast-radius>` | Stage 1/4 | Analyze Python/TS/JS AST module dependencies and change blast radius. |
| `veriwiki obsidian <export\|report\|...>` | Stage 4 | Refresh `.obsidian/`, Canvas, and Vault Dashboard, or query backlinks/tags. |
| `veriwiki studio [--export <dir>] [--port 8765]` | Stage 4 | Serve or export the interactive VeriWiki Compiler Studio workbench (`demo` alias). |
| `veriwiki benchmark [--json]` | Audit | Reproduce compiler footprint, incremental speedup, submodular coverage/redundancy, and fault-injection recall benchmarks. |
| `veriwiki mcp` | Stage 4 | Run the zero-dependency JSON-RPC 2.0 Stdio MCP server (`NDJSON` + `Content-Length`). |

## Canonical Maintainer Loop

1. **Ground**: Run `veriwiki context L2 --query "..." --graph` (or MCP `veriwiki_context_pack`) to answer with `[W1..Wk]` citations.
2. **Scrub & Ingest / Crystallize**: Validate raw inputs with `veriwiki scrub`, then write or crystallize pages with explicit `EXTRACTED`/`INFERRED` claims, typed links, and `## Counterpoints and Gaps`.
3. **Compile & Verify**: Run `veriwiki compile`, `veriwiki verify --strict-catalog`, and `python3 scripts/check_safety.py`.
4. **Publish**: Commit scoped changes and push; GitHub Actions validates Ubuntu + Windows gates and deploys Quartz to GitHub Pages.
