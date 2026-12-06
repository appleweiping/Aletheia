<div align="center">

# Aletheia

**面向 AI 智能体的证据绑定增量认知知识编译器与子模预算上下文引擎**  
*Provenance-Bound Incremental Epistemic Knowledge Compiler & Submodular Context Engine for AI Agents*

[![License: MIT](https://img.shields.io/badge/License-MIT-0f172a.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-2563eb.svg)](pyproject.toml)
[![Dependencies: Zero](https://img.shields.io/badge/运行时依赖-零第三方依赖%20(纯标准库)-059669.svg)](pyproject.toml)
[![MCP Protocol](https://img.shields.io/badge/MCP-2024--11--05%20Stdio-0d9488.svg)](src/aletheia/mcp_server.py)
[![Compiler Studio](https://img.shields.io/badge/在线演示-Compiler%20Studio-0f766e.svg)](https://appleweiping.github.io/Aletheia/studio/)
[![Live Corpus](https://img.shields.io/badge/自举公开语料-1%2C063%20篇技术文档-d97706.svg)](wiki/index.md)

[**English**](README.md) · [**简体中文**](README.zh-CN.md) · [**交互式编译器工作台 (Compiler Studio)**](https://appleweiping.github.io/Aletheia/studio/) · [**在线知识图谱站点 (Quartz)**](https://appleweiping.github.io/Aletheia/) · [**核心架构文档**](wiki/concepts/aletheia-architecture.md) · [**实证评测报告**](wiki/analyses/aletheia-corpus-benchmark.md)

</div>

---

得名于古希腊神话中的真理与「去蔽」女神 **Aletheia**（*Ἀλήθεια*，阿勒忒亚；词源 *a-letheia* 意为「不遗忘 / 去蔽」，直面并抵抗遗忘之河 *Lethe* 的静默侵蚀），**Aletheia** 将基于 Git 管理的纯文本 Markdown 知识库，从松散的笔记文件夹彻底重构为**确定性、具备密码学证据溯源与认识论一致性校验的知识编译器（Epistemic Knowledge Compiler）及预算约束上下文运行时（Submodular Context Runtime）**——原生服务于各类编码与推理智能体（Claude Code、Codex、OpenCode、Cursor、Windsurf 等）以及人类双栈工作台（**Obsidian** 与 **Quartz** 静态图谱站点）。

Andrej Karpathy 提出的 *LLM Wiki* 范式指明了用「持续编译维护的 Markdown 知识库」替代「每次查询从零检索切片的传统 RAG」的方向；然而，仅靠提示词（Prompt/Skill）维护的朴素 LLM Wiki 在规模突破数百篇后会迅速遭遇**增量变更静默腐化、枢纽节点污染、跨页事实矛盾堆积、以及 Top-$K$ 上下文冗余截断**。**Aletheia** 补齐了从「玩具级提示词模板」到「生产级知识编译器」缺失的核心中间表示与验证机制：**Tarjan-SCC 环安全 Merkle 依赖图与增量脏传播波前规划**、**有向符号三角矛盾与超期替代链（Supersession）静态审计**、**抗枢纽类型化个性化 PageRank（Typed-PPR）**、**单调子模边际收益（Submodular Marginal Gain）预算上下文打包**，以及**零第三方依赖的原生 JSON-RPC 2.0 Stdio MCP 服务器**。

<div align="center">
  <img src="assets/aletheia-framework.png" alt="Aletheia 架构与问题诊断总览图" width="100%" />
</div>

---

## 目录

- [交互式编译器工作台（在线体验与实机演示）](#交互式编译器工作台在线体验与实机演示)
- [朴素 LLM Wiki 与传统 RAG 的三大结构性痛点](#朴素-llm-wiki-与传统-rag-的三大结构性痛点)
- [核心四阶段编译器与运行时架构](#核心四阶段编译器与运行时架构)
- [与主流智能体知识系统对比矩阵](#与主流智能体知识系统对比矩阵)
- [1,063 篇真实技术语料库实证基准测试](#1063-篇真实技术语料库实证基准测试)
- [60 秒快速上手](#60-秒快速上手)
- [零配置原生 MCP 接入指南（Claude Code / Codex / Cursor / OpenCode）](#零配置原生-mcp-接入指南claude-code--codex--cursor--opencode)
- [CLI 命令全景与 L0–L3 渐进式上下文分层](#cli-命令全景与-l0l3-渐进式上下文分层)
- [Python SDK 编程接口](#python-sdk-编程接口)
- [仓库目录结构与内置七大领域自举语料库](#仓库目录结构与内置七大领域自举语料库)
- [配置项与认识论安全门禁](#配置项与认识论安全门禁)

---

## 交互式编译器工作台（在线体验与实机演示）

无需部署任何后端数据库，直接在浏览器中基于 1,063 篇真实编译产物交互体验四大编译器核心阶段——[**点击打开在线 Aletheia Compiler Studio**](https://appleweiping.github.io/Aletheia/studio/)，或在本地一行命令启动 `aletheia studio`：

<div align="center">
  <a href="https://appleweiping.github.io/Aletheia/studio/">
    <img src="assets/aletheia-studio-demo.gif" alt="Aletheia Compiler Studio 交互式实机演示" width="100%" />
  </a>
</div>

- **Stage 3 — 子模优化 vs. 朴素 Top-$K$ 上下文实验室**：实时拖动字符总预算滑块（`1,200–6,800` 字符）与引文槽位数，直观对比 Aletheia 正交子模预算分配（`[W1..Wk]` + 实时 SHA-256 重绑定）与传统 Top-$K$ 前缀截断在多维议题覆盖率及词集重叠率上的差距。
- **Stage 1 — Tarjan-SCC Merkle 脏传播模拟器**：点击任意上游文献或概念节点模拟变更，实时追踪 `Seed Edit → Wave 1 → Wave 2` 拓扑重编译波前与 Merkle 哈希级联失效过程（其余 `1,050+` 篇页面保持缓存复用）。
- **Stage 2 — 认识论矛盾张力与确证保持度曲线**：确定性检出 1,940 条结构化声明中的跨页极性冲突，并动态绘制多源确证半衰期延展曲线 $R(p, t)$（支持一键切换深浅双色工程主题）。
- **Stage 4 — 零依赖 Stdio MCP 协议报文检查器**：逐帧查看 `aletheia_context_pack`、`aletheia_verify`、`aletheia_compile_plan` 及 `aletheia://page/{id}` 的标准 JSON-RPC 2.0 双向通信载荷。

---

## 朴素 LLM Wiki 与传统 RAG 的三大结构性痛点

1. **静默级联失配与证据脱钩（Silent Cascade Drift & Unbound Provenance）**：
   当底层 `raw/` 原始文献或核心 `concept` 概念页发生更新时，下游依赖它的 `analysis`、`comparison` 与 `synthesis` 综述页不会收到任何失效通知，导致陈旧结论静默残留；同时，缺乏正文与元数据的防篡改哈希重绑定，且传统全文缓存往往重复存储多份正文导致 Git 仓库急剧膨胀（旧版单索引高达 32 MB）。
2. **枢纽污染与矛盾盲区（Hub Flood & Contradiction Blindness）**：
   将所有 `[[wikilinks]]` 视为无类型等价边，会导致 `index`、`home` 等高连接度导航枢纽在 1-hop 图扩展时垄断候选槽位；与此同时，跨页面的正负极性冲突声明、不平衡的 `supports`/`contradicts` 符号三角、以及未折叠的多跳 `superseded_by` 替代链长期潜伏而无法被确定性检出。
3. **Top-$K$ 冗余截断与环境强耦合（Redundant Top-$K$ Collapse & Protocol Coupling）**：
   独立打分的 Top-$K$ 检索会将多篇高度同质化的背景定义塞入上下文窗口，浪费逾 60% 的字符预算并挤占长尾子议题与反方论据；直接信任缓存路径还会带来本机路径或敏感层泄露风险。

---

## 核心四阶段编译器与运行时架构

### Stage 1：证据绑定的认识论中间表示与增量 Merkle 编译器（`ir.py`, `compiler.py`, `codegraph.py`）

- **物理边界隔离与入库前脱敏（Confinement & Scrubbing）**：基于不跟随符号链接/软连接的 `os.scandir` 遍历，严格将编译域锁定在公开 `wiki/*.md` 内，阻断任何目录穿越；`aletheia scrub` 在入库与结晶前自动拦截 API 密钥（`sk-*`、`ghp_*`、`AKIA*`）、私钥块及本机工作台隐私路径。
- **结构化 `PageIR` 提取**：将每篇 Markdown 编译为带行号区间与 SHA-256 摘要的标题级片段 `SectionSpan`、结构化声明 `ClaimRecord`（支持 `EXTRACTED`、`INFERRED`、`AMBIGUOUS`、`UNVERIFIED` 置信分类、关联实体、$\pm 1$ 极性及数值指标提取）、显式类型关系边 `TypedEdge`（`extends`、`supports`、`contradicts`、`compares`、`supersedes`、`depends-on`、`derived-from`）、三级符号消歧表（`canonical_id > stem > alias/title`）以及支持中英混合分词（Unicode + CJK Bigram）的五域 BM25F 词频表。
- **Tarjan 强连通分量环安全 Merkle 依赖图**：针对知识库中天然存在的概念互引环，采用 $O(V + E)$ Tarjan SCC 缩点后按逆拓扑序计算传递认识论摘要：
  $$H_{\text{merkle}}(u) = \operatorname{SHA256}\!\Big(h_{\text{self}}(u) \;\|\; \bigoplus_{r \in \text{Raw}(u)} h(r) \;\|\; \bigoplus_{v \in \text{Deps}(u)} \big(\operatorname{rel}(u,v) : H_{\text{merkle}}(v)\big)\Big)$$
- **Compact Catalog v3 与增量重编译波前**：紧凑归一化索引配合 `pages_sha256` 防篡改签名，将 `wiki/catalog.json` 体积压缩 **80.1%**（从 ~30–32 MB 降至 **5.93 MB**）；增量热编译仅耗时 **482 ms**（提速 **12.4×**），并通过 `aletheia compile --plan` 输出按拓扑波次排列的下游重编译影响面（`Wave 1 → Wave 2 → ...`）。

### Stage 2：认识论矛盾验证器与多源确证信念生命周期（`verifier.py`, `crystallizer.py`）

- **符号张力与极性分歧审计**：自动检测未声明反方章节的显式 `contradicts` 边、同源正负双重关系冲突、不平衡符号三角（$u \xrightarrow{+} w, v \xrightarrow{+} w, u \xleftrightarrow{-} v$），以及指向同一实体但极性相反的跨页核心声明。
- **替代链（Supersession）与严格新鲜度门禁**：检测 `superseded_by` 循环依赖、未折叠多跳链（$A \to B \to C$）以及仍引用已废弃旧页而未链接新页的活跃笔记，并修复了旧版 `lint` 漏报 `catalog_status: stale` 的静默缺陷。
- **抗枢纽类型化个性化 PageRank（Hub-Penalized Typed-PPR）**：清零导航枢纽传播权重，按入度对数抑制泛化大节点，并放大高信息量语义关系权重：
  $$w(u \to v) = \frac{\rho(\operatorname{rel}(u, v))}{\big(\log_2(2 + d_{\text{in}}(v))\big)^\gamma}, \qquad \gamma = 0.85,\; \alpha_{\text{ppr}} = 0.20$$
- **多源确证加权信念保持度模型**：同时支持数值与分类标签先验 $c_0(p)$（`EXTRACTED`: 0.95、`INFERRED`: 0.80、`AMBIGUOUS`: 0.55、`UNVERIFIED`: 0.35），并用独立源支撑数 $k_{\text{ind}}(p)$ 与非枢纽被引数 $d_{\text{cite}}(p)$ 动态延展有效半衰期：
  $$R(p, t) = c_0(p)\cdot 2^{-\Delta t / \tau_{\text{eff}}(p)}, \qquad \tau_{\text{eff}}(p) = \tau_{\text{type}}(p)\Big(1 + \alpha\ln(1 + k_{\text{ind}}(p)) + \beta\ln(1 + d_{\text{cite}}(p))\Big)$$

### Stage 3：子模预算约束上下文编译器（`packager.py`）

- **混合候选池构建**：将五域加权 BM25F（`3.5t + 2.5g + 2.0h + 1.8c + 1.0b`）与按种子轮询均衡配额的 Typed-PPR 图发现通道通过倒数秩融合（RRF）合并，自动降权已被替代的历史页。
- **代价归一化子模边际收益选择**：在总预算 $B_{\text{total}}$ 与单页上限 $B_{\text{source}}$ 约束下，按延迟贪心策略最大化查询词 IDF 覆盖收益并惩罚片段间 Jaccard 词集重叠：
  $$\Delta F(s \mid S) = \operatorname{Rel}(q, s) + \lambda_c \!\!\sum_{t \in (\mathcal{T}(q)\cap s)\setminus \operatorname{Cov}(S)}\!\! \operatorname{idf}(t) \;-\; \lambda_r \max_{s' \in S} J(s, s'), \qquad u(s \mid S) = \frac{\Delta F(s \mid S)}{|s|^\eta}$$
- **失效关闭（Fail-Closed）实时 SHA-256 重绑定**：检索打包阶段从磁盘实时重读 `wiki/*.md`，校验物理路径与规范 ID 一致性，生成 `[W1..Wk]` 引用及 `page_sha256` / `section_sha256`，自动剥离本机路径或带参 URL 凭证，并附带 `epistemic_warnings` 冲突/替代预警。

### Stage 4：原生协议智能体接口与双栈发布运行时（`mcp_server.py`, `cli.py`, `obsidian.py`, `site/`）

- **零依赖双帧格式 Stdio MCP Server**：基于纯 Python 标准库实现 JSON-RPC 2.0，自动识别换行分隔 JSON-RPC（MCP 2024-11-05+）与 `Content-Length` 帧头协议。
- **闭环知识结晶（Crystallization）**：`aletheia crystallize` 将高价值问答、多源分析或对比矩阵经脱敏校验后落盘至 `wiki/`，自动同步 `wiki/index.md`、`wiki/log.md` 与增量 Merkle 索引。
- **人类双栈可视化**：一键导出 `.obsidian/` 配置、架构画布（Canvas）及仪表盘，并通过 GitHub Actions 自动构建部署 Quartz 静态知识图谱网站。

---

## 与主流智能体知识系统对比矩阵

| 对比维度 | 传统切片向量 RAG | 提示词型 LLM Wiki (`karpathy-llm-wiki`, `claude-obsidian`) | 实体抽取型 GraphRAG (`GraphRAG`, `LightRAG`) | 时序图记忆系统 (`Graphiti`, `Cognee`) | **Aletheia** |
| --- | --- | --- | --- | --- | --- |
| **权威存储介质** | 黑盒向量库 | 纯 Markdown + Git | Parquet / KV / Neo4j | 外部图数据库 | **纯 Markdown + Git + 防篡改紧凑 IR v3** |
| **增量变更脏传播** | 单文件重新切片 | 无（依赖人工触发 LLM） | 昂贵的 LLM 重抽取 | 事件流追加 | **Tarjan-SCC Merkle DAG + 拓扑波前规划** |
| **矛盾与演化审计** | 无 | 仅靠提示词软约束 | 社区摘要掩盖细节 | 边时间戳失效 | **符号三角 + 声明极性分歧 + 替代链静态审计** |
| **上下文装配优化** | Top-$K$ 余弦相似 | 读取 `index.md` 与全文 | 社区摘要拼接 | 混合 BFS + 重排 | **BM25F + 抗枢纽 PPR + 子模边际收益预算优化** |
| **引用可验证性** | 仅切片编号 | 未校验的 `[[链接]]` | 抽取三元组 ID | 会话事件 UUID | **实时磁盘 SHA-256 重绑定 (`[W1..Wk]`)** |
| **运行时外部依赖** | Embedding API + 数据库 | 无引擎代码 | 重度 LLM 调用 + 数据库 | 图数据库 + LLM API | **零第三方依赖（Python 3.10+ 纯标准库）** |
| **智能体与人类体验** | 仅 SDK / API | Skill + Obsidian | Python API | MCP + 图库 | **原生 Stdio MCP + 统一 CLI + Obsidian + Quartz** |

---

## 1,063 篇真实技术语料库实证基准测试

运行 `aletheia benchmark`（[`src/aletheia/benchmark.py`](src/aletheia/benchmark.py)）即可在本地数秒内完整复现以下实测指标：

### 1. 编译产物体积与增量 Merkle 加速比

| 指标 | 旧版全文冗余索引 (v2) | **Aletheia 紧凑归一化索引 (v3)** | 提升幅度 |
| --- | --- | --- | --- |
| **`wiki/catalog.json` 体积** | 29.76 MB（精简前为 32.0 MB） | **5.93 MB** | **−80.1%（较初始版缩减 −81.5%）** |
| **全量冷编译耗时（1,063 页 / 1,940 条声明 / 5,675 条边）** | — | **5,967 ms** | 完整 IR + Tarjan-SCC Merkle + 完整性封印 |
| **增量热编译耗时** | — | **482 ms** | **12.4× 加速**（未改动页面零重解析） |

### 2. 严格预算下上下文装配质量对比（`max_chars = 3,600`, `top_k = 5`, 8 组多维综合查询）

| 检索与上下文打包策略 | 查询子维度覆盖率 ↑ | 片段间两两 Jaccard 冗余度 ↓ | 无关泛化枢纽污染率 ↓ | 每千字符独立概念词数 ↑ |
| --- | --- | --- | --- | --- |
| **B1: 朴素 Top-K 词频截断** | 62.5% | 0.2500 | 18.8% | 46.1 |
| **B2: BM25 + 无惩罚 1-Hop 图扩展 (v2)** | 72.9% | 0.1334 | 10.0% | 57.9 |
| **Aletheia (BM25F + Typed-PPR + 子模优化)** | **85.4%** | **0.0372** | **12.5%** | **82.5** |

> 在相同的 3,600 字符硬预算下，**Aletheia** 将多维查询子议题覆盖率从 **62.5%** 提升至 **85.4%**（**+22.9 个百分点**），将引用片段间的重复率降低 **6.7 倍**（`0.2500 → 0.0372`），每千字符承载的独立有效概念密度提升 **+78.9%**（`46.1 → 82.5`）；同时在 7 类认识论与安全故障注入测试中实现 **7 / 7（100%）检出率**。

---

## 60 秒快速上手

仓库内置零外部依赖的 PEP 517/660 构建后端（`_aletheia_build.py`），无论联网还是完全离线环境均可直接安装 `aletheia` 命令：

```bash
git clone https://github.com/appleweiping/Aletheia.git
cd Aletheia

# 零外部依赖可编辑安装（离线/沙盒环境同样秒级成功）
pip install -e . --no-build-isolation

# 1. 查看知识库规模、声明/关系计数与索引状态
aletheia status

# 2. 增量 Merkle 编译与拓扑重编译波前预览
aletheia compile
aletheia compile --plan

# 3. 执行结构完整性、隐私边界、矛盾张力与替代链全量验证
aletheia verify --strict-catalog

# 4. 混合 BM25F + 抗枢纽 Typed-PPR 检索
aletheia search "calibrated uncertainty recommendation" --graph

# 5. 编译严格预算约束、带实时 SHA-256 证据绑定的 L2 上下文包
aletheia context L2 --query "LLM wiki incremental merkle contradiction" --graph --max-chars 4000
aletheia context L2 --query "LLM wiki incremental merkle contradiction" --graph --json

# 6. 运行实证基准评测或启动本地交互式编译器工作台
aletheia benchmark
aletheia studio --port 8765
```

---

## 零配置原生 MCP 接入指南（Claude Code / Codex / Cursor / OpenCode）

仓库根目录已内置开箱即用的 [`.mcp.json`](.mcp.json)。任何支持 MCP 的智能体均可通过 `stdio` 直接拉起 `aletheia mcp`，无需安装任何额外依赖包。

### Claude Code / Cursor / Windsurf 配置示例（`.mcp.json`）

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

### Codex 配置示例（`.codex/config.toml`）

```toml
[mcp_servers.aletheia]
command = "aletheia"
args = ["--root", "/path/to/Aletheia", "mcp"]
```

### MCP 暴露工具与资源清单

- **8 个确定性工具（Tools）**：`aletheia_context_pack`（子模预算证据包）、`aletheia_search`（混合图检索）、`aletheia_verify`（矛盾/替代/断链/泄露审计）、`aletheia_compile_plan`（增量脏传播波前）、`aletheia_crystallize`（安全脱敏与持久化结晶）、`aletheia_graph_neighbors`（类型图邻域与最短路径）、`aletheia_scrub`（敏感凭证与本机路径扫描）、`aletheia_status`（健康度与质量分统计）。
- **4 类只读资源（Resources）**：`aletheia://overview`、`aletheia://index`、`aletheia://schema`、`aletheia://page/{id}`。

---

## CLI 命令全景与 L0–L3 渐进式上下文分层

| 层级 / 子命令 | 功能说明 | 示例命令 |
| --- | --- | --- |
| **`L0` 全局定向包** | 读者偏好、项目目标、架构总览与最近维护日志标题 | `aletheia context L0` |
| **`L1` 导航目录层** | 完整人类可读主索引 `wiki/index.md` | `aletheia context L1` |
| **`L2` 证据上下文包** | 子模预算优化 + 实时 SHA-256 重绑定的 `[W1..Wk]` 段落级引文包 | `aletheia context L2 -q "ReAct tool agents" --graph --json` |
| **`L3` 权威单页全文** | 受物理边界保护的指定公开页完整 Markdown | `aletheia context L3 --page concepts/aletheia-architecture` |
| **`compile`** | 增量或 `--full` 全量编译，或 `--plan` 查看脏传播波前 | `aletheia compile` / `aletheia compile --plan` |
| **`verify`** | 断链、歧义、未入索引、隐私泄露、矛盾三角与替代链验证 | `aletheia verify --strict-catalog` |
| **`lifecycle`** | 多源确证加权信念衰减与陈旧候选页审计 | `aletheia lifecycle --json` |
| **`crystallize`** | 将可复用结论脱敏写入 `wiki/` 并自动更新索引/日志/Merkle 图 | `aletheia crystallize --title "..." --type analysis --from-file memo.md` |
| **`scrub`** | 入库前扫描并生成非破坏性脱敏副本（`--apply`） | `aletheia scrub raw/inbox/draft.md --apply` |
| **`graph`** | 查询知识图谱统计、$k$ 跳语义邻居、最短路径或导出拓扑 | `aletheia graph stats` |
| **`codegraph`** | Python/JS/TS 静态 AST 模块依赖与修改爆炸半径分析 | `aletheia codegraph blast-radius src/aletheia/ir.py` |
| **`obsidian`** | 导出刷新 `.obsidian/`、架构画布与工作台仪表盘 | `aletheia obsidian export` |
| **`studio`** | 本地启动或静态导出交互式编译器工作台（别名 `demo`） | `aletheia studio --port 8765` / `aletheia studio --export dist/studio` |
| **`health`** | 页面质量评分分布与非破坏性元数据自愈（`--fix`） | `aletheia health --fix --dry-run` |

---

## Python SDK 编程接口

```python
from aletheia import (
    compile_wiki,
    verify_wiki,
    build_context_pack,
)

catalog, report = compile_wiki(".", incremental=True)
verification = verify_wiki(".", require_fresh_catalog=True)
assert verification.ok

pack = build_context_pack(
    ".",
    catalog,
    query="submodular context packaging merkle provenance",
    top=5,
    max_chars=4000,
    use_graph=True,
)
for c in pack["citations"]:
    print(f"[{c['citation_id']}] {c['title']} -> {c['path']} ({c['page_sha256'][:12]})")
```

---

## 仓库目录结构与内置七大领域自举语料库

仓库自带经严格清洗与交叉验证的 **1,063 篇纯技术公开语料**，涵盖七大核心领域：
1. **认识论知识编译与智能体架构**（`aletheia-architecture`、`llm-wiki`、`agentic-knowledge-systems-2026` 等）
2. **大模型推荐系统与校准不确定性建模**（`llm-based-recommendation`、`uncertainty`、`truce-rec`、`tgl-rec` 等）
3. **语言智能体推理与基准测试**（Shunyu Yao 公开论文与项目图谱、`donebench`、`analog-agent` 等）
4. **Andrej Karpathy 深度学习与 LLM 公开技术语料**（172 篇编译源笔记与专题图谱）
5. **OpenAI Cookbook 智能体工程与评测实践**（235 篇结构化工程案例与分类学）
6. **编码智能体系统提示词与工具契约语料**（353 篇提示词模式与分类汇总）
7. **现代前端与静态知识图谱发布框架**（Quartz、Astro、Next.js、VitePress、Fumadocs 等 129+ 篇架构笔记）

---

## 配置项与认识论安全门禁

可在仓库根目录通过 `aletheia.toml`（或 `.aletheia.json`）及环境变量（`ALETHEIA_ROOT`、`ALETHEIA_SEMANTIC_URL`）自定义编译器与检索超参数。每次提交均经过 Ubuntu 与 Windows 双平台 GitHub Actions 全量单元测试、防篡改摘要验证、严格目录一致性门禁与 [`scripts/check_safety.py`](scripts/check_safety.py) 零泄露安全扫描。

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源发布。
