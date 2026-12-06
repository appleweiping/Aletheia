# OPENCODE.md

OpenCode adapter for **Aletheia** (`aletheia`). Read [`AGENTS.md`](../AGENTS.md) as the authoritative source of truth.

## Workflow Summary

1. **Answer Lane**: Query compiled pages first via MCP `aletheia_context_pack` or `aletheia context L2 --query "..." --graph`. Cite `[W1..Wk]` with their `wiki/` paths.
2. **Crystallize Lane**: Promote reusable technical findings via `aletheia crystallize` after passing `aletheia scrub`.
3. **Verification Gate**: Run `aletheia compile`, `aletheia verify --strict-catalog`, unit tests (`tests/` + `scripts/`), and `python3 scripts/check_safety.py` before committing.
