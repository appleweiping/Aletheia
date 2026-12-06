<div align="center">

# Aletheia

**Provenance-Bound Incremental Epistemic Knowledge Compiler & Submodular Context Engine for AI Agents**

[![License: MIT](https://img.shields.io/badge/License-MIT-0f172a.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-2563eb.svg)](pyproject.toml)
[![Dependencies: Zero](https://img.shields.io/badge/Runtime%20Deps-Zero%20(Stdlib)-059669.svg)](pyproject.toml)
[![MCP Protocol](https://img.shields.io/badge/MCP-2024--11--05%20Stdio-0d9488.svg)](src/aletheia/mcp_server.py)
[![Compiler Studio](https://img.shields.io/badge/Live%20Demo-Compiler%20Studio-0f766e.svg)](https://appleweiping.github.io/Aletheia/studio/)
[![Live Corpus](https://img.shields.io/badge/Dogfooding%20Corpus-1%2C063%20Pages-d97706.svg)](wiki/index.md)

[**English**](README.md) · [**简体中文**](README.zh-CN.md) · [**Interactive Compiler Studio**](https://appleweiping.github.io/Aletheia/studio/) · [**Live Knowledge Graph (Quartz)**](https://appleweiping.github.io/Aletheia/) · [**Architecture Spec**](wiki/concepts/aletheia-architecture.md) · [**Benchmarks**](wiki/analyses/aletheia-corpus-benchmark.md)

</div>

---

Named after **Aletheia** (*Ἀλήθεια*, literally *a-letheia* — *"un-forgetting / unconcealment"*, opposing *Lethe*, the river of oblivion), the Greek goddess of truth and disclosure, **Aletheia** transforms plain, Git-versioned Markdown repositories from loose note folders into a **deterministic, provenance-verified knowledge compiler and budgeted context runtime** for AI agents (Claude Code, Codex, OpenCode, Cursor, Windsurf, and custom MCP pipelines) alongside human IDEs (**Obsidian** and **Quartz**).

While Karpathy's *LLM Wiki* pattern rightly shifts agent memory from stateless query-time chunk rediscovery to persistent Markdown synthesis (*"Obsidian is the IDE; the LLM is the programmer; the wiki is the codebase"*), prompt-only LLM Wikis and naive RAG pipelines break down as knowledge bases scale past a few hundred pages. **Aletheia** supplies the missing compiler middle-end and runtime: **Tarjan-SCC Merkle dependency tracking**, **signed contradiction and supersession verification**, **hub-penalized typed Personalized PageRank**, **monotone submodular context optimization**, and a **zero-dependency JSON-RPC 2.0 Stdio MCP server**.

<div align="center">
  <img src="assets/aletheia-framework.png" alt="Aletheia Framework Architecture" width="100%" />
</div>

---

## Table of Contents

- [Interactive Compiler Studio (Live Demo)](#interactive-compiler-studio-live-demo)
- [Diagnosed Bottlenecks in Naive LLM Wikis & RAG](#diagnosed-bottlenecks-in-naive-llm-wikis--rag)
- [Core Architecture: Four-Stage Epistemic Compiler](#core-architecture-four-stage-epistemic-compiler)
- [Comparison with Existing Knowledge Systems](#comparison-with-existing-knowledge-systems)
- [Empirical Benchmarks on Live 1,063-Page Corpus](#empirical-benchmarks-on-live-1063-page-corpus)
- [60-Second Quickstart](#60-second-quickstart)
- [Native MCP Server Integration (Claude Code, Codex, Cursor, OpenCode)](#native-mcp-server-integration-claude-code-codex-cursor-opencode)
- [CLI & Progressive Context Tiers (`L0`–`L3`)](#cli--progressive-context-tiers-l0l3)
- [Python SDK Usage](#python-sdk-usage)
- [Repository Layout & Live Dogfooding Corpus](#repository-layout--live-dogfooding-corpus)
- [Configuration & Epistemic Governance](#configuration--epistemic-governance)

---

## Interactive Compiler Studio (Live Demo)

Explore all four compiler stages interactively in your browser against real compiled telemetry from the 1,063-page corpus — **[open the live Aletheia Compiler Studio](https://appleweiping.github.io/Aletheia/studio/)** or run `aletheia studio` locally with zero external dependencies:

<div align="center">
  <a href="https://appleweiping.github.io/Aletheia/studio/">
    <img src="assets/aletheia-studio-demo.gif" alt="Aletheia Compiler Studio Interactive Demo" width="100%" />
  </a>
</div>

- **Stage 3 — Submodular vs. Top-$K$ Context Lab**: Sweep character budgets (`1,200–6,800` chars) and slot limits in real time to watch lazy-greedy submodular optimization pack orthogonal `[W1..Wk]` evidence spans (live SHA-256 rebound) vs. redundant Top-$K$ prefix truncation.
- **Stage 1 — Merkle Dirty-Propagation DAG**: Mutate upstream primary `source` or `concept` nodes on the Tarjan-SCC dependency subgraph to inspect topological rebuild wavefronts (`Seed Edit → Wave 1 → Wave 2`) while `1,050+` unaffected pages stay cached.
- **Stage 2 — Epistemic Tensions & Corroborated Retention**: Inspect deterministic claim-polarity divergences across 1,940 structured claims and plot multi-source corroborated retention curves $R(p, t)$ ($\tau_{\text{eff}}$ vs. uncorroborated $\tau_0$) in Light or Dark Mode.
- **Stage 4 — Zero-Dep Stdio MCP Wire Inspector**: Inspect authentic JSON-RPC 2.0 requests and deterministic responses for `aletheia_context_pack`, `aletheia_verify`, `aletheia_compile_plan`, and `aletheia://page/{id}` (`L3`).

---

## Diagnosed Bottlenecks in Naive LLM Wikis & RAG

1. **Silent Cascade Drift & Unbound Provenance**:
   In prompt-only LLM Wikis, editing a primary `raw/` document or foundational `concept` page leaves downstream `analysis`, `comparison`, and `synthesis` pages silently stale. Without transitive Merkle digests or live content-hash rebinding, agents cite outdated prose while triple-duplicated JSON caches bloat Git repositories (e.g., 32 MB full-body dumps).
2. **Hub Flood & Contradiction Blindness**:
   Treating all `[[wikilinks]]` as uniform untyped edges lets generic navigation hubs (`index`, `home`, collection roots) monopolize 1-hop graph expansion. Meanwhile, opposing claims across notes, unbalanced signed `supports`/`contradicts` triangles, and uncollapsed `A → B → C` supersession chains accumulate without static verification.
3. **Redundant Top-$K$ Context Collapse & OS Coupling**:
   Independent top-$K$ BM25 or cosine ranking packs near-duplicate introductory sections from related notes into the prompt window, wasting 60%+ of token budgets while starving tail aspects and counterpoints. Worse, trusting cached metadata without live SHA-256 rebinding risks leaking local workstation paths or private files.

---

## Core Architecture: Four-Stage Epistemic Compiler

### Stage 1: Provenance-Bound Epistemic IR & Merkle Compiler (`ir.py`, `compiler.py`, `codegraph.py`)

- **Physical Confinement & Pre-Ingest Scrubbing**: Non-following `os.scandir` traversal strictly confines compilation to public `wiki/*.md`, rejecting symlinks, junctions, and `..` path escapes while `aletheia scrub` blocks API keys (`sk-*`, `ghp_*`, `AKIA*`), PEM keys, and workstation user paths.
- **Structured `PageIR`**: Extracts heading-scoped `SectionSpan` line bounds + SHA-256 hashes, structured `ClaimRecord` statements (`EXTRACTED`, `INFERRED`, `AMBIGUOUS`, `UNVERIFIED`, subject entities, $\pm 1$ polarity, quantitative metrics), resolved `TypedEdge` relations (`extends`, `supports`, `contradicts`, `compares`, `supersedes`, `depends-on`, `derived-from`), tiered Obsidian/Quartz symbol resolution (`id > stem > alias/title`), and 5-field BM25F term vectors (`title`, `tags`, `headings`, `claims`, `body` with Unicode + CJK bigram tokenization).
- **Cycle-Safe Tarjan-SCC Merkle DAG**: Mutual concept cross-references are condensed via Tarjan's Strongly Connected Components ($O(V + E)$) before computing transitive digests:
  $$H_{\text{merkle}}(u) = \operatorname{SHA256}\!\Big(h_{\text{self}}(u) \;\|\; \bigoplus_{r \in \text{Raw}(u)} h(r) \;\|\; \bigoplus_{v \in \text{Deps}(u)} \big(\operatorname{rel}(u,v) : H_{\text{merkle}}(v)\big)\Big)$$
- **Compact Catalog v3 & Dirty Wavefronts**: Normalized serialization with a cryptographic `pages_sha256` tamper seal shrinks `wiki/catalog.json` by **80.1%** (from ~30–32 MB down to **5.93 MB**), while `aletheia compile --plan` emits topological rebuild wavefronts (`Wave 1 → Wave 2 → ...`) in **~480 ms** (**12.4×** faster than cold builds).

### Stage 2: Epistemic Verifier & Belief Lifecycle Engine (`verifier.py`, `crystallizer.py`)

- **Signed Tension & Claim Polarity Auditor**: Detects unacknowledged `contradicts` edges, dual-sign edges, unbalanced signed triangles ($u \xrightarrow{+} w$, $v \xrightarrow{+} w$, $u \xleftrightarrow{-} v$), and opposing-polarity `EXTRACTED`/`INFERRED` claims sharing topical terms on the same entity.
- **Supersession & Strict Freshness Gate**: Audits `superseded_by` cycles, uncollapsed multi-hop chains ($A \to B \to C$), stale active citations to superseded pages, missing `## Counterpoints and Gaps` on debatable types, and stale on-disk catalogs (`--strict-catalog`).
- **Hub-Penalized Typed Personalized PageRank**: Suppresses structural hubs and discounts high-in-degree generic nodes while amplifying typed epistemic conductance:
  $$w(u \to v) = \frac{\rho(\operatorname{rel}(u, v))}{\big(\log_2(2 + d_{\text{in}}(v))\big)^\gamma}, \qquad \gamma = 0.85,\; \alpha_{\text{ppr}} = 0.20$$
- **Multi-Source Corroboration Retention**: Models belief decay using both qualitative/numeric confidence priors $c_0(p)$ (`EXTRACTED`: 0.95, `INFERRED`: 0.80, `AMBIGUOUS`: 0.55, `UNVERIFIED`: 0.35) and corroboration-expanded half-life:
  $$R(p, t) = c_0(p)\cdot 2^{-\Delta t / \tau_{\text{eff}}(p)}, \qquad \tau_{\text{eff}}(p) = \tau_{\text{type}}(p)\Big(1 + \alpha\ln(1 + k_{\text{ind}}(p)) + \beta\ln(1 + d_{\text{cite}}(p))\Big)$$

### Stage 3: Submodular Budgeted Context Compiler (`packager.py`)

- **Hybrid Candidate Generation**: Combines 5-field BM25F (`3.5t + 2.5g + 2.0h + 1.8c + 1.0b`) with round-robin seed-balanced Typed-PPR discoveries via Reciprocal Rank Fusion, discounting superseded nodes.
- **Cost-Normalized Submodular Marginal-Gain Selection**: Selects heading-scoped spans $s \in \mathcal{S}$ under strict character budgets $(B_{\text{total}}, B_{\text{source}})$ by greedily maximizing coverage minus pairwise Jaccard overlap:
  $$\Delta F(s \mid S) = \operatorname{Rel}(q, s) + \lambda_c \!\!\sum_{t \in (\mathcal{T}(q)\cap s)\setminus \operatorname{Cov}(S)}\!\! \operatorname{idf}(t) \;-\; \lambda_r \max_{s' \in S} J(s, s'), \qquad u(s \mid S) = \frac{\Delta F(s \mid S)}{|s|^\eta}$$
- **Fail-Closed Cryptographic Rebinding (`[W1..Wk]`)**: Re-reads live `wiki/*.md` files at query time, verifies physical confinement and canonical ID match, computes `page_sha256` & `section_sha256`, redacts unsafe local paths or URL query tokens, and attaches `epistemic_warnings` (`contradicts`, `superseded_by`).

### Stage 4: Protocol-Native Agent & Publishing Runtime (`mcp_server.py`, `cli.py`, `obsidian.py`, `site/`)

- **Zero-Dependency Stdio MCP Server**: Auto-detects both newline-delimited JSON-RPC 2.0 (MCP 2024-11-05+) and `Content-Length` framed transports using pure Python stdlib.
- **Closed-Loop Crystallization**: `aletheia crystallize` runs secret scrubbing, routes durable syntheses into `wiki/`, updates `wiki/index.md` and `wiki/log.md`, and triggers incremental Merkle compilation.
- **Dual-Stack Human Publishing**: Generates `.obsidian/` vault configs, Architecture Canvas (`wiki/canvases/aletheia-architecture.canvas`), and Quartz static sites deployed via GitHub Actions.

---

## Comparison with Existing Knowledge Systems

| Dimension | Chunk Vector RAG | Prompt-Only LLM Wiki (`karpathy-llm-wiki`, `claude-obsidian`) | Entity GraphRAG (`GraphRAG`, `LightRAG`) | Temporal Memory Graphs (`Graphiti`, `Cognee`) | **Aletheia** |
| --- | --- | --- | --- | --- | --- |
| **Source of Truth** | Opaque vector store | Plain Markdown + Git | Parquet / KV / Neo4j | Graph DB (Neo4j/FalkorDB) | **Plain Markdown + Git + Sealed IR v3** |
| **Incremental Dirty-DAG** | Per-file re-chunk | None (manual LLM pass) | Costly LLM re-extraction | Append-only episodes | **Tarjan-SCC Merkle DAG + Wavefronts** |
| **Contradiction & Drift Audit** | None | Prompt-only instruction | Community summary | Edge timestamp invalidation | **Signed Triangles + Claim Polarity + Supersession** |
| **Context Optimization** | Top-$K$ cosine | Read `index.md` + full files | Community + token cap | Hybrid BFS + rerank | **BM25F + Hub-Penalized PPR + Submodular Gain** |
| **Citation Integrity** | Chunk ID only | Unverified `[[links]]` | Extracted entity IDs | Episode UUID | **Fail-Closed Live SHA-256 Rebinding (`[W1..Wk]`)** |
| **Runtime Dependencies** | Embedding API + DB | None (no engine) | Heavy LLM API + DB | Graph DB + LLM API | **Zero External Deps (Python 3.10+ Stdlib)** |
| **Agent + Human Interfaces** | Python SDK / REST | Agent Skill + Obsidian | Python CLI / API | MCP + Graph DB | **Stdio MCP + Unified CLI + Obsidian + Quartz** |

---

## Empirical Benchmarks on Live 1,063-Page Corpus

Reproduce every metric locally in seconds with `aletheia benchmark` ([`src/aletheia/benchmark.py`](src/aletheia/benchmark.py)):

### 1. Compiler Footprint & Incremental Merkle Speedup

| Metric | Legacy Full-Body Catalog (v2) | **Aletheia Compact Catalog (v3)** | Gain |
| --- | --- | --- | --- |
| **`wiki/catalog.json` Size** | 29.76 MB (32.0 MB pre-curation) | **5.93 MB** | **−80.1% (−81.5% vs. raw v2)** |
| **Cold Full Compile (1,063 pages, 1,940 claims, 5,675 edges)** | — | **5,967 ms** | Full IR + Tarjan-SCC Merkle + Seal |
| **Warm Incremental Merkle Compile** | — | **482 ms** | **12.4× speedup** |

### 2. Budgeted Context Assembly (`max_chars = 3,600`, `top_k = 5`, 8 Multi-Aspect Synthesis Queries)

| Method | Aspect Coverage ↑ | Pairwise Jaccard Redundancy ↓ | Off-Query Hub Pollution ↓ | Unique Terms / 1k Chars ↑ |
| --- | --- | --- | --- | --- |
| **B1: Naive Top-K Lexical** | 62.5% | 0.2500 | 18.8% | 46.1 |
| **B2: BM25 + Uniform 1-Hop (v2)** | 72.9% | 0.1334 | 10.0% | 57.9 |
| **Aletheia (BM25F + Typed-PPR + Submodular)** | **85.4%** | **0.0372** | **12.5%** | **82.5** |

> Submodular marginal-gain selection lifts multi-aspect coverage by **+22.9 pp** over Naive Top-$K$ (`62.5% → 85.4%`), cuts inter-citation redundancy by **6.7×** (`0.2500 → 0.0372`), and increases conceptual density by **+78.9%** (`46.1 → 82.5` unique terms / 1k chars). Across all 7 structural, epistemic, and privacy fault-injection classes, `aletheia verify` + `aletheia scrub` achieve **7 / 7 (100%) recall**.

---

## 60-Second Quickstart

Aletheia ships with its own zero-dependency PEP 517/660 build backend (`_aletheia_build.py`), so editable installation works **even in offline or air-gapped environments** without `setuptools` or internet access:

```bash
git clone https://github.com/appleweiping/Aletheia.git
cd Aletheia

# Zero-dependency editable install (works online or completely offline)
pip install -e . --no-build-isolation

# 1. Inspect corpus telemetry & catalog freshness
aletheia status

# 2. Incremental Merkle compilation -> Compact Catalog v3 (wiki/catalog.json)
aletheia compile
aletheia compile --plan          # Preview dirty-propagation rebuild wavefronts

# 3. Run full static, privacy, contradiction & supersession verification
aletheia verify --strict-catalog

# 4. Hybrid BM25F + Hub-Penalized Typed-PPR search
aletheia search "calibrated uncertainty recommendation" --graph

# 5. Compile a budgeted, submodular, SHA-256 rebound L2 evidence pack
aletheia context L2 --query "LLM wiki incremental merkle contradiction" --graph --max-chars 4000
aletheia context L2 --query "LLM wiki incremental merkle contradiction" --graph --json

# 6. Run the reproducible benchmark suite or launch the interactive Compiler Studio
aletheia benchmark
aletheia studio --port 8765
```

---

## Native MCP Server Integration (Claude Code, Codex, Cursor, OpenCode)

Aletheia includes a preconfigured [`.mcp.json`](.mcp.json) at the repository root. Any MCP-compatible coding agent can launch `aletheia mcp` directly over `stdio` with **zero third-party pip packages**.

### Claude Code / Cursor / Windsurf (`.mcp.json`)

```json
{
  "mcpServers": {
    "aletheia": {
      "command": "aletheia",
      "args": ["--root", "/path/to/Aletheia", "mcp"]
    }
  }
}
```

*(Or without installation: `"command": "python3", "args": ["-m", "aletheia", "--root", ".", "mcp"]` with `"PYTHONPATH": "src"`.)*

### Codex (`.codex/config.toml`)

```toml
[mcp_servers.aletheia]
command = "aletheia"
args = ["--root", "/path/to/Aletheia", "mcp"]
```

### Exposed MCP Surface

| Kind | Name | Description |
| --- | --- | --- |
| **Tool** | `aletheia_context_pack` | Compile budgeted submodular `[W1..Wk]` evidence packs with live SHA-256 digests and `epistemic_warnings`. |
| **Tool** | `aletheia_search` | Hybrid BM25F + Hub-Penalized Typed-PPR search across compiled pages. |
| **Tool** | `aletheia_verify` | Audit broken/ambiguous links, privacy leaks, signed contradiction triangles, claim polarity conflicts, and supersession chains. |
| **Tool** | `aletheia_compile_plan` | Compute Merkle dependency diffs, upstream temporal lag, and topological rebuild wavefronts. |
| **Tool** | `aletheia_crystallize` | Scrub secrets and promote verified Q&A, analyses, or comparisons into `wiki/` with index/log/catalog updates. |
| **Tool** | `aletheia_graph_neighbors` | Inspect global graph topology, $k$-hop semantic neighborhoods, or shortest paths. |
| **Tool** | `aletheia_scrub` | Scan raw text for API keys, credentials, PEM blocks, and workstation/private paths. |
| **Tool** | `aletheia_status` | Return corpus telemetry, quality score, claim/edge counts, and health diagnostics. |
| **Resource** | `aletheia://overview` | Architecture & domain overview (`wiki/overview.md`). |
| **Resource** | `aletheia://index` | Human-readable master catalog (`wiki/index.md`). |
| **Resource** | `aletheia://schema` | Epistemic object & relation specification (`.wiki-schema.md`). |
| **Resource** | `aletheia://page/{id}` | Full Markdown source of any public compiled page (`L3` tier). |

---

## CLI & Progressive Context Tiers (`L0`–`L3`)

| Tier / Command | Purpose | Example |
| --- | --- | --- |
| **`L0` Orientation** | Compact reader profile, purpose, overview, and recent log headings | `aletheia context L0` |
| **`L1` Navigation** | Master human-readable index (`wiki/index.md`), optionally paired with `L2` | `aletheia context L1` |
| **`L2` Evidence Pack** | Submodular budgeted `[W1..Wk]` section excerpts with live SHA-256 provenance | `aletheia context L2 -q "ReAct tool agents" --graph --json` |
| **`L3` Full Source** | Verified full Markdown page confined inside `wiki/` | `aletheia context L3 --page concepts/aletheia-architecture` |
| **`compile`** | Incremental or `--full` Merkle IR build, or `--plan` dirty-wavefront preview | `aletheia compile` / `aletheia compile --plan` |
| **`verify`** | Static + epistemic verification (`--strict-catalog`, `--json`) | `aletheia verify --strict-catalog` |
| **`lifecycle`** | Corroboration-weighted belief retention & staleness audit | `aletheia lifecycle --json` |
| **`crystallize`** | Route durable notes into `wiki/` + update index, log, and catalog | `aletheia crystallize --title "..." --type analysis --from-file memo.md` |
| **`scrub`** | Non-destructive secret & workstation-path redaction (`--apply`) | `aletheia scrub raw/inbox/draft.md --apply` |
| **`graph`** | Knowledge graph `stats`, `neighbors`, `path`, or `export` | `aletheia graph path sources/2026-04-21-llm-wiki-pattern concepts/aletheia-architecture` |
| **`codegraph`** | Static Python/JS/TS AST symbol & blast-radius analyzer | `aletheia codegraph blast-radius src/aletheia/ir.py` |
| **`obsidian`** | Refresh `.obsidian/`, Canvas, and Vault Dashboard (`export`, `report`, `backlinks`, `tags`) | `aletheia obsidian export` |
| **`studio`** | Serve or export the interactive Compiler Studio workbench (`demo` alias) | `aletheia studio --port 8765` / `aletheia studio --export dist/studio` |
| **`health`** | Quality score distribution and non-destructive self-healing (`--fix`) | `aletheia health --fix --dry-run` |

---

## Python SDK Usage

```python
from aletheia import (
    compile_wiki,
    verify_wiki,
    build_context_pack,
    plan_incremental_rebuild,
)

# 1. Compile or incrementally update the Epistemic IR catalog
catalog, report = compile_wiki(".", incremental=True)
print(f"Compiled {report.page_count} pages and {report.claim_count} claims in {report.elapsed_ms} ms")

# 2. Audit structural invariants, signed contradiction triangles & supersession chains
verification = verify_wiki(".", require_fresh_catalog=True)
assert verification.ok, verification.to_dict()

# 3. Assemble a submodular budgeted evidence pack with live SHA-256 rebinding
pack = build_context_pack(
    ".",
    catalog,
    query="submodular context packaging merkle provenance",
    top=5,
    max_chars=4000,
    use_graph=True,
)
for item in pack["citations"]:
    print(f"[{item['citation_id']}] {item['title']} ({item['path']} @ {item['page_sha256'][:12]})")
```

---

## Repository Layout & Live Dogfooding Corpus

```text
Aletheia/
├── src/aletheia/                 # Zero-dependency Python 3.10+ compiler & runtime
│   ├── config.py                 # Portable TOML/JSON/env AletheiaConfig
│   ├── ir.py                     # PageIR, SectionSpan, ClaimRecord, TypedEdge, confinement
│   ├── compiler.py               # Tarjan-SCC Merkle DAG, dirty wavefronts, Compact Catalog v3
│   ├── verifier.py               # Contradiction, polarity, supersession, Typed-PPR & retention
│   ├── packager.py               # BM25F + Typed-PPR + Submodular L0-L3 context compiler
│   ├── mcp_server.py             # JSON-RPC 2.0 Stdio MCP server (NDJSON + Content-Length)
│   ├── crystallizer.py           # Routed page crystallization & self-healing
│   ├── codegraph.py              # Static Python/TS/JS AST causal graph & blast radius
│   ├── obsidian.py               # Obsidian vault, Canvas & dashboard exporter
│   ├── studio.py                 # Interactive Compiler Studio bundle exporter & HTTP server
│   ├── benchmark.py              # Multi-baseline retrieval & fault-injection benchmark
│   └── cli.py                    # Unified `aletheia` CLI
├── wiki/                         # 1,063-page compiled public AI & systems showcase corpus
│   ├── concepts/                 # Compiler architecture, LLM-Wiki, uncertainty & agent patterns
│   ├── comparisons/              # Side-by-side architectural tradeoff matrices
│   ├── analyses/                 # Taxonomies, research maps & live benchmark reports
│   ├── queries/                  # Crystallized technical Q&A
│   ├── entities/                 # Systems, frameworks & researcher nodes
│   ├── topics/                   # Domain cluster maps
│   ├── sources/                  # Compiled Karpathy, Shunyu Yao, OpenAI Cookbook, Codex & Web corpora
│   ├── home.md / index.md        # Command Center & human-readable Master Catalog
│   └── catalog.json              # Tamper-sealed Normalized Compact Catalog v3
├── raw/                          # Immutable public-safe primary source manifests
├── skills/aletheia/SKILL.md      # Universal Agent Skill (+ .claude/ & .codex/ adapters)
├── site/                         # Quartz v4 static graph + `site/studio/` interactive workbench
├── scripts/                      # Compatibility CLI shims, site builders & safety gate
├── tests/                        # Unit, security, MCP stdio, Studio & Merkle DAG test suite
├── assets/                       # High-DPI framework architecture figure & recorded Studio demo GIF
├── AGENTS.md / .wiki-schema.md   # Canonical agent operating contract & epistemic schema
└── pyproject.toml                # PEP 621 package metadata + offline PEP 517/660 backend
```

---

## Configuration & Epistemic Governance

Optional repository-level settings can be placed in `aletheia.toml` (or `.aletheia.json`) and overridden via environment variables (`ALETHEIA_ROOT`, `ALETHEIA_SEMANTIC_URL`):

```toml
[aletheia]
default_max_chars = 12000
default_max_source_chars = 2400
default_top_k = 6
ppr_alpha = 0.20
hub_degree_exponent = 0.85
submodular_coverage_weight = 2.40
submodular_redundancy_weight = 3.20
drift_lag_days = 30
stale_retention_threshold = 0.35
```

### Verification & CI Quality Gates

Every push and pull request runs two automated pipelines:
- **[`wiki-quality.yml`](.github/workflows/wiki-quality.yml)** (Ubuntu + Windows): Compiles all Python packages, runs unit/security/MCP/Merkle test suites (`tests/` + `scripts/test_context_pack.py`), enforces `aletheia verify --strict-catalog` (`0` broken/ambiguous links, `0` unindexed pages, `0` private leaks), smoke-tests `[W1..Wk]` SHA-256 provenance rebinding, and runs [`scripts/check_safety.py`](scripts/check_safety.py).
- **[`deploy.yml`](.github/workflows/deploy.yml) & [`pages-health.yml`](.github/workflows/pages-health.yml)**: Builds the public `wiki/` tree via Quartz and verifies live GitHub Pages availability with zero private-layer leakage.

---

## License

Released under the [MIT License](LICENSE).
