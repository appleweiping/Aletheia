# CLAUDE.md

Claude Code adapter for **Aletheia** (`aletheia`). Read [`AGENTS.md`](AGENTS.md) first as the canonical operating contract.

## Quick Commands

```bash
# Install zero-dependency CLI in editable mode (works offline)
pip install -e . --no-build-isolation

# Status, incremental Merkle compile, and strict verification
aletheia status
aletheia compile
aletheia compile --plan
aletheia verify --strict-catalog

# Budgeted submodular evidence pack ([W1..Wk]) & hybrid search
aletheia context L2 --query "<question>" --graph --max-chars 8000
aletheia search "<query>" --graph

# Crystallize durable knowledge, launch interactive Studio, & run safety check
aletheia crystallize --title "<Title>" --type <query|analysis|comparison|concept> --from-file <draft.md>
aletheia studio --port 8765
python3 scripts/check_safety.py
```

## MCP & Skill Discovery

- **MCP Server**: Configured automatically via [`.mcp.json`](.mcp.json) (`python3 -m aletheia --root . mcp`), exposing 8 tools (`aletheia_context_pack`, `aletheia_search`, `aletheia_verify`, `aletheia_compile_plan`, `aletheia_crystallize`, `aletheia_graph_neighbors`, `aletheia_scrub`, `aletheia_status`) and 4 resources (`aletheia://overview`, `aletheia://index`, `aletheia://schema`, `aletheia://page/{id}`).
- **Project Skill**: [`.claude/skills/aletheia/SKILL.md`](.claude/skills/aletheia/SKILL.md) → [`skills/aletheia/SKILL.md`](skills/aletheia/SKILL.md).
