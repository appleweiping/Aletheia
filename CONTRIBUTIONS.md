# Contributions & Prior Art

External paradigms and algorithmic foundations that informed **VeriWiki** (`veriwiki`). No upstream source code is copied; all compiler, verification, ranking, and MCP modules in `src/veriwiki/` are clean-room standard-library implementations.

## Foundational Paradigms & Inspirations

- **Karpathy LLM Wiki Pattern** ([karpathy/llm-wiki.md](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f))
  - Three-layer separation (`raw/`, `wiki/`, schema) and persistent Markdown compilation instead of stateless query-time chunk RAG.
- **Incremental Build Systems (Salsa / Bazel) & Tarjan SCC Condensation**
  - Inspired VeriWiki's cycle-safe `merkle_sha256` dependency DAG and topological dirty-propagation rebuild planner (`src/veriwiki/compiler.py`).
- **Signed Social / Epistemic Balance Theory & Belief Revision**
  - Informed VeriWiki's signed `supports`/`contradicts` triangle tension detector, claim polarity divergence audit, supersession chain checker, and corroboration-weighted retention curve (`src/veriwiki/verifier.py`).
- **Monotone Submodular Facility Location & Maximal Marginal Relevance (Lin & Bilmes, Carbonell & Goldstein)**
  - Grounded VeriWiki's cost-normalized lazy-greedy section selector (`submodular_select_excerpts` in `src/veriwiki/packager.py`), combining 5-field BM25F and Hub-Penalized Typed Personalized PageRank under strict character budgets.
- **Model Context Protocol (MCP) & Dual-Stack Markdown Publishing**
  - Informed the zero-dependency JSON-RPC 2.0 Stdio MCP server (`src/veriwiki/mcp_server.py`), Obsidian vault parity (`src/veriwiki/obsidian.py`), and [Quartz v4](https://quartz.jzhao.xyz/) static site adapter (`site/`).
