---
name: veriwiki
description: Operate, compile, verify, query, and crystallize knowledge in VeriWiki using `veriwiki` CLI or `veriwiki mcp`.
---

# VeriWiki Skill (Claude Code / OpenCode Adapter)

Follow the canonical workflow in [skills/veriwiki/SKILL.md](../../../skills/veriwiki/SKILL.md) and [AGENTS.md](../../../AGENTS.md):

1. Prefer `veriwiki context L2 --query "..." --graph` (or MCP `veriwiki_context_pack`) for grounded `[W1..Wk]` answers.
2. Promote durable insights via `veriwiki crystallize`.
3. Gate every structural edit with `veriwiki compile` and `veriwiki verify --strict-catalog`.
