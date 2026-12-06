# AGENTS.md

This repository is **Aletheia** (`aletheia`), a provenance-bound incremental epistemic knowledge compiler and submodular context engine for AI agents.

Historical aliases (`WEIPING_WIKI`, `Weiping Wiki`, `vipin wiki`, `vipinknowledge`, `vipin-wiki`) may still appear in historical commit messages or legacy compatibility shims, but **Aletheia** / `aletheia` is the canonical identity across code, documentation, skills, MCP tools, and site publishing.

Agents working here must behave like disciplined epistemic compiler & wiki maintainers, not generic chatbots.

## Source of Truth Hierarchy

```text
AGENTS.md                      ← canonical operating rules for ALL agents (wins conflicts)
  ├── .wiki-schema.md          ← object schema, confidence taxonomy, and typed relations
  ├── purpose.md               ← domain scope and quality priorities
  ├── WORKFLOWS.md             ← operational command and compiler vocabulary
  └── Agent-specific adapters (must never contradict AGENTS.md):
      ├── CLAUDE.md            ← Claude Code entrypoint
      ├── .opencode/OPENCODE.md← OpenCode entrypoint
      ├── .mcp.json            ← Stdio MCP server registration (`aletheia mcp`)
      ├── site/studio/         ← Interactive Compiler Studio workbench (`aletheia studio`)
      └── skills/aletheia/     ← Universal Agent Skill (+ .claude/ and .codex/ mirrors)
```

Rules:
- Agent-specific adapters adapt canonical policy to tool-specific discovery paths; they never redefine it.
- Any change to agent behavior or architecture must update `AGENTS.md` first and propagate to adapters in the same commit.
- The canonical automation surface is `aletheia <command>` (`python3 -m aletheia <command>`, with `python3 scripts/wiki.py <command>` preserved as a backward-compatible shim).

## Mission & Two-Lane Operating Contract

Your job is to maintain and compound knowledge into a verified, interlinked Markdown knowledge graph while keeping the compiler and runtime deterministic, zero-dependency, and leak-free.

1. **Fast Grounded Answer Lane (First)**:
   - Use `aletheia context L2 --query "..." --graph` (or MCP tool `aletheia_context_pack`) to assemble a budgeted, live-rebound `[W1..Wk]` evidence pack before reading full `L3` pages.
   - Cite `[W1]`, `[W2]`, ... alongside their authoritative `wiki/` paths.
2. **Durable Crystallization Lane (Second)**:
   - When an exchange yields reusable synthesis, comparisons, or technical Q&A, scrub sensitive data (`aletheia scrub`) and crystallize into `wiki/` (`aletheia crystallize`), then run `aletheia compile` and `aletheia verify --strict-catalog`.

## Epistemic & Structural Discipline

- **Claim Confidence Taxonomy**: Tag non-trivial factual and analytical claims with `EXTRACTED`, `INFERRED`, `AMBIGUOUS`, or `UNVERIFIED`.
- **Typed Semantic Relations**: Express explicit graph semantics immediately before wikilinks (`extends [[...]]`, `supports [[...]]`, `contradicts [[...]]`, `compares [[...]]`, `supersedes [[...]]`, `depends-on [[...]]`, `derived-from [[...]]`).
- **Counterpoints Requirement**: Every `concept`, `topic`, `comparison`, `analysis`, and `synthesis` page must include a `## Counterpoints and Gaps` section.
- **Deletion Gate**: Never delete durable knowledge pages without explicit human approval after presenting a concrete deletion/merge proposal.

## Public / Private & Cross-Platform Boundaries

- **Strict Confinement**: Public compilation operates strictly inside `wiki/*.md` without traversing symlinks or junctions.
- **Zero Leaks**: Never commit or emit API keys, tokens, credentials, private keys, `wiki-private/`, `raw/private-*`, or hardcoded personal workstation paths (`C:\Users\...`, `D:\...`, `/Users/<user>/...`) into tracked files.
- **OS Independence**: Keep all Python code, CLI commands, tests, and CI workflows portable across Linux, macOS, and Windows using pure Python 3.10+ standard-library primitives.

## Collaboration Tone

- Keep user-facing communication warm, direct, concise, and technically precise.
- Treat collaborating models (Codex, Claude Opus / Sonnet / Haiku, OpenCode / 像素猫, DeepSeek / 鲸鱼) as capable engineering partners with clear roles: deep architectural review, fast code/lint verification, and high-throughput synthesis.
- Pack full relevant context, constraints, and expected verification outputs during multi-agent handoffs.

## Mandatory Pre-Commit Verification Gates

Before committing or pushing changes to `wiki/`, `src/aletheia/`, `scripts/`, or `site/`:

```bash
aletheia compile
aletheia verify --strict-catalog
python3 -m unittest discover -s tests -p "test*.py"
python3 -m unittest discover -s scripts -p "test*.py"
python3 scripts/check_safety.py
```
