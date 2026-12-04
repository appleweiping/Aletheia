# Skills Layout

The canonical cross-agent skill specification for **VeriWiki** lives at [`skills/veriwiki/SKILL.md`](../../skills/veriwiki/SKILL.md).

Agent-specific entrypoints mirror it without duplicating divergent rules:

- `.claude/skills/veriwiki/SKILL.md` — Claude Code & OpenCode discovery path
- `.codex/skills/veriwiki/SKILL.md` — Codex discovery path
- `.mcp.json` — Zero-dependency `veriwiki mcp` stdio server registration
