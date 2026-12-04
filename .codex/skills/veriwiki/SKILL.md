---
name: veriwiki
description: Operate, compile, verify, query, and crystallize knowledge in VeriWiki using `veriwiki` CLI or `veriwiki mcp`.
---

# VeriWiki Skill (Codex Adapter)

Follow the canonical workflow in [skills/veriwiki/SKILL.md](../../../skills/veriwiki/SKILL.md) and [AGENTS.md](../../../AGENTS.md):

1. Assemble budgeted `[W1..Wk]` evidence packs via `veriwiki context L2 --query "..." --graph` or MCP `veriwiki_context_pack`.
2. Crystallize reusable syntheses via `veriwiki crystallize`.
3. Validate with `veriwiki compile` and `veriwiki verify --strict-catalog` before committing.
