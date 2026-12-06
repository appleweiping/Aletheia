# CLAUDE.md

Claude Code adapter for **VeriWiki** (`veriwiki`). Read [`AGENTS.md`](AGENTS.md) first as the canonical operating contract.

## Quick Commands

```bash
# Install zero-dependency CLI in editable mode (works offline)
pip install -e . --no-build-isolation

# Status, incremental Merkle compile, and strict verification
veriwiki status
veriwiki compile
veriwiki compile --plan
veriwiki verify --strict-catalog

# Budgeted submodular evidence pack ([W1..Wk]) & hybrid search
veriwiki context L2 --query "<question>" --graph --max-chars 8000
veriwiki search "<query>" --graph

# Crystallize durable knowledge, launch interactive Studio, & run safety check
veriwiki crystallize --title "<Title>" --type <query|analysis|comparison|concept> --from-file <draft.md>
veriwiki studio --port 8765
python3 scripts/check_safety.py
```

## MCP & Skill Discovery

- **MCP Server**: Configured automatically via [`.mcp.json`](.mcp.json) (`python3 -m veriwiki --root . mcp`), exposing 8 tools (`veriwiki_context_pack`, `veriwiki_search`, `veriwiki_verify`, `veriwiki_compile_plan`, `veriwiki_crystallize`, `veriwiki_graph_neighbors`, `veriwiki_scrub`, `veriwiki_status`) and 4 resources (`veriwiki://overview`, `veriwiki://index`, `veriwiki://schema`, `veriwiki://page/{id}`).
- **Project Skill**: [`.claude/skills/veriwiki/SKILL.md`](.claude/skills/veriwiki/SKILL.md) → [`skills/veriwiki/SKILL.md`](skills/veriwiki/SKILL.md).
