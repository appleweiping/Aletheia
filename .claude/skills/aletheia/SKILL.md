---
name: aletheia
description: Operate, compile, verify, query, and crystallize knowledge in Aletheia using `aletheia` CLI or `aletheia mcp`.
---

# Aletheia Skill (Claude Code / OpenCode Adapter)

Follow the canonical workflow in [skills/aletheia/SKILL.md](../../../skills/aletheia/SKILL.md) and [AGENTS.md](../../../AGENTS.md):

1. Prefer `aletheia context L2 --query "..." --graph` (or MCP `aletheia_context_pack`) for grounded `[W1..Wk]` answers.
2. Promote durable insights via `aletheia crystallize`.
3. Gate every structural edit with `aletheia compile` and `aletheia verify --strict-catalog`.
