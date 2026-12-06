"""Unified CLI for Aletheia (`aletheia` and `python scripts/wiki.py`)."""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from . import __version__
from .benchmark import run_benchmark
from .codegraph import compute_blast_radius, scan_codebase_graph
from .compiler import (
    catalog_freshness,
    compile_wiki,
    load_catalog,
    plan_incremental_rebuild,
    write_catalog,
)
from .config import AletheiaConfig
from .crystallizer import build_health_report, crystallize_page, heal_wiki
from .ir import iter_public_wiki_pages, read_text, resolve_root
from .mcp_server import serve_stdio
from .obsidian import export_obsidian_vault, inspect_obsidian
from .packager import (
    build_l0_pack,
    build_l1_pack,
    build_l2_pack,
    build_l3_page_pack,
    recent_log_headings,
    search_bm25f,
    search_hybrid_graph,
)
from .studio import export_studio_site, serve_studio
from .verifier import (
    belief_retention_audit,
    graph_neighbors,
    graph_shortest_path,
    graph_stats,
    scrub_text,
    verify_wiki,
)

_JSON_ERROR_MODE = False


def _emit_json_error(code: str, message: str) -> None:
    print(
        json.dumps(
            {"ok": False, "error": {"code": code, "message": str(message)}},
            ensure_ascii=False,
        ),
        file=sys.stderr,
    )


class _AletheiaArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        if _JSON_ERROR_MODE:
            _emit_json_error("usage_error", message)
            raise SystemExit(2)
        super().error(message)


def _normalize_root_option(argv: list[str]) -> list[str]:
    roots: list[str] = []
    remaining: list[str] = []
    idx = 0
    while idx < len(argv):
        tok = argv[idx]
        if tok == "--root" and idx + 1 < len(argv):
            roots.extend([tok, argv[idx + 1]])
            idx += 2
            continue
        if tok.startswith("--root="):
            roots.append(tok)
            idx += 1
            continue
        remaining.append(tok)
        idx += 1
    return roots + remaining


def build_status_dict(root: str | Path = ".") -> dict[str, Any]:
    root_path = resolve_root(root)
    cat_status, _ = catalog_freshness(root_path)
    catalog, _ = load_catalog(root_path)
    sec = catalog.get("section_counts", {})
    priv_dir = root_path / "wiki-private"
    priv_md = (
        len(list(priv_dir.rglob("*.md"))) if priv_dir.is_dir() else 0
    )
    return {
        "engine": "Aletheia",
        "version": __version__,
        "root": str(root_path),
        "public_markdown": catalog.get("page_count", 0),
        "private_markdown": priv_md,
        "claim_count": catalog.get("claim_count", 0),
        "typed_edge_count": catalog.get("typed_edge_count", 0),
        "resolved_edge_count": catalog.get("resolved_edge_count", 0),
        "section_counts": sec,
        "reader_context": (root_path / "reader-context.md").is_file(),
        "contributions": (root_path / "CONTRIBUTIONS.md").is_file(),
        "catalog_status": cat_status,
        "recent_public_log": recent_log_headings(root_path / "wiki" / "log.md", limit=5),
    }


def _cmd_status(args: argparse.Namespace) -> None:
    st = build_status_dict(args.root)
    if args.json:
        print(json.dumps(st, ensure_ascii=False, indent=2))
        return
    sec = st["section_counts"]
    print(f"# Aletheia Status (v{st['version']})\n")
    print(f"- Root: {st['root']}")
    print(f"- Public markdown pages: {st['public_markdown']}")
    print(f"- Extracted claims: {st['claim_count']}")
    print(f"- Resolved wikilink edges: {st['resolved_edge_count']} (typed: {st['typed_edge_count']})")
    for k in ("source", "concept", "entity", "analysis", "topic", "comparison", "query", "synthesis"):
        print(f"- Public {k} pages: {sec.get(k, 0)}")
    print(f"- Catalog status: {st['catalog_status']}")
    if st["recent_public_log"]:
        print("\n## Recent Public Log Entries")
        for line in st["recent_public_log"]:
            print(f"- {line}")


def _cmd_compile(args: argparse.Namespace) -> None:
    root_path = resolve_root(args.root)
    if getattr(args, "plan", False):
        plan = plan_incremental_rebuild(root_path, drift_lag_days=args.drift_lag_days)
        if getattr(args, "json", False):
            print(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2))
        else:
            d = plan.to_dict()
            print(f"# Incremental Rebuild Plan ({d['status']})\n")
            print(f"- Added pages: {len(d['added_pages'])}")
            print(f"- Modified pages: {len(d['modified_pages'])}")
            print(f"- Removed pages: {len(d['removed_pages'])}")
            print(f"- Transitively dirty pages: {len(d['transitively_dirty_pages'])}")
            print(f"- Temporal drift warnings: {len(d['temporal_drift_pages'])}")
            for i, wave in enumerate(d["wavefronts"], 1):
                print(f"  - Wave {i}: {', '.join(wave[:10])}")
        return

    if getattr(args, "stdout", False):
        cat, _ = compile_wiki(root_path, incremental=not getattr(args, "full", False))
        print(json.dumps(cat, ensure_ascii=False, indent=2))
        return

    rep = write_catalog(root_path, incremental=not getattr(args, "full", False))
    if getattr(args, "json", False):
        print(json.dumps(rep.__dict__, ensure_ascii=False, indent=2))
    else:
        mb = rep.catalog_bytes / (1024 * 1024)
        print(
            f"Compiled {rep.page_count} pages ({rep.claim_count} claims, "
            f"{rep.resolved_edge_count} edges; reused={rep.reused_cached_pages}, "
            f"reparsed={rep.reparsed_pages}) in {rep.elapsed_ms:.1f} ms -> "
            f"wiki/catalog.json ({mb:.2f} MB)"
        )


def _cmd_verify(args: argparse.Namespace) -> None:
    strict_cat = getattr(args, "strict_catalog", False)
    rep = verify_wiki(args.root, require_fresh_catalog=strict_cat)
    if args.json:
        print(json.dumps(rep.to_dict(), ensure_ascii=False, indent=2))
        if not rep.ok:
            raise SystemExit(1)
        return

    d = rep.to_dict()
    categories = [
        ("broken_links", rep.broken_links),
        ("ambiguous_links", rep.ambiguous_links),
        ("missing_from_index", rep.missing_from_index),
        ("private_leaks", rep.private_leaks),
        ("orphan_pages", rep.orphan_pages),
        ("missing_counterpoints", rep.missing_counterpoints),
        ("missing_attribution", rep.missing_attribution),
    ]
    total_list_issues = sum(len(items) for _, items in categories)
    has_epistemic = len(rep.epistemic_tensions) + len(rep.supersession_anomalies)
    cat_stale = strict_cat and rep.catalog_status != "fresh"

    if total_list_issues == 0 and has_epistemic == 0 and not cat_stale:
        if rep.catalog_status != "fresh":
            print(f"No structural/epistemic issues found (note: catalog is {rep.catalog_status}; run `aletheia compile`).")
        else:
            print("No issues found.")
        return

    if cat_stale:
        print(f"\n## catalog_status (1)\n  - catalog is {rep.catalog_status} (run `aletheia compile`)")
    for name, items in categories:
        if items:
            print(f"\n## {name} ({len(items)})")
            for item in items[:20]:
                print(f"  - {item}")
            if len(items) > 20:
                print(f"  ... and {len(items) - 20} more")
    if rep.epistemic_tensions:
        print(f"\n## epistemic_tensions ({len(rep.epistemic_tensions)})")
        for t in rep.epistemic_tensions[:15]:
            print(f"  - {t}")
    if rep.supersession_anomalies:
        print(f"\n## supersession_anomalies ({len(rep.supersession_anomalies)})")
        for a in rep.supersession_anomalies[:15]:
            print(f"  - {a}")
    print(f"\nFatal issues: {d['fatal_count']}, Advisory issues: {d['advisory_count']}")
    if not rep.ok:
        raise SystemExit(1)


def _semantic_probe(cfg: AletheiaConfig, query: str, top: int) -> dict[str, Any]:
    url = cfg.semantic_endpoint
    if not url:
        return {"available": False, "reason": "ALETHEIA_SEMANTIC_URL not configured"}
    try:
        req = urllib.request.Request(
            f"{url.rstrip('/')}/search?q={urllib.parse.quote(query)}&limit={top}",
            headers={"Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {"available": True, "endpoint": url, "results": data}
    except Exception as exc:
        return {"available": False, "reason": str(exc)}


def _cmd_search(args: argparse.Namespace) -> None:
    cfg = AletheiaConfig.load(args.root)
    catalog, _ = load_catalog(cfg.root)
    if args.graph:
        results = search_hybrid_graph(catalog, args.query, top=args.top, ppr_alpha=cfg.ppr_alpha)
    else:
        results = search_bm25f(catalog, args.query, top=args.top)

    if args.json:
        print(json.dumps({"query": args.query, "results": results}, ensure_ascii=False, indent=2))
        return

    for idx, r in enumerate(results, 1):
        via = f" ({r['via']})" if args.graph else ""
        print(f"{idx}. [{r['score']:.4f}]{via} {r['title']}")
        if r.get("path"):
            print(f"   {r['path']}")

    if args.semantic:
        sem = _semantic_probe(cfg, args.query, args.top)
        print("\n## Semantic Adapter")
        if not sem.get("available"):
            print(f"  unavailable ({sem.get('reason')}) — using BM25F/Typed-PPR results above.")
        else:
            print(json.dumps(sem.get("results"), ensure_ascii=False, indent=2)[:1500])


def _cmd_context(args: argparse.Namespace) -> None:
    root_path = resolve_root(args.root)
    level = args.level.lower()
    if args.json and level not in {"l2", "query"}:
        raise SystemExit("context --json is supported only for L2/query")
    if level in {"l2", "query"} or (level == "l1" and args.query):
        if args.top < 1:
            raise SystemExit("context --top must be at least 1")
        if args.max_chars < 200:
            raise SystemExit("context --max-chars must be at least 200")
        if args.max_source_chars < 80:
            raise SystemExit("context --max-source-chars must be at least 80")

    if level == "l0":
        out = build_l0_pack(root_path)
    elif level == "l1":
        out = build_l1_pack(root_path)
        if args.query:
            out = (
                out.rstrip()
                + "\n\n---\n\n"
                + build_l2_pack(
                    root_path,
                    args.query,
                    top=args.top,
                    graph=args.graph,
                    max_chars=args.max_chars,
                    max_source_chars=args.max_source_chars,
                    as_json=False,
                    submodular=not args.no_submodular,
                )
            )
    elif level in {"l2", "query"}:
        if not args.query:
            raise SystemExit("context L2/query requires --query")
        out = build_l2_pack(
            root_path,
            args.query,
            top=args.top,
            graph=args.graph,
            max_chars=args.max_chars,
            max_source_chars=args.max_source_chars,
            as_json=args.json,
            submodular=not args.no_submodular,
        )
    elif level in {"l3", "page"}:
        pid = args.page or args.query
        if not pid:
            raise SystemExit("context L3/page requires --page or --query <page-id>")
        out = build_l3_page_pack(root_path, pid)
    else:
        raise SystemExit("level must be one of L0, L1, L2, L3, query, page")
    print(out, end="")


def _cmd_health(args: argparse.Namespace) -> None:
    if args.fix or args.dry_run:
        fix_res = heal_wiki(args.root, dry_run=args.dry_run)
        if args.json:
            rep = build_health_report(args.root)
            rep["self_heal"] = fix_res
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return
        print(json.dumps(fix_res, ensure_ascii=False, indent=2))
        return

    rep = build_health_report(args.root)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(f"# Aletheia Health Report\n")
        print(f"- Pages: {rep['total_pages']} (catalog: {rep['catalog_status']}, v{rep['schema_version']})")
        print(f"- Mean quality score: {rep['mean_quality_score']}")
        print(f"- Claims: {rep['claim_count']}, Typed edges: {rep['typed_edge_count']}")
        print(f"- Lint summary: {rep['lint_issues']}")


def _cmd_lifecycle(args: argparse.Namespace) -> None:
    root_path = resolve_root(args.root)
    if args.apply:
        heal_wiki(root_path, dry_run=False)
    rep = belief_retention_audit(root_path, stale_threshold=args.stale_threshold)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(f"# Belief Lifecycle Audit ({rep['generated_for']})\n")
        print(f"- Total pages: {rep['total_pages']}")
        print(f"- Counts: {rep['counts']}")
        for item in rep["stale_candidates"][:10]:
            print(
                f"  - {item['path']}: retention={item['retention']} "
                f"(tau_eff={item['effective_halflife_days']}d, conf={item['confidence_label']})"
            )


def _cmd_graph(args: argparse.Namespace) -> None:
    catalog, _ = load_catalog(args.root)
    act = args.graph_action
    if act == "stats":
        out: Any = graph_stats(catalog)
    elif act == "neighbors":
        if not args.source:
            raise SystemExit("graph neighbors requires <page>")
        out = graph_neighbors(catalog, args.source, depth=args.depth)
    elif act == "path":
        if not args.source or not args.target:
            raise SystemExit("graph path requires <source> <target>")
        out = {"path": graph_shortest_path(catalog, args.source, args.target)}
    elif act == "export":
        out = {
            "nodes": [
                {"id": p["id"], "title": p["title"], "type": p["type"]}
                for p in catalog.get("pages", [])
            ],
            "edges": [
                {"source": p["id"], "target": tgt}
                for p in catalog.get("pages", [])
                for tgt in p.get("resolved_links", [])
            ],
            "typed_edges": [
                {
                    "source": p["id"],
                    "relation": tl["relation"],
                    "target": tl.get("resolved_target") or tl["target"],
                }
                for p in catalog.get("pages", [])
                for tl in p.get("typed_links", [])
            ],
        }
    else:
        raise SystemExit(f"Unknown graph action: {act}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def _cmd_crystallize(args: argparse.Namespace) -> None:
    body = args.body or ""
    if args.from_file:
        body = Path(args.from_file).read_text(encoding="utf-8")
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]
    sources = [s.strip() for s in (args.source or []) if s.strip()]
    res = crystallize_page(
        args.root,
        title=args.title,
        body=body,
        page_type=args.type,
        tags=tags or None,
        sources=sources or None,
        confidence=args.confidence,
        dry_run=args.dry_run,
        force=args.force,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


def _cmd_scrub(args: argparse.Namespace) -> None:
    src_path = Path(args.file)
    if not src_path.is_file():
        raise SystemExit(f"File not found: {src_path}")
    raw = src_path.read_text(encoding="utf-8", errors="ignore")
    redacted, findings = scrub_text(raw)
    result: dict[str, Any] = {
        "file": str(src_path),
        "clean": len(findings) == 0,
        "finding_count": len(findings),
        "findings": findings,
    }
    if args.apply:
        out_path = Path(args.out) if args.out else src_path.with_suffix(src_path.suffix + ".redacted")
        if out_path.resolve() == src_path.resolve():
            raise SystemExit("scrub --apply refuses to overwrite original file in place")
        out_path.write_text(redacted, encoding="utf-8")
        result["redacted_output"] = str(out_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def _cmd_obsidian(args: argparse.Namespace) -> None:
    if args.obs_action == "export":
        res = export_obsidian_vault(args.root)
    else:
        res = inspect_obsidian(args.root, args.obs_action, args.target)
    if args.json or isinstance(res, dict):
        print(json.dumps(res, ensure_ascii=False, indent=2))


def _cmd_codegraph(args: argparse.Namespace) -> None:
    cg = scan_codebase_graph(args.root)
    if args.cg_action == "blast-radius":
        if not args.module:
            raise SystemExit("codegraph blast-radius requires <module>")
        out = compute_blast_radius(cg, args.module)
    else:
        out = cg
    print(json.dumps(out, ensure_ascii=False, indent=2))


def _cmd_benchmark(args: argparse.Namespace) -> None:
    res = run_benchmark(
        args.root,
        top=args.top,
        max_chars=args.max_chars,
        max_source_chars=args.max_source_chars,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    ce = res["compiler_efficiency"]
    rq = res["retrieval_quality"]["methods"]
    fi = res["epistemic_fault_injection"]
    print("# Aletheia Empirical Benchmark\n")
    print(
        f"- Corpus: {res['corpus']['pages']} pages, {res['corpus']['claims']} claims, "
        f"{res['corpus']['resolved_edges']} edges ({res['corpus']['typed_edges']} typed)"
    )
    print(
        f"- Catalog footprint: {ce['aletheia_v3_catalog_mb']} MB "
        f"(vs. {ce['legacy_v2_estimated_mb']} MB v2 full-body, -{ce['size_reduction_pct']}%)"
    )
    print(
        f"- Compile latency: cold={ce['cold_compile_ms']} ms, "
        f"incremental={ce['incremental_warm_compile_ms']} ms ({ce['incremental_speedup_x']}x speedup)"
    )
    print("\n## Retrieval & Packaging Comparison")
    for m_name, metrics in rq.items():
        print(
            f"- {m_name}: aspect_coverage={metrics['aspect_coverage']:.1%}, "
            f"redundancy={metrics['redundancy']:.3f}, "
            f"hub_pollution={metrics['hub_pollution']:.1%}, "
            f"unique_terms/1k={metrics['unique_terms_per_1k_chars']:.1f}"
        )
    print(
        f"\n## Epistemic & Security Fault-Injection Recall: "
        f"{fi['passed']}/{fi['total']} ({fi['recall']:.0%})"
    )


def _cmd_maintain(args: argparse.Namespace) -> None:
    plan = plan_incremental_rebuild(args.root)
    health = build_health_report(args.root)
    payload = {"rebuild_plan": plan.to_dict(), "health": health}
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _cmd_studio(args: argparse.Namespace) -> None:
    if args.export:
        dest = export_studio_site(args.root, out_dir=args.export)
        bundle_bytes = (dest / "studio-bundle.js").stat().st_size
        info = {
            "ok": True,
            "export_dir": str(dest),
            "bundle_bytes": bundle_bytes,
            "files": sorted(p.name for p in dest.iterdir() if p.is_file()),
        }
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(
                f"Exported Aletheia Compiler Studio -> {dest} "
                f"(studio-bundle.js: {bundle_bytes / 1024:.1f} KB)"
            )
        return
    serve_studio(args.root, host=args.host, port=args.port)


def build_parser() -> argparse.ArgumentParser:
    parser = _AletheiaArgumentParser(
        prog="aletheia",
        description="Aletheia: Provenance-Bound Incremental Epistemic Knowledge Compiler & Submodular Context Engine",
    )
    parser.add_argument("--root", default=".", help="Repository root path")
    parser.add_argument("--version", action="version", version=f"aletheia {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Show corpus scale and catalog freshness")
    p_status.add_argument("--json", action="store_true")
    p_status.set_defaults(func=_cmd_status)

    for alias in ("compile", "catalog"):
        p_comp = sub.add_parser(alias, help="Compile wiki into Compact Catalog v3 or plan incremental rebuild")
        p_comp.add_argument("--full", action="store_true", help="Force full re-parse instead of incremental")
        p_comp.add_argument("--plan", action="store_true", help="Compute dirty-propagation wavefront without writing")
        p_comp.add_argument("--drift-lag-days", type=int, default=30)
        p_comp.add_argument("--stdout", action="store_true")
        p_comp.add_argument("--json", action="store_true")
        p_comp.set_defaults(func=_cmd_compile)

    for alias in ("verify", "lint"):
        p_ver = sub.add_parser(alias, help="Run structural, privacy, contradiction, and supersession verification")
        p_ver.add_argument("--strict-catalog", action="store_true", help="Fail if on-disk catalog.json is stale")
        p_ver.add_argument("--json", action="store_true")
        p_ver.set_defaults(func=_cmd_verify)

    p_search = sub.add_parser("search", help="Search wiki via BM25F + Hub-Penalized Typed-PPR")
    p_search.add_argument("query")
    p_search.add_argument("--top", type=int, default=8)
    p_search.add_argument("--graph", action="store_true")
    p_search.add_argument("--semantic", action="store_true")
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(func=_cmd_search)

    for alias in ("context", "pack"):
        p_ctx = sub.add_parser(alias, help="Compile L0/L1/L2/L3 budgeted context packs")
        p_ctx.add_argument("level", nargs="?", default="L2")
        p_ctx.add_argument("--query", "-q", default="")
        p_ctx.add_argument("--page", default="")
        p_ctx.add_argument("--top", type=int, default=6)
        p_ctx.add_argument("--graph", action="store_true")
        p_ctx.add_argument("--no-submodular", action="store_true")
        p_ctx.add_argument("--max-chars", type=int, default=12000)
        p_ctx.add_argument("--max-source-chars", type=int, default=2400)
        p_ctx.add_argument("--json", action="store_true")
        p_ctx.set_defaults(func=_cmd_context)

    p_health = sub.add_parser("health", help="Inspect quality telemetry or run non-destructive self-healing")
    p_health.add_argument("--fix", action="store_true")
    p_health.add_argument("--dry-run", action="store_true")
    p_health.add_argument("--json", action="store_true")
    p_health.set_defaults(func=_cmd_health)

    p_life = sub.add_parser("lifecycle", help="Run corroboration-weighted belief retention audit")
    p_life.add_argument("--stale-threshold", type=float, default=None)
    p_life.add_argument("--apply", action="store_true")
    p_life.add_argument("--json", action="store_true")
    p_life.set_defaults(func=_cmd_lifecycle)

    p_graph = sub.add_parser("graph", help="Inspect typed knowledge graph")
    p_graph.add_argument("graph_action", choices=["stats", "neighbors", "path", "export"])
    p_graph.add_argument("source", nargs="?")
    p_graph.add_argument("target", nargs="?")
    p_graph.add_argument("--depth", type=int, default=1)
    p_graph.set_defaults(func=_cmd_graph)

    p_crys = sub.add_parser("crystallize", help="Promote verified output into a durable wiki page")
    p_crys.add_argument("--title", required=True)
    p_crys.add_argument("--type", default="query")
    p_crys.add_argument("--body", default="")
    p_crys.add_argument("--from-file", default="")
    p_crys.add_argument("--tags", default="")
    p_crys.add_argument("--source", action="append", default=[])
    p_crys.add_argument("--confidence", default="INFERRED")
    p_crys.add_argument("--dry-run", action="store_true")
    p_crys.add_argument("--force", action="store_true")
    p_crys.set_defaults(func=_cmd_crystallize)

    p_scrub = sub.add_parser("scrub", help="Scan text/file for secrets and workstation/private paths")
    p_scrub.add_argument("file")
    p_scrub.add_argument("--apply", action="store_true")
    p_scrub.add_argument("--out", default="")
    p_scrub.set_defaults(func=_cmd_scrub)

    p_obs = sub.add_parser("obsidian", help="Export or inspect Obsidian vault configuration")
    p_obs.add_argument("obs_action", default="report", nargs="?")
    p_obs.add_argument("target", nargs="?")
    p_obs.add_argument("--json", action="store_true")
    p_obs.set_defaults(func=_cmd_obsidian)

    p_cg = sub.add_parser("codegraph", help="Static AST codebase causal graph and blast-radius analyzer")
    p_cg.add_argument("cg_action", choices=["scan", "blast-radius"], default="scan", nargs="?")
    p_cg.add_argument("module", nargs="?")
    p_cg.set_defaults(func=_cmd_codegraph)

    p_bench = sub.add_parser("benchmark", help="Run reproducible retrieval, compiler, and fault-injection benchmark")
    p_bench.add_argument("--top", type=int, default=5)
    p_bench.add_argument("--max-chars", type=int, default=3600)
    p_bench.add_argument("--max-source-chars", type=int, default=900)
    p_bench.add_argument("--json", action="store_true")
    p_bench.set_defaults(func=_cmd_benchmark)

    p_maint = sub.add_parser("maintain", help="Report incremental rebuild wavefront and health diagnostics")
    p_maint.add_argument("--scope", default="repo")
    p_maint.add_argument("--json", action="store_true")
    p_maint.set_defaults(func=_cmd_maintain)

    for alias in ("studio", "demo"):
        p_stu = sub.add_parser(alias, help="Export or serve the interactive Aletheia Compiler Studio workbench")
        p_stu.add_argument("--export", default="", help="Directory path to export static studio bundle")
        p_stu.add_argument("--host", default="127.0.0.1", help="Bind host for local HTTP server")
        p_stu.add_argument("--port", type=int, default=8765, help="Bind port for local HTTP server")
        p_stu.add_argument("--json", action="store_true")
        p_stu.set_defaults(func=_cmd_studio)

    p_mcp = sub.add_parser("mcp", help="Start zero-dependency JSON-RPC 2.0 Stdio MCP Server")
    p_mcp.set_defaults(func=lambda a: serve_stdio(a.root))

    return parser


def main(argv: list[str] | None = None) -> None:
    global _JSON_ERROR_MODE
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    raw_args = _normalize_root_option(list(sys.argv[1:] if argv is None else argv))
    _JSON_ERROR_MODE = "--json" in raw_args
    parser = build_parser()
    args = parser.parse_args(raw_args)

    try:
        args.func(args)
    except SystemExit as exc:
        if _JSON_ERROR_MODE and isinstance(exc.code, str):
            _emit_json_error("invalid_request", exc.code)
            raise SystemExit(2) from None
        raise
    except Exception as exc:
        if _JSON_ERROR_MODE:
            _emit_json_error("runtime_error", str(exc))
            raise SystemExit(1) from None
        raise


if __name__ == "__main__":
    main()
