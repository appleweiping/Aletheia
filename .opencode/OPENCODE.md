# OPENCODE.md

OpenCode adapter for **VeriWiki** (`veriwiki`). Read [`AGENTS.md`](../AGENTS.md) as the authoritative source of truth.

## Workflow Summary

1. **Answer Lane**: Query compiled pages first via MCP `veriwiki_context_pack` or `veriwiki context L2 --query "..." --graph`. Cite `[W1..Wk]` with their `wiki/` paths.
2. **Crystallize Lane**: Promote reusable technical findings via `veriwiki crystallize` after passing `veriwiki scrub`.
3. **Verification Gate**: Run `veriwiki compile`, `veriwiki verify --strict-catalog`, unit tests (`tests/` + `scripts/`), and `python3 scripts/check_safety.py` before committing.
