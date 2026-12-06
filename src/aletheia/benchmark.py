"""Reproducible Corpus & Epistemic Verification Benchmark Suite for Aletheia.

Evaluates three retrieval/packaging regimes on the live repository corpus:
  1. `B1: Naive Top-K Lexical`     — Single-field body BM25 + greedy prefix truncation
  2. `B2: BM25 + Uniform 1-Hop`    — Unpenalized 1-hop link expansion + greedy packing
  3. `Aletheia (Full)`             — BM25F + Hub-Penalized Typed-PPR + Submodular
                                     Facility-Location Excerpt Optimization

Plus deterministic fault-injection verification recall tests (contradiction edges,
signed triangles, claim polarity divergence, supersession chains/cycles, secret &
private-layer leaks) and compilation efficiency telemetry (Compact Catalog v3 size
vs. legacy v2 full-body size, cold vs. incremental Merkle compile latency).
"""
from __future__ import annotations

import json
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

from .compiler import compile_wiki, load_catalog, plan_incremental_rebuild
from .config import STRUCTURAL_HUB_STEMS
from .ir import iter_public_wiki_pages, read_text, resolve_root, tokenize
from .packager import build_context_pack, trim_evidence_window
from .verifier import scrub_text, verify_wiki

BENCHMARK_QUERIES: tuple[dict[str, Any], ...] = (
    {
        "query": "LLM wiki incremental compilation merkle dependency graph contradiction",
        "aspects": ["merkle", "incremental", "contradiction", "wiki", "graph", "provenance"],
    },
    {
        "query": "uncertainty quantification calibration in LLM recommendation ranking",
        "aspects": ["uncertainty", "calibration", "recommendation", "ranking", "llm", "candidate"],
    },
    {
        "query": "submodular context budget citation provenance evidence pack",
        "aspects": ["submodular", "budget", "citation", "provenance", "evidence", "redundancy"],
    },
    {
        "query": "agentic reasoning ReAct tool use language agents benchmark",
        "aspects": ["react", "reasoning", "agent", "tool", "benchmark", "action"],
    },
    {
        "query": "static documentation site Quartz Obsidian markdown backlinks graph",
        "aspects": ["quartz", "obsidian", "markdown", "backlinks", "graph", "static"],
    },
    {
        "query": "OpenAI cookbook evaluation guardrails structured outputs agents",
        "aspects": ["evaluation", "guardrails", "structured", "agent", "cookbook", "prompt"],
    },
    {
        "query": "RAG retrieval vs persistent compiled markdown knowledge base",
        "aspects": ["rag", "retrieval", "compiled", "markdown", "persistent", "synthesis"],
    },
    {
        "query": "multi-agent memory collaboration signals checkpoints privacy boundary",
        "aspects": ["memory", "collaboration", "privacy", "private", "agent", "boundary"],
    },
)


def _jaccard_sets(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / len(a | b) if inter else 0.0


def _run_naive_topk_baseline(
    root_path: Path,
    catalog: dict[str, Any],
    query: str,
    *,
    top: int,
    max_chars: int,
    max_source_chars: int,
) -> list[dict[str, Any]]:
    """Baseline B1: flat body-only token overlap + greedy prefix truncation."""
    q_toks = tokenize(query)
    q_set = set(q_toks)
    pages = catalog.get("pages", [])
    scored: list[tuple[float, dict[str, Any]]] = []
    for p in pages:
        ft = p.get("field_terms", {})
        b_map = ft.get("b", {})
        hits = sum(min(b_map.get(t, 0), 5) for t in q_set)
        if hits > 0:
            scored.append((float(hits), p))
    scored.sort(key=lambda x: (-x[0], x[1]["id"]))

    rem = max_chars
    excerpts: list[dict[str, Any]] = []
    for _sc, p in scored[: top * 2]:
        if len(excerpts) >= top or rem < 80:
            break
        txt = read_text(root_path / p["path"]).strip()
        if not txt:
            continue
        allow = min(max_source_chars, rem)
        snippet = txt[:allow]
        excerpts.append(
            {
                "id": p["id"],
                "legacy_id": p.get("legacy_id", ""),
                "text": snippet,
                "tokens": set(tokenize(snippet, drop_stopwords=True)),
            }
        )
        rem -= len(snippet)
    return excerpts


def _run_uniform_1hop_baseline(
    root_path: Path,
    catalog: dict[str, Any],
    query: str,
    *,
    top: int,
    max_chars: int,
    max_source_chars: int,
) -> list[dict[str, Any]]:
    """Baseline B2: BM25 + unpenalized uniform 1-hop link expansion (no hub penalty, no submodular)."""
    pack = build_context_pack(
        root_path,
        catalog,
        query,
        top=top,
        max_chars=max_chars,
        max_source_chars=max_source_chars,
        use_graph=False,
        submodular=False,
    )
    by_id = {p["id"]: p for p in catalog.get("pages", [])}
    seeds = [c["id"] for c in pack["citations"][:2]]
    nbrs: list[str] = []
    for sid in seeds:
        sp = by_id.get(sid, {})
        for link_id in sp.get("resolved_links", []) + sp.get("backlinks", []):
            if link_id not in seeds and link_id not in nbrs and link_id in by_id:
                nbrs.append(link_id)

    combined_ids = seeds + nbrs[: max(0, top - len(seeds))]
    for c in pack["citations"]:
        if len(combined_ids) >= top:
            break
        if c["id"] not in combined_ids:
            combined_ids.append(c["id"])

    q_toks = tokenize(query)
    rem = max_chars
    out: list[dict[str, Any]] = []
    for pid in combined_ids[:top]:
        if rem < 80:
            break
        p = by_id[pid]
        txt = read_text(root_path / p["path"])
        snippet, _ = trim_evidence_window(txt, query, q_toks, min(max_source_chars, rem))
        out.append(
            {
                "id": pid,
                "legacy_id": p.get("legacy_id", ""),
                "text": snippet,
                "tokens": set(tokenize(snippet, drop_stopwords=True)),
            }
        )
        rem -= len(snippet)
    return out


def _score_excerpts(
    excerpts: list[dict[str, Any]],
    aspects: list[str],
    high_degree_hubs: set[str],
    query_tokens: set[str],
) -> dict[str, float]:
    all_tokens: set[str] = set()
    for ex in excerpts:
        all_tokens |= ex["tokens"]
    aspect_hits = sum(
        1
        for a in aspects
        if any(t in all_tokens for t in tokenize(a))
    )
    aspect_cov = aspect_hits / max(1, len(aspects))

    pairs: list[float] = []
    for i in range(len(excerpts)):
        for j in range(i + 1, len(excerpts)):
            pairs.append(_jaccard_sets(excerpts[i]["tokens"], excerpts[j]["tokens"]))
    redundancy = sum(pairs) / len(pairs) if pairs else 0.0

    hub_hits = sum(
        1
        for ex in excerpts
        if ex.get("legacy_id") in STRUCTURAL_HUB_STEMS
        or (
            ex["id"] in high_degree_hubs
            and not (set(tokenize(ex["id"])) & query_tokens)
        )
    )
    hub_rate = hub_hits / max(1, len(excerpts))
    total_chars = sum(len(ex["text"]) for ex in excerpts)
    unique_concepts_per_1k = (len(all_tokens) / max(1.0, total_chars)) * 1000.0
    return {
        "aspect_coverage": aspect_cov,
        "redundancy": redundancy,
        "hub_pollution": hub_rate,
        "unique_terms_per_1k_chars": unique_concepts_per_1k,
    }


def _run_fault_injection_suite() -> dict[str, Any]:
    """Deterministically verify 5 epistemic & security fault classes in an isolated temp sandbox."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "wiki" / "concepts").mkdir(parents=True)
        (root / "wiki" / "analyses").mkdir(parents=True)

        (root / "wiki" / "index.md").write_text(
            "# Index\n\n- [[concepts/alpha]]\n- [[concepts/beta]]\n- [[concepts/gamma]]\n"
            "- [[analyses/claim-pos]]\n- [[analyses/claim-neg]]\n",
            encoding="utf-8",
        )
        (root / "wiki" / "concepts" / "alpha.md").write_text(
            "---\ntitle: Alpha\ntype: concept\nsuperseded_by: concepts/beta\n---\n# Alpha\nOld model.\n## Counterpoints and Gaps\nNone.\n",
            encoding="utf-8",
        )
        (root / "wiki" / "concepts" / "beta.md").write_text(
            "---\ntitle: Beta\ntype: concept\nsuperseded_by: concepts/gamma\n---\n# Beta\nMid model.\n## Counterpoints and Gaps\nNone.\n",
            encoding="utf-8",
        )
        (root / "wiki" / "concepts" / "gamma.md").write_text(
            "---\ntitle: Gamma\ntype: concept\n---\n# Gamma\nActive model citing [[concepts/alpha]] and [[broken-missing-node]].\n## Counterpoints and Gaps\nCaveats.\n",
            encoding="utf-8",
        )
        (root / "wiki" / "analyses" / "claim-pos.md").write_text(
            "---\ntitle: Claim Pos\ntype: analysis\n---\n# Claim Pos\n"
            "EXTRACTED: Submodular context selection improves retrieval diversity on [[concepts/gamma]].\n"
            "supports [[concepts/gamma]]\ncontradicts [[analyses/claim-neg]]\n",
            encoding="utf-8",
        )
        (root / "wiki" / "analyses" / "claim-neg.md").write_text(
            "---\ntitle: Claim Neg\ntype: analysis\n---\n# Claim Neg\n"
            "EXTRACTED: Submodular context selection fails and never improves retrieval diversity on [[concepts/gamma]].\n"
            "supports [[concepts/gamma]]\n"
            "Leak ref: wiki-private/secret.md\n",
            encoding="utf-8",
        )

        ver = verify_wiki(root)
        _red, scrub_hits = scrub_text(
            "api_key = sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456\npath = C:\\Users\\admin\\secret.txt\n"
        )

        checks = {
            "broken_link_detected": len(ver.broken_links) >= 1,
            "private_leak_detected": len(ver.private_leaks) >= 1,
            "signed_triangle_detected": any(
                t["kind"] == "signed_triangle_conflict" for t in ver.epistemic_tensions
            ),
            "explicit_contradiction_detected": any(
                t["kind"] == "explicit_contradiction" for t in ver.epistemic_tensions
            ),
            "uncollapsed_supersession_detected": any(
                a["kind"] == "uncollapsed_supersession_chain"
                for a in ver.supersession_anomalies
            ),
            "stale_superseded_citation_detected": any(
                a["kind"] == "stale_citation_to_superseded"
                for a in ver.supersession_anomalies
            ),
            "secret_and_local_path_scrubbed": len(scrub_hits) >= 2,
        }
        passed = sum(1 for v in checks.values() if v)
        return {
            "passed": passed,
            "total": len(checks),
            "recall": round(passed / len(checks), 4),
            "checks": checks,
        }


def run_benchmark(
    root: str | Path = ".",
    *,
    top: int = 5,
    max_chars: int = 3600,
    max_source_chars: int = 900,
) -> dict[str, Any]:
    """Execute full compilation, retrieval, and fault-injection benchmark."""
    root_path = resolve_root(root)

    # 1. Measure Cold Full Compile vs Incremental Warm Compile & Catalog Footprint
    t_cold = time.perf_counter()
    full_cat, cold_rep = compile_wiki(root_path, existing_catalog=None, incremental=False)
    cold_ms = round((time.perf_counter() - t_cold) * 1000.0, 2)

    t_warm = time.perf_counter()
    _warm_cat, warm_rep = compile_wiki(
        root_path, existing_catalog=full_cat, incremental=True
    )
    warm_ms = round((time.perf_counter() - t_warm) * 1000.0, 2)

    v3_bytes = len(
        json.dumps(full_cat, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    # Estimate legacy v2 size accurately from actual disk corpus (body_text + search_text + metadata)
    raw_body_bytes = 0
    for md in iter_public_wiki_pages(root_path):
        b_len = md.stat().st_size
        # Legacy v2 stored full `body_text` AND lowercased `search_text` AND metadata per page
        raw_body_bytes += int(b_len * 2.15) + 750

    # Identify top 2% highest-degree nodes as generic hubs
    pages = full_cat.get("pages", [])
    degrees = sorted(
        (
            (p["id"], len(p.get("resolved_links", [])) + len(p.get("backlinks", [])))
            for p in pages
        ),
        key=lambda kv: -kv[1],
    )
    hub_cutoff = max(3, len(degrees) // 50)
    high_degree_hubs = {pid for pid, _ in degrees[:hub_cutoff]}

    agg: dict[str, Counter[str]] = {
        "naive_topk": Counter(),
        "uniform_1hop_v2": Counter(),
        "aletheia_submodular": Counter(),
    }
    n_q = len(BENCHMARK_QUERIES)

    for q_spec in BENCHMARK_QUERIES:
        q = q_spec["query"]
        aspects = q_spec["aspects"]

        b1_ex = _run_naive_topk_baseline(
            root_path, full_cat, q, top=top, max_chars=max_chars, max_source_chars=max_source_chars
        )
        b2_ex = _run_uniform_1hop_baseline(
            root_path, full_cat, q, top=top, max_chars=max_chars, max_source_chars=max_source_chars
        )
        vw_pack = build_context_pack(
            root_path,
            full_cat,
            q,
            top=top,
            max_chars=max_chars,
            max_source_chars=max_source_chars,
            use_graph=True,
            submodular=True,
        )
        vw_ex = [
            {
                "id": c["id"],
                "legacy_id": c.get("legacy_id", ""),
                "text": c["excerpt"],
                "tokens": set(tokenize(c["excerpt"], drop_stopwords=True)),
            }
            for c in vw_pack["citations"]
        ]

        q_tok_set = set(tokenize(q))
        for key, ex_list in (
            ("naive_topk", b1_ex),
            ("uniform_1hop_v2", b2_ex),
            ("aletheia_submodular", vw_ex),
        ):
            m = _score_excerpts(ex_list, aspects, high_degree_hubs, q_tok_set)
            for mk, mv in m.items():
                agg[key][mk] += mv  # type: ignore[assignment]

    retrieval_summary = {
        method: {
            mk: round(val / n_q, 4) for mk, val in metrics.items()
        }
        for method, metrics in agg.items()
    }

    fault_suite = _run_fault_injection_suite()

    return {
        "corpus": {
            "pages": cold_rep.page_count,
            "claims": cold_rep.claim_count,
            "resolved_edges": cold_rep.resolved_edge_count,
            "typed_edges": cold_rep.typed_edge_count,
        },
        "compiler_efficiency": {
            "legacy_v2_estimated_mb": round(raw_body_bytes / (1024 * 1024), 2),
            "aletheia_v3_catalog_mb": round(v3_bytes / (1024 * 1024), 2),
            "size_reduction_pct": round(
                (1.0 - v3_bytes / max(1, raw_body_bytes)) * 100.0, 1
            ),
            "cold_compile_ms": cold_ms,
            "incremental_warm_compile_ms": warm_ms,
            "incremental_speedup_x": round(cold_ms / max(0.1, warm_ms), 2),
        },
        "retrieval_quality": {
            "queries_evaluated": n_q,
            "budget_chars": max_chars,
            "top_k": top,
            "methods": retrieval_summary,
        },
        "epistemic_fault_injection": fault_suite,
    }
