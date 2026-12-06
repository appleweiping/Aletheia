# Skills Layout

The canonical cross-agent skill specification for **Aletheia** lives at [`skills/aletheia/SKILL.md`](../../skills/aletheia/SKILL.md).

Agent-specific entrypoints mirror it without duplicating divergent rules:

- `.claude/skills/aletheia/SKILL.md` — Claude Code & OpenCode discovery path
- `.codex/skills/aletheia/SKILL.md` — Codex discovery path
- `.mcp.json` — Zero-dependency `aletheia mcp` stdio server registration
