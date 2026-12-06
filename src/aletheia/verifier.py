"""Stage 2: Epistemic Verifier — Contradiction, Drift, Centrality & Belief Lifecycle.

Provides deterministic static + epistemic verification passes over the compiled IR:
  1. Symbol-table & boundary lint (broken/ambiguous links, index coverage, orphans,
     counterpoint enforcement, private-layer & workstation-path leak checks, and
     explicit catalog freshness gating — fixing the legacy silent-stale bug).
  2. Epistemic tension & contradiction audit:
       - Explicit `contradicts` edges & signed triangle inconsistencies
       - Cross-page claim polarity / numeric divergence on shared entities
       - Supersession cycle, multi-hop chain, and stale-citation-to-superseded checks
  3. Hub-Penalized Typed Personalized PageRank (`typed_personalized_pagerank`) and
     knowledge-graph topology queries (`graph_stats`, `graph_neighbors`, `graph_path`).
  4. Multi-source corroboration-weighted belief retention (`belief_retention_audit`).
  5. Privacy & secret preflight scrubber (`scrub_text`, `scrub_file`).
"""
from __future__ import annotations

import datetime as dt
import math
import re
from collections import Counter, deque, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .compiler import (
    build_symbol_table,
    catalog_freshness,
    load_catalog,
    resolve_symbol,
)
from .config import (
    CONFIDENCE_TAXONOMY_SCORES,
    DEFAULT_TYPE_HALFLIFE_DAYS,
    RELATION_WEIGHTS,
    STRUCTURAL_HUB_STEMS,
    AletheiaConfig,
    parse_confidence_value,
)
from .ir import (
    LINK_RE,
    iter_public_wiki_pages,
    parse_frontmatter,
    parse_iso_date,
    read_text,
    resolve_root,
    tokenize,
)

DEBATABLE_TYPES: frozenset[str] = frozenset(
    {"concept", "topic", "comparison", "analysis", "synthesis"}
)

PRIVATE_LEAK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_wiki_ref", re.compile(r"(?i)\bwiki-private[\\/]")),
    ("private_raw_ref", re.compile(r"(?i)\braw[\\/]private-[A-Za-z0-9_\-]*")),
    (
        "secret_api_key",
        re.compile(
            r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{24,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z\-_]{32,}|xox[baprs]-[A-Za-z0-9\-]{16,})\b"
        ),
    ),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
)

SCRUB_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "api_secret",
        re.compile(
            r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_\-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z\-_]{30,}|xox[baprs]-[A-Za-z0-9\-]{14,})\b"
        ),
        "[REDACTED_SECRET]",
    ),
    (
        "bearer_token",
        re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._\-]{16,}"),
        r"\1[REDACTED_TOKEN]",
    ),
    (
        "private_key",
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
            re.DOTALL,
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        "windows_user_path",
        re.compile(r"(?i)\b[CDG]:\\(?:Users|Research|devtools|agent-resources|AGENT_RESOURCE)\\[^\s\"'`<>)\]]+"),
        "[REDACTED_LOCAL_PATH]",
    ),
    (
        "unix_home_path",
        re.compile(r"(?<![A-Za-z0-9_])/(?:Users|home)/[A-Za-z0-9._\-]+/[^\s\"'`<>)\]]+"),
        "[REDACTED_LOCAL_PATH]",
    ),
    (
        "private_layer_path",
        re.compile(r"(?i)\b(?:wiki-private|raw[\\/]private-[A-Za-z0-9_\-]*)(?:[\\/][^\s\"'`<>)\]]*)?"),
        "[REDACTED_PRIVATE_LAYER]",
    ),
)


@dataclass
class VerificationReport:
    ok: bool
    catalog_status: str
    broken_links: list[str] = field(default_factory=list)
    ambiguous_links: list[str] = field(default_factory=list)
    orphan_pages: list[str] = field(default_factory=list)
    missing_from_index: list[str] = field(default_factory=list)
    missing_counterpoints: list[str] = field(default_factory=list)
    missing_attribution: list[str] = field(default_factory=list)
    private_leaks: list[str] = field(default_factory=list)
    epistemic_tensions: list[dict[str, Any]] = field(default_factory=list)
    supersession_anomalies: list[dict[str, Any]] = field(default_factory=list)

    def to_legacy_lint_dict(self, *, strict_catalog: bool = False) -> dict[str, Any]:
        out: dict[str, Any] = {
            "broken_links": self.broken_links,
            "ambiguous_links": self.ambiguous_links,
            "orphan_pages": self.orphan_pages,
            "missing_from_index": self.missing_from_index,
            "missing_counterpoints": self.missing_counterpoints,
            "missing_attribution": self.missing_attribution,
            "private_leaks": self.private_leaks,
            "catalog_status": self.catalog_status,
            "catalog_issues": (
                [f"catalog is {self.catalog_status} (run `aletheia compile`)"]
                if strict_catalog and self.catalog_status != "fresh"
                else []
            ),
        }
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "catalog_status": self.catalog_status,
            "fatal_count": (
                len(self.broken_links)
                + len(self.ambiguous_links)
                + len(self.missing_from_index)
                + len(self.private_leaks)
                + (0 if self.catalog_status == "fresh" else 1)
            ),
            "advisory_count": (
                len(self.orphan_pages)
                + len(self.missing_counterpoints)
                + len(self.missing_attribution)
                + len(self.epistemic_tensions)
                + len(self.supersession_anomalies)
            ),
            "broken_links": self.broken_links,
            "ambiguous_links": self.ambiguous_links,
            "orphan_pages": self.orphan_pages,
            "missing_from_index": self.missing_from_index,
            "missing_counterpoints": self.missing_counterpoints,
            "missing_attribution": self.missing_attribution,
            "private_leaks": self.private_leaks,
            "epistemic_tensions": self.epistemic_tensions,
            "supersession_anomalies": self.supersession_anomalies,
        }


def _detect_epistemic_tensions(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect explicit contradiction edges, signed triangle conflicts, and claim polarity tensions."""
    by_id = {p["id"]: p for p in pages}
    tensions: list[dict[str, Any]] = []

    supports_adj: dict[str, set[str]] = defaultdict(set)
    contradicts_adj: dict[str, set[str]] = defaultdict(set)

    for p in pages:
        pid = p["id"]
        for tl in p.get("typed_links", []):
            rel = tl.get("relation")
            tgt = tl.get("resolved_target")
            if not isinstance(tgt, str) or tgt not in by_id or tgt == pid:
                continue
            if rel == "supports":
                supports_adj[pid].add(tgt)
            elif rel == "contradicts":
                contradicts_adj[pid].add(tgt)
                tgt_page = by_id[tgt]
                acknowledged = bool(
                    p.get("has_counterpoints") or tgt_page.get("has_counterpoints")
                )
                tensions.append(
                    {
                        "kind": "explicit_contradiction",
                        "source": pid,
                        "target": tgt,
                        "acknowledged_counterpoints": acknowledged,
                        "severity": "advisory" if acknowledged else "warning",
                    }
                )

    # Direct dual-sign & signed triangle inconsistencies:
    # u supports w, v supports w, and u contradicts v (or u supports v & u contradicts v)
    for u, c_targets in sorted(contradicts_adj.items()):
        for v in sorted(c_targets):
            if v in supports_adj.get(u, set()):
                tensions.append(
                    {
                        "kind": "dual_relation_conflict",
                        "source": u,
                        "target": v,
                        "detail": f"{u} both supports and contradicts {v}",
                        "severity": "warning",
                    }
                )
            shared_supported = supports_adj.get(u, set()) & supports_adj.get(v, set())
            for w in sorted(shared_supported):
                tensions.append(
                    {
                        "kind": "signed_triangle_conflict",
                        "nodes": [u, v, w],
                        "detail": f"{u} and {v} contradict each other while both supporting {w}",
                        "severity": "warning",
                    }
                )

    # Claim-level polarity & numeric divergence on shared subject entities
    symbol_table = build_symbol_table(pages)
    claims_by_subject: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for p in pages:
        if p.get("superseded_by"):
            continue
        pid = p["id"]
        for cl in p.get("claims", []):
            if cl.get("epistemic_status") not in {"EXTRACTED", "INFERRED"}:
                continue
            for raw_subj in cl.get("subjects", []):
                subj_id, _ = resolve_symbol(symbol_table, str(raw_subj))
                key = subj_id or str(raw_subj).casefold()
                if key:
                    claims_by_subject[key].append((pid, cl))

    seen_claim_pairs: set[tuple[str, str]] = set()
    for subj, items in sorted(claims_by_subject.items()):
        if len(items) < 2 or len(items) > 40:
            continue
        for i in range(len(items)):
            pid_a, cl_a = items[i]
            toks_a = set(tokenize(cl_a.get("statement", ""), drop_stopwords=True))
            for j in range(i + 1, len(items)):
                pid_b, cl_b = items[j]
                if pid_a == pid_b:
                    continue
                pair_key = tuple(sorted((cl_a["claim_id"], cl_b["claim_id"])))  # type: ignore[assignment]
                if pair_key in seen_claim_pairs:
                    continue
                # Skip if already explicitly linked via contradicts/supersedes
                if (
                    pid_b in contradicts_adj.get(pid_a, set())
                    or pid_a in contradicts_adj.get(pid_b, set())
                ):
                    continue
                toks_b = set(tokenize(cl_b.get("statement", ""), drop_stopwords=True))
                overlap = toks_a & toks_b - set(tokenize(subj))
                if len(overlap) < 3:
                    continue
                if cl_a.get("polarity", 1) * cl_b.get("polarity", 1) < 0:
                    seen_claim_pairs.add(pair_key)
                    tensions.append(
                        {
                            "kind": "claim_polarity_divergence",
                            "subject": subj,
                            "claim_a": cl_a["claim_id"],
                            "claim_b": cl_b["claim_id"],
                            "shared_terms": sorted(overlap)[:6],
                            "severity": "warning",
                        }
                    )
    return tensions


def _detect_supersession_anomalies(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Audit `superseded_by` / `supersedes` pointers for cycles, uncollapsed chains, and stale refs."""
    by_id = {p["id"]: p for p in pages}
    symbol_table = build_symbol_table(pages)
    superseded_by_map: dict[str, str] = {}
    anomalies: list[dict[str, Any]] = []

    for p in pages:
        pid = p["id"]
        raw_sup = p.get("superseded_by")
        if raw_sup:
            target_id, _ = resolve_symbol(symbol_table, str(raw_sup))
            if not target_id:
                anomalies.append(
                    {
                        "kind": "unresolved_superseded_by",
                        "page": pid,
                        "target": str(raw_sup),
                    }
                )
            elif target_id == pid:
                anomalies.append({"kind": "self_supersession", "page": pid})
            else:
                superseded_by_map[pid] = target_id
        for tl in p.get("typed_links", []):
            if tl.get("relation") == "supersedes" and tl.get("resolved_target"):
                old_id = tl["resolved_target"]
                if old_id != pid and old_id not in superseded_by_map:
                    superseded_by_map[old_id] = pid

    # Detect cycles and chains >= 2 hops
    for start_id, next_id in sorted(superseded_by_map.items()):
        chain = [start_id, next_id]
        cur = next_id
        while cur in superseded_by_map:
            nxt = superseded_by_map[cur]
            if nxt in chain:
                anomalies.append(
                    {
                        "kind": "supersession_cycle",
                        "chain": chain + [nxt],
                    }
                )
                break
            chain.append(nxt)
            cur = nxt
        else:
            if len(chain) >= 3:
                anomalies.append(
                    {
                        "kind": "uncollapsed_supersession_chain",
                        "page": start_id,
                        "chain": chain,
                        "recommended_target": chain[-1],
                    }
                )

    # Active pages citing a superseded page without citing its replacement
    for p in pages:
        pid = p["id"]
        if pid in superseded_by_map or p.get("legacy_id") in STRUCTURAL_HUB_STEMS:
            continue
        linked_set = set(p.get("resolved_links", []))
        for target in sorted(linked_set):
            if target in superseded_by_map:
                replacement = superseded_by_map[target]
                if replacement != pid and replacement not in linked_set:
                    anomalies.append(
                        {
                            "kind": "stale_citation_to_superseded",
                            "citing_page": pid,
                            "superseded_page": target,
                            "replacement_page": replacement,
                        }
                    )
    return anomalies


def verify_wiki(
    root: str | Path = ".",
    *,
    require_fresh_catalog: bool = False,
) -> VerificationReport:
    """Run full static + epistemic verification over the public `wiki/`."""
    root_path = resolve_root(root)
    cat_state, _existing = catalog_freshness(root_path)
    catalog, _load_state = load_catalog(root_path)
    pages = catalog.get("pages", [])
    symbol_table = build_symbol_table(pages)

    index_path = root_path / "wiki" / "index.md"
    index_text = read_text(index_path)
    indexed_ids: set[str] = set()
    for raw_link in LINK_RE.findall(index_text):
        resolved_id, _ = resolve_symbol(symbol_table, raw_link)
        if resolved_id:
            indexed_ids.add(resolved_id)

    broken_links: list[str] = []
    ambiguous_links: list[str] = []
    orphan_pages: list[str] = []
    missing_from_index: list[str] = []
    missing_counterpoints: list[str] = []
    missing_attribution: list[str] = []
    private_leaks: list[str] = []

    for p in pages:
        pid = p["id"]
        stem = p.get("legacy_id", "")
        rel_path = p["path"]
        is_structural = stem in STRUCTURAL_HUB_STEMS or p.get("type") in {
            "overview",
            "index",
            "log",
        }

        # Check raw links on page
        for raw_link in p.get("links", []):
            resolved_id, cands = resolve_symbol(symbol_table, raw_link)
            if resolved_id is None:
                if len(cands) > 1:
                    ambiguous_links.append(
                        f"{rel_path}: [[{raw_link}]] -> {', '.join(cands)}"
                    )
                else:
                    broken_links.append(f"{rel_path}: [[{raw_link}]]")

        if not is_structural:
            if pid not in indexed_ids:
                missing_from_index.append(rel_path)
            if not p.get("backlinks"):
                orphan_pages.append(rel_path)
            if p.get("type") in DEBATABLE_TYPES and not p.get("has_counterpoints"):
                missing_counterpoints.append(rel_path)
            if p.get("type") in {"analysis", "comparison", "synthesis"} and not (
                p.get("source_pages") or p.get("source_files") or p.get("resolved_links")
            ):
                missing_attribution.append(rel_path)

    # Scan live public Markdown files for secret / private-layer leaks
    for md_path in sorted(iter_public_wiki_pages(root_path)):
        rel = md_path.relative_to(root_path).as_posix()
        txt = read_text(md_path)
        for kind, pat in PRIVATE_LEAK_PATTERNS:
            m = pat.search(txt)
            if m:
                snippet = m.group(0)[:48]
                private_leaks.append(f"{rel}: {kind} ({snippet})")

    epistemic_tensions = _detect_epistemic_tensions(pages)
    supersession_anomalies = _detect_supersession_anomalies(pages)

    fatal_ok = not (
        broken_links
        or ambiguous_links
        or missing_from_index
        or private_leaks
        or (require_fresh_catalog and cat_state != "fresh")
    )
    return VerificationReport(
        ok=fatal_ok,
        catalog_status=cat_state,
        broken_links=broken_links,
        ambiguous_links=ambiguous_links,
        orphan_pages=orphan_pages,
        missing_from_index=missing_from_index,
        missing_counterpoints=missing_counterpoints,
        missing_attribution=missing_attribution,
        private_leaks=private_leaks,
        epistemic_tensions=epistemic_tensions,
        supersession_anomalies=supersession_anomalies,
    )


def build_typed_graph(
    catalog: dict[str, Any],
    *,
    hub_degree_exponent: float = 0.85,
) -> dict[str, Any]:
    """Construct an undirected + directed relation-weighted knowledge graph."""
    pages = catalog.get("pages", [])
    by_id = {p["id"]: p for p in pages}
    structural = {
        p["id"]
        for p in pages
        if p.get("legacy_id") in STRUCTURAL_HUB_STEMS
        or p.get("type") in {"index", "log"}
    }

    adj_undirected: dict[str, set[str]] = {pid: set() for pid in by_id}
    raw_weights: dict[tuple[str, str], float] = defaultdict(float)
    in_degree: Counter[str] = Counter()

    for p in pages:
        u = p["id"]
        typed_map: dict[str, str] = {}
        for tl in p.get("typed_links", []):
            tgt = tl.get("resolved_target")
            if isinstance(tgt, str) and tgt in by_id and tgt != u:
                typed_map[tgt] = str(tl.get("relation", "mentions"))

        for v in p.get("resolved_links", []):
            if v not in by_id or v == u:
                continue
            adj_undirected[u].add(v)
            adj_undirected[v].add(u)
            if u not in structural and v not in structural:
                in_degree[v] += 1
                rel = typed_map.get(v, "mentions")
                w = RELATION_WEIGHTS.get(rel, 0.65)
                raw_weights[(u, v)] = max(raw_weights[(u, v)], w)
                # Weak symmetric backlink conductance so citing syntheses are reachable from sources
                raw_weights[(v, u)] = max(raw_weights[(v, u)], w * 0.55)

        for v, rel in typed_map.items():
            adj_undirected[u].add(v)
            adj_undirected[v].add(u)
            if u not in structural and v not in structural:
                w = RELATION_WEIGHTS.get(rel, 1.0)
                raw_weights[(u, v)] = max(raw_weights[(u, v)], w)
                raw_weights[(v, u)] = max(raw_weights[(v, u)], w * 0.65)

    weighted_out: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for (u, v), base_w in raw_weights.items():
        deg_v = in_degree[v] + len(adj_undirected.get(v, set())) // 2
        penalized = base_w / max(1.0, math.log2(2.0 + deg_v) ** hub_degree_exponent)
        weighted_out[u].append((v, penalized))

    # Row-normalize transition probabilities
    transitions: dict[str, list[tuple[str, float]]] = {}
    for u, edges in weighted_out.items():
        total = sum(w for _, w in edges)
        if total > 0:
            transitions[u] = [(v, w / total) for v, w in sorted(edges)]

    return {
        "nodes": by_id,
        "structural": structural,
        "adj": {k: sorted(v) for k, v in adj_undirected.items()},
        "transitions": transitions,
        "in_degree": in_degree,
    }


def typed_personalized_pagerank(
    graph: dict[str, Any],
    seed_weights: dict[str, float],
    *,
    alpha: float = 0.20,
    iterations: int = 18,
) -> dict[str, float]:
    """Compute Hub-Penalized Typed Personalized PageRank from weighted lexical seeds."""
    structural = graph["structural"]
    clean_seeds = {
        pid: float(w)
        for pid, w in seed_weights.items()
        if pid in graph["nodes"] and pid not in structural and w > 0
    }
    if not clean_seeds:
        return {}
    seed_sum = sum(clean_seeds.values())
    teleport = {pid: w / seed_sum for pid, w in clean_seeds.items()}

    scores: dict[str, float] = dict(teleport)
    transitions: dict[str, list[tuple[str, float]]] = graph["transitions"]

    for _ in range(max(1, iterations)):
        nxt: dict[str, float] = {pid: alpha * p0 for pid, p0 in teleport.items()}
        dangling_mass = 0.0
        for u, mass in scores.items():
            if mass <= 1e-9:
                continue
            outs = transitions.get(u)
            if not outs:
                dangling_mass += (1.0 - alpha) * mass
                continue
            spread = (1.0 - alpha) * mass
            for v, prob in outs:
                nxt[v] = nxt.get(v, 0.0) + spread * prob
        if dangling_mass > 0:
            for pid, p0 in teleport.items():
                nxt[pid] = nxt.get(pid, 0.0) + dangling_mass * p0
        scores = nxt

    return scores


def graph_stats(catalog: dict[str, Any]) -> dict[str, Any]:
    g = build_typed_graph(catalog)
    nodes = g["nodes"]
    adj = g["adj"]
    edge_pairs = sum(len(nbrs) for nbrs in adj.values()) // 2
    typed_counts: Counter[str] = Counter()
    for p in nodes.values():
        for tl in p.get("typed_links", []):
            typed_counts[str(tl.get("relation", "unknown"))] += 1

    non_structural = [pid for pid in nodes if pid not in g["structural"]]
    orphans = [pid for pid in non_structural if not adj.get(pid)]
    top_hubs = sorted(
        ((pid, len(adj.get(pid, []))) for pid in non_structural),
        key=lambda kv: (-kv[1], kv[0]),
    )[:10]
    return {
        "nodes": len(nodes),
        "non_structural_nodes": len(non_structural),
        "undirected_edges": edge_pairs,
        "typed_relations": dict(sorted(typed_counts.items())),
        "orphans": len(orphans),
        "top_semantic_hubs": [{"id": pid, "degree": deg} for pid, deg in top_hubs],
    }


def graph_neighbors(
    catalog: dict[str, Any],
    page_query: str,
    *,
    depth: int = 1,
) -> dict[str, Any]:
    pages = catalog.get("pages", [])
    sym = build_symbol_table(pages)
    start_id, _ = resolve_symbol(sym, page_query)
    if not start_id:
        raise ValueError(f"Page not found in catalog: {page_query}")
    g = build_typed_graph(catalog)
    adj = g["adj"]
    visited = {start_id: 0}
    queue = deque([start_id])
    layers: dict[int, list[str]] = defaultdict(list)
    while queue:
        u = queue.popleft()
        d = visited[u]
        if d >= depth:
            continue
        for v in adj.get(u, []):
            if v not in visited and v not in g["structural"]:
                visited[v] = d + 1
                layers[d + 1].append(v)
                queue.append(v)
    return {
        "root": start_id,
        "depth": depth,
        "layers": {str(k): sorted(v) for k, v in sorted(layers.items())},
        "neighbors": sorted(pid for pid, d in visited.items() if d > 0),
    }


def graph_shortest_path(
    catalog: dict[str, Any],
    src_query: str,
    dst_query: str,
) -> list[str] | None:
    pages = catalog.get("pages", [])
    sym = build_symbol_table(pages)
    src_id, _ = resolve_symbol(sym, src_query)
    dst_id, _ = resolve_symbol(sym, dst_query)
    if not src_id or not dst_id:
        return None
    if src_id == dst_id:
        return [src_id]
    g = build_typed_graph(catalog)
    adj = g["adj"]
    prev: dict[str, str | None] = {src_id: None}
    queue = deque([src_id])
    while queue:
        u = queue.popleft()
        for v in adj.get(u, []):
            if v in g["structural"] and v != dst_id:
                continue
            if v not in prev:
                prev[v] = u
                if v == dst_id:
                    path: list[str] = []
                    cur: str | None = v
                    while cur is not None:
                        path.append(cur)
                        cur = prev[cur]
                    return list(reversed(path))
                queue.append(v)
    return None


def compute_corroborated_retention(
    page_type: str,
    age_days: int | None,
    *,
    confidence: float | None = None,
    corroborating_sources: int = 0,
    inbound_citations: int = 0,
    config: AletheiaConfig | None = None,
) -> tuple[float | None, float]:
    """Compute Multi-Source Corroboration-Weighted Belief Retention `R(p, t)`.

    Formula:
      tau_eff(p) = tau_type(p) * (1 + alpha * ln(1 + k_ind) + beta * ln(1 + d_cite))
      R(p, t)    = c_0(p) * 2^(-Delta_t / tau_eff(p))
    """
    halflives = config.type_halflife_days if config else DEFAULT_TYPE_HALFLIFE_DAYS
    alpha = config.corroboration_alpha if config else 0.32
    beta = config.citation_beta if config else 0.18

    base_tau = float(halflives.get(page_type, 240.0))
    multiplier = (
        1.0
        + alpha * math.log1p(max(0, corroborating_sources))
        + beta * math.log1p(max(0, inbound_citations))
    )
    tau_eff = round(base_tau * multiplier, 2)
    if age_days is None:
        return None, tau_eff

    c0 = max(0.25, min(1.0, confidence)) if confidence is not None else 0.85
    retention = c0 * (2.0 ** (-max(0, age_days) / max(1.0, tau_eff)))
    return round(retention, 4), tau_eff


def belief_retention_audit(
    root: str | Path = ".",
    *,
    today: dt.date | None = None,
    stale_threshold: float | None = None,
    top: int = 25,
) -> dict[str, Any]:
    """Audit epistemic confidence, corroboration-weighted retention, and supersession."""
    cfg = AletheiaConfig.load(root)
    today = today or dt.date.today()
    threshold = (
        stale_threshold
        if stale_threshold is not None
        else cfg.stale_retention_threshold
    )
    catalog, _ = load_catalog(cfg.root)
    structural = {
        p["id"]
        for p in catalog.get("pages", [])
        if p.get("legacy_id") in STRUCTURAL_HUB_STEMS
    }

    records: list[dict[str, Any]] = []
    for p in catalog.get("pages", []):
        page_type = p.get("type", "overview")
        d_created = parse_iso_date(p.get("created"))
        d_updated = parse_iso_date(p.get("updated"))
        d_confirmed = parse_iso_date(p.get("last_confirmed"))
        reinforced = max(
            [d for d in (d_created, d_updated, d_confirmed) if d is not None],
            default=None,
        )
        age = max(0, (today - reinforced).days) if reinforced else None

        conf = p.get("confidence")
        conf_label = p.get("confidence_label")
        # Derive empirical claim confidence if frontmatter omitted it
        if conf is None and p.get("claims"):
            vals = [float(c["confidence"]) for c in p["claims"] if "confidence" in c]
            if vals:
                conf = round(sum(vals) / len(vals), 4)
                _, conf_label = parse_confidence_value(conf)

        k_ind = len(p.get("source_pages", [])) + len(p.get("source_files", []))
        non_hub_backlinks = [
            b for b in p.get("backlinks", []) if b not in structural
        ]
        d_cite = len(non_hub_backlinks)

        retention, tau_eff = compute_corroborated_retention(
            page_type,
            age,
            confidence=conf,
            corroborating_sources=k_ind,
            inbound_citations=d_cite,
            config=cfg,
        )
        sup_by = p.get("superseded_by")
        records.append(
            {
                "id": p["id"],
                "path": p["path"],
                "type": page_type,
                "last_reinforced": reinforced.isoformat() if reinforced else None,
                "age_days": age,
                "effective_halflife_days": tau_eff,
                "corroborating_sources": k_ind,
                "inbound_citations": d_cite,
                "confidence": conf,
                "confidence_label": conf_label,
                "retention": retention,
                "superseded_by": sup_by,
                "stale": bool(retention is not None and retention < threshold),
            }
        )

    stale = sorted(
        (r for r in records if r["stale"]),
        key=lambda r: (r["retention"] if r["retention"] is not None else 1.0),
    )
    low_conf = sorted(
        (r for r in records if r["confidence"] is not None and r["confidence"] < 0.6),
        key=lambda r: float(r["confidence"]),
    )
    superseded = [r for r in records if r["superseded_by"]]
    no_date = [r for r in records if r["last_reinforced"] is None]

    return {
        "generated_for": today.isoformat(),
        "stale_threshold": threshold,
        "total_pages": len(records),
        "counts": {
            "stale": len(stale),
            "low_confidence": len(low_conf),
            "superseded": len(superseded),
            "no_date": len(no_date),
        },
        "stale_candidates": stale[:top],
        "low_confidence": low_conf[:top],
        "superseded": superseded[:top],
        "no_date_sample": no_date[:top],
    }


def scrub_text(text: str) -> tuple[str, list[dict[str, Any]]]:
    """Scan text for secrets, tokens, private keys, and workstation/private-layer paths."""
    findings: list[dict[str, Any]] = []
    lines = text.splitlines()
    for lineno, line in enumerate(lines, 1):
        for kind, pat, _repl in SCRUB_PATTERNS:
            if kind == "private_key":
                continue
            for m in pat.finditer(line):
                raw_hit = m.group(0)
                preview = (
                    raw_hit[:6] + "…" + raw_hit[-4:]
                    if len(raw_hit) > 14
                    else "[REDACTED]"
                )
                findings.append(
                    {
                        "line": lineno,
                        "kind": kind,
                        "preview": preview,
                    }
                )
    # Multi-line private key check
    for m in SCRUB_PATTERNS[2][1].finditer(text):
        lineno = text[: m.start()].count("\n") + 1
        findings.append(
            {"line": lineno, "kind": "private_key", "preview": "-----BEGIN * PRIVATE KEY-----"}
        )

    redacted = text
    for _kind, pat, repl in SCRUB_PATTERNS:
        redacted = pat.sub(repl, redacted)
    return redacted, findings
