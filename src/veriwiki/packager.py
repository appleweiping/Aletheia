"""Stage 3: Submodular Budgeted Context Compiler (L0 / L1 / L2 / L3).

Compiles query-specific, cryptographically rebound evidence packs `[W1..Wk]`:
  1. Field-weighted BM25F over Compact Catalog v3 (`title`, `tags`, `headings`,
     `claims`, `body`), with transparent fallback for legacy v2 dictionaries.
  2. Hybrid Typed-Graph expansion via Hub-Penalized Personalized PageRank + RRF
     and seed-balanced graph slot allocation.
  3. Monotone submodular + MMR diversity optimization across heading-scoped
     evidence spans under strict total (`max_chars`) and per-source
     (`max_source_chars`) character budgets.
  4. Fail-closed live SHA-256 rebinding from `wiki/` files on disk, automatic
     provenance sanitization, and epistemic warning attachment (`superseded_by`,
     active `contradicts` tensions).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .compiler import (
    build_symbol_table,
    load_catalog,
    resolve_symbol,
)
from .config import STRUCTURAL_HUB_STEMS, VeriWikiConfig
from .ir import (
    body_without_frontmatter,
    parse_page_ir,
    read_text,
    read_text_with_digest,
    resolve_public_wiki_path,
    resolve_root,
    sanitize_public_provenance,
    tokenize,
)
from .verifier import build_typed_graph, typed_personalized_pagerank

FIELD_WEIGHTS: dict[str, float] = {
    "t": 3.5,  # title + stem + aliases
    "g": 2.5,  # tags
    "h": 2.0,  # headings
    "c": 1.8,  # structured claims
    "b": 1.0,  # body terms
}


def _extract_page_field_terms(page: dict[str, Any]) -> dict[str, dict[str, int]]:
    """Return normalized field term counts for v3 or legacy v2 page records."""
    ft = page.get("field_terms")
    if isinstance(ft, dict) and ft:
        return ft
    # Fallback for legacy v2 synthetic test catalogs
    title_str = f"{page.get('title', '')} {page.get('legacy_id', '')} {' '.join(page.get('aliases', []))}"
    tags_str = " ".join(page.get("tags", []))
    head_str = " ".join(page.get("headings", []))
    body_str = str(page.get("body_text") or page.get("search_text") or page.get("body_preview") or "")
    return {
        "t": dict(Counter(tokenize(title_str))),
        "g": dict(Counter(tokenize(tags_str))),
        "h": dict(Counter(tokenize(head_str))),
        "b": dict(Counter(tokenize(body_str, drop_stopwords=True))),
    }


def _compute_query_idf(
    pages: list[dict[str, Any]],
    query_terms: list[str],
) -> tuple[dict[str, float], list[tuple[dict[str, Any], dict[str, dict[str, int]], int]]]:
    unique_q = set(query_terms)
    df: Counter[str] = Counter()
    prepared: list[tuple[dict[str, Any], dict[str, dict[str, int]], int]] = []
    for p in pages:
        ft = _extract_page_field_terms(p)
        doc_len = max(10, int(p.get("word_count") or sum(ft.get("b", {}).values()) or 20))
        present = {
            tok
            for tok in unique_q
            if any(tok in fmap for fmap in ft.values())
        }
        for tok in present:
            df[tok] += 1
        prepared.append((p, ft, doc_len))

    n_docs = max(1, len(pages))
    idf = {
        tok: math.log(1.0 + (n_docs - df[tok] + 0.5) / (df[tok] + 0.5))
        for tok in unique_q
    }
    return idf, prepared


def search_bm25f(
    catalog: dict[str, Any],
    query: str,
    *,
    top: int = 10,
    include_structural: bool = False,
) -> list[dict[str, Any]]:
    """Field-weighted BM25F ranking over catalog records."""
    q_tokens = tokenize(query)
    if not q_tokens:
        return []
    pages = [
        p
        for p in catalog.get("pages", [])
        if isinstance(p, dict)
        and (
            include_structural
            or p.get("legacy_id") not in STRUCTURAL_HUB_STEMS
        )
    ]
    if not pages:
        return []

    idf, prepared = _compute_query_idf(pages, q_tokens)
    avg_dl = sum(dl for _, _, dl in prepared) / max(1, len(prepared))
    k1 = 1.5
    b = 0.75
    q_counts = Counter(q_tokens)
    folded_phrase = re.sub(r"\s+", " ", query).strip().casefold()

    scored: list[dict[str, Any]] = []
    for p, ft, doc_len in prepared:
        score = 0.0
        norm = 1.0 - b + b * (doc_len / max(1.0, avg_dl))
        for tok, q_tf in q_counts.items():
            pseudo_tf = 0.0
            for field_key, f_weight in FIELD_WEIGHTS.items():
                fmap = ft.get(field_key)
                if fmap and tok in fmap:
                    pseudo_tf += f_weight * fmap[tok]
            if pseudo_tf <= 0.0:
                continue
            tf_sat = (pseudo_tf * (k1 + 1.0)) / (pseudo_tf + k1 * norm)
            score += idf.get(tok, 0.5) * tf_sat * (1.0 + 0.15 * (q_tf - 1))

        if score <= 0.0:
            continue

        # Exact phrase bonus on title / preview
        if len(folded_phrase) >= 3:
            if folded_phrase in str(p.get("title", "")).casefold():
                score += 4.5
            elif folded_phrase in str(p.get("body_preview", "")).casefold():
                score += 2.0

        # Mild discount on superseded pages so canonical replacements rank above them
        if p.get("superseded_by"):
            score *= 0.55

        scored.append(
            {
                "score": round(score, 4),
                "bm25": round(score, 4),
                "id": p["id"],
                "legacy_id": p.get("legacy_id", ""),
                "title": p.get("title", p["id"]),
                "type": p.get("type", ""),
                "path": p.get("path", ""),
                "via": "bm25",
                "preview": p.get("body_preview", ""),
            }
        )

    scored.sort(key=lambda item: (-item["score"], item["title"].casefold(), item["id"]))
    return scored[:top]


def search_hybrid_graph(
    catalog: dict[str, Any],
    query: str,
    *,
    top: int = 10,
    ppr_alpha: float = 0.20,
    expand_weight: float = 0.45,
) -> list[dict[str, Any]]:
    """Hybrid search fusing BM25F with Hub-Penalized Typed Personalized PageRank via RRF."""
    lexical = search_bm25f(catalog, query, top=max(top * 3, 24))
    if not lexical:
        return []

    graph = build_typed_graph(catalog)
    by_id = graph["nodes"]
    structural = graph["structural"]

    seed_weights = {
        r["id"]: r["score"] / (idx + 1.0)
        for idx, r in enumerate(lexical[: min(8, len(lexical))])
    }
    ppr_scores = typed_personalized_pagerank(
        graph, seed_weights, alpha=ppr_alpha, iterations=18
    )

    rrf: dict[str, float] = defaultdict(float)
    via: dict[str, str] = {}
    base_bm25 = {r["id"]: r["bm25"] for r in lexical}
    k_rrf = 45.0

    for rank, r in enumerate(lexical):
        pid = r["id"]
        rrf[pid] += 1.0 / (k_rrf + rank + 1)
        via[pid] = "bm25"

    ppr_ranked = sorted(
        (
            (pid, sc)
            for pid, sc in ppr_scores.items()
            if pid not in structural and pid in by_id
        ),
        key=lambda kv: (-kv[1], kv[0]),
    )[: max(top * 3, 30)]

    for rank, (pid, _sc) in enumerate(ppr_ranked):
        rrf[pid] += expand_weight * (1.0 / (k_rrf + rank + 1))
        via.setdefault(pid, "graph")

    results: list[dict[str, Any]] = []
    for pid, fused_score in rrf.items():
        page = by_id.get(pid)
        if not page:
            continue
        if page.get("superseded_by") and pid not in base_bm25:
            fused_score *= 0.5
        results.append(
            {
                "score": round(fused_score, 6),
                "bm25": base_bm25.get(pid, 0.0),
                "ppr": round(ppr_scores.get(pid, 0.0), 6),
                "id": pid,
                "legacy_id": page.get("legacy_id", ""),
                "title": page.get("title", pid),
                "type": page.get("type", ""),
                "path": page.get("path", ""),
                "via": via.get(pid, "graph"),
                "preview": page.get("body_preview", ""),
            }
        )

    results.sort(
        key=lambda item: (-item["score"], -item["bm25"], item["title"].casefold())
    )
    return results[:top]


def split_markdown_sections(text: str) -> list[tuple[str, str]]:
    """Split a Markdown page body into `(heading, content)` sections."""
    body, _line = body_without_frontmatter(text)
    body = body.strip()
    if not body:
        return []
    sections: list[tuple[str, str]] = []
    heading = "Introduction"
    buf: list[str] = []
    for line in body.splitlines():
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if m:
            chunk = "\n".join(buf).strip()
            if chunk:
                sections.append((heading, chunk))
            heading = m.group(1).strip()
            buf = []
        else:
            buf.append(line)
    chunk = "\n".join(buf).strip()
    if chunk:
        sections.append((heading, chunk))
    return sections


def trim_evidence_window(
    text: str,
    query: str,
    query_tokens: list[str],
    max_chars: int,
) -> tuple[str, bool]:
    """Window-trim a section around its highest-signal query anchor."""
    compact = text.strip()
    if len(compact) <= max_chars:
        return compact, False

    folded = compact.casefold()
    phrase = query.strip().casefold()
    anchor = folded.find(phrase) if phrase else -1
    if anchor < 0:
        needles = [
            tok.casefold()
            for tok in sorted(set(query_tokens), key=lambda x: (-len(x), x))
            if len(tok) > 1
        ]
        anchor = next(
            (pos for needle in needles if (pos := folded.find(needle)) >= 0),
            0,
        )

    start = max(0, anchor - max_chars // 3)
    end = min(len(compact), start + max_chars)
    if end - start < max_chars:
        start = max(0, end - max_chars)

    if start > 0:
        nl = compact.find("\n", start, min(anchor + 1, start + 240))
        if nl >= 0:
            start = nl + 1
    if end < len(compact):
        nl = compact.rfind("\n", max(start, end - 240), end)
        if nl > start:
            end = nl

    excerpt = compact[start:end].strip()
    if start > 0:
        excerpt = "… " + excerpt
    if end < len(compact):
        excerpt += " …"
    if len(excerpt) > max_chars:
        excerpt = excerpt[: max_chars - 1].rstrip() + "…"
    return excerpt, True


def section_lexical_relevance(
    heading: str,
    content: str,
    query: str,
    query_tokens: list[str],
    idf: dict[str, float],
) -> float:
    h_counts = Counter(tokenize(heading))
    c_counts = Counter(tokenize(content))
    score = 0.0
    for tok in set(query_tokens):
        w_idf = idf.get(tok, 1.0)
        score += w_idf * min(h_counts[tok], 2) * 1.4
        score += w_idf * min(c_counts[tok], 4) * 1.9
    phrase = re.sub(r"\s+", " ", query).strip().casefold()
    if len(phrase) >= 3:
        if phrase in heading.casefold():
            score += 3.0
        if phrase in re.sub(r"\s+", " ", content).casefold():
            score += 7.0
    return score


def select_best_section(
    text: str,
    query: str,
    max_chars: int = 2400,
    idf: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Select the highest-signal heading-scoped excerpt for a single page."""
    if max_chars < 80:
        raise ValueError("max_chars must be at least 80")
    sections = split_markdown_sections(text)
    if not sections:
        return {"heading": "", "text": "", "truncated": False, "sha256": ""}
    q_tokens = tokenize(query)
    idf_map = idf or {t: 1.0 for t in q_tokens}
    ranked = sorted(
        enumerate(sections),
        key=lambda item: (
            -section_lexical_relevance(
                item[1][0], item[1][1], query, q_tokens, idf_map
            ),
            item[0],
        ),
    )
    _idx, (heading, content) = ranked[0]
    excerpt, truncated = trim_evidence_window(content, query, q_tokens, max_chars)
    sec_sha = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
    return {
        "heading": heading,
        "text": excerpt,
        "truncated": truncated,
        "sha256": sec_sha,
    }


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / len(a | b)


def submodular_select_excerpts(
    candidate_spans: list[dict[str, Any]],
    query_tokens: list[str],
    idf: dict[str, float],
    *,
    top: int,
    max_chars: int,
    max_source_chars: int,
    reserved_graph_slots: int = 0,
    coverage_weight: float = 2.40,
    redundancy_weight: float = 3.20,
    cost_exponent: float = 0.35,
) -> list[dict[str, Any]]:
    """Cost-normalized greedy submodular + MMR diversity excerpt selection.

    Maximizes:
      F(S) = sum_{s in S} Rel_norm(s)
             + lambda_cov * sum_{t in Q} idf(t) * max_{s in S} I[t in s]
             - lambda_red * sum_{s_i, s_j in S} Jaccard(tokens(s_i), tokens(s_j))
    subject to:
      |S| <= top, sum_{s in S} len(excerpt(s)) <= max_chars, one span per page.
    """
    if not candidate_spans or top < 1 or max_chars < 80:
        return []

    max_base = max((c["base_score"] for c in candidate_spans), default=1.0) or 1.0
    q_set = set(query_tokens)

    selected: list[dict[str, Any]] = []
    chosen_pages: set[str] = set()
    covered_q_terms: set[str] = set()
    covered_graph_seeds: set[str] = set()
    remaining_chars = max_chars
    graph_picked = 0

    while len(selected) < top and remaining_chars >= 80:
        effective_slots_left = min(top - len(selected), max(1, remaining_chars // 80))
        effective_graph_target = min(
            reserved_graph_slots,
            graph_picked + max(0, effective_slots_left - (1 if len(selected) == 0 else 0)),
        )
        need_graph_now = (
            effective_graph_target > graph_picked
            and effective_slots_left <= (effective_graph_target - graph_picked)
        )
        allowance = min(
            max_source_chars,
            remaining_chars - 80 * max(0, effective_slots_left - 1),
        )
        if allowance < 80:
            break

        best_idx = -1
        best_key: tuple[float, str] | None = None
        best_trimmed: tuple[str, bool] = ("", False)

        for idx, cand in enumerate(candidate_spans):
            pid = cand["page_id"]
            if pid in chosen_pages:
                continue
            if need_graph_now and cand["via"] != "graph":
                continue

            trimmed_txt, was_trunc = trim_evidence_window(
                cand["raw_section_text"],
                cand["query"],
                query_tokens,
                allowance,
            )
            if not trimmed_txt:
                continue

            span_toks = cand["tokens"]
            rel_norm = (cand["base_score"] / max_base) * 3.0 + cand["section_rel"] * 0.25
            uncovered_gain = sum(
                idf.get(t, 1.0) for t in (q_set & span_toks) - covered_q_terms
            )
            max_sim = max(
                (_jaccard(span_toks, prev["tokens"]) for prev in selected),
                default=0.0,
            )
            graph_bonus = 0.0
            if cand["via"] == "graph" and graph_picked < reserved_graph_slots:
                graph_bonus += 0.35
                seed_id = cand.get("seed_id")
                if seed_id and seed_id not in covered_graph_seeds:
                    graph_bonus += 0.65

            marginal = (
                rel_norm
                + coverage_weight * uncovered_gain
                + graph_bonus
                - redundancy_weight * max_sim
            )
            cost = max(120.0, float(len(trimmed_txt))) ** cost_exponent
            utility = round(marginal / cost if marginal >= 0 else marginal * cost, 8)
            rank_key = (utility, pid)

            if best_key is None or utility > best_key[0] or (utility == best_key[0] and pid < best_key[1]):
                best_key = rank_key
                best_idx = idx
                best_trimmed = (trimmed_txt, was_trunc)

        if best_idx < 0 and need_graph_now:
            reserved_graph_slots = graph_picked
            continue
        if best_idx < 0:
            break

        winner = dict(candidate_spans[best_idx])
        winner["excerpt"] = best_trimmed[0]
        winner["truncated"] = best_trimmed[1]
        winner["marginal_utility"] = round(best_key[0] if best_key else 0.0, 4)
        selected.append(winner)
        chosen_pages.add(winner["page_id"])
        covered_q_terms |= q_set & winner["tokens"]
        remaining_chars -= len(winner["excerpt"])
        if winner["via"] == "graph":
            graph_picked += 1
            if winner.get("seed_id"):
                covered_graph_seeds.add(winner["seed_id"])

    return selected


def _balanced_graph_candidates(
    by_id: dict[str, dict[str, Any]],
    graph: dict[str, Any],
    lexical_seeds: list[dict[str, Any]],
    lexical_ids: set[str],
    *,
    ppr_alpha: float = 0.20,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Generate Hub-Penalized Typed-PPR graph discoveries with seed attribution."""
    if not lexical_seeds:
        return [], {}
    structural = graph["structural"]
    adj = graph["adj"]

    seed_slice = lexical_seeds[: min(4, len(lexical_seeds))]
    seed_weights = {
        s["id"]: s["score"] / (rank + 1.0) for rank, s in enumerate(seed_slice)
    }
    ppr = typed_personalized_pagerank(graph, seed_weights, alpha=ppr_alpha, iterations=18)

    # Track closest / strongest lexical seed for explainable `connected_to`
    seed_for_page: dict[str, str] = {}
    best_seed_contrib: dict[str, float] = defaultdict(float)
    for rank, seed in enumerate(seed_slice):
        sid = seed["id"]
        for nbr in adj.get(sid, []):
            if nbr in structural or nbr in lexical_ids:
                continue
            deg = len(adj.get(nbr, []))
            contrib = (1.0 / (rank + 1.0)) / max(1.0, math.log2(deg + 2.0))
            if contrib > best_seed_contrib[nbr]:
                best_seed_contrib[nbr] = contrib
                seed_for_page[nbr] = sid

    raw_cands: list[dict[str, Any]] = []
    for pid, ppr_sc in sorted(ppr.items(), key=lambda kv: (-kv[1], kv[0])):
        if pid in structural or pid in lexical_ids or ppr_sc <= 1e-6:
            continue
        page = by_id.get(pid)
        if not page:
            continue
        # Require either direct 1-hop seed connection or high 2-hop PPR score
        if pid not in seed_for_page:
            # Attribute 2-hop discovery to whichever seed reaches a common neighbor
            nbr_set = set(adj.get(pid, []))
            for seed in seed_slice:
                if nbr_set & set(adj.get(seed["id"], [])):
                    seed_for_page[pid] = seed["id"]
                    break
        if pid not in seed_for_page:
            continue
        raw_cands.append(
            {
                "score": round(ppr_sc * 10.0 + best_seed_contrib.get(pid, 0.0), 6),
                "bm25": 0.0,
                "id": pid,
                "legacy_id": page.get("legacy_id", ""),
                "title": page.get("title", pid),
                "type": page.get("type", ""),
                "path": page.get("path", ""),
                "via": "graph",
            }
        )

    raw_cands.sort(key=lambda x: (-x["score"], x["id"]))

    # Round-robin interleave across seeds so seed #1 never monopolizes graph slots
    queues: dict[str, list[dict[str, Any]]] = {s["id"]: [] for s in seed_slice}
    for c in raw_cands:
        sid = seed_for_page.get(c["id"], "")
        if sid in queues:
            queues[sid].append(c)

    interleaved: list[dict[str, Any]] = []
    seen: set[str] = set()
    while len(interleaved) < min(len(raw_cands), 18):
        progressed = False
        for s in seed_slice:
            q = queues[s["id"]]
            while q and q[0]["id"] in seen:
                q.pop(0)
            if q:
                item = q.pop(0)
                interleaved.append(item)
                seen.add(item["id"])
                progressed = True
        if not progressed:
            break
    return interleaved, seed_for_page


def build_context_pack(
    root: str | Path,
    catalog: dict[str, Any],
    query: str,
    *,
    top: int = 6,
    max_chars: int = 12000,
    max_source_chars: int = 2400,
    use_graph: bool = False,
    submodular: bool = True,
) -> dict[str, Any]:
    """Compile a budgeted, submodular, cryptographically rebound `[W1..Wk]` pack."""
    if not query or not query.strip():
        raise ValueError("query must not be empty")
    if top < 1:
        raise ValueError("top must be at least 1")
    if max_chars < 200:
        raise ValueError("max_chars must be at least 200")
    if max_source_chars < 80:
        raise ValueError("max_source_chars must be at least 80")

    root_path = resolve_root(root)
    cfg = VeriWikiConfig.load(root_path)
    q_tokens = tokenize(query)
    pages = [p for p in catalog.get("pages", []) if isinstance(p, dict) and "id" in p]
    by_id = {p["id"]: p for p in pages}
    idf, _ = _compute_query_idf(pages, q_tokens) if q_tokens else ({}, [])

    candidate_limit = max(top * 4, 24)
    base_candidates = search_bm25f(catalog, query, top=candidate_limit)
    base_ids = {r["id"] for r in base_candidates}

    graph_candidates: list[dict[str, Any]] = []
    graph_seed: dict[str, str] = {}
    if use_graph and top >= 3 and base_candidates:
        graph = build_typed_graph(catalog, hub_degree_exponent=cfg.hub_degree_exponent)
        graph_candidates, graph_seed = _balanced_graph_candidates(
            by_id,
            graph,
            base_candidates,
            base_ids,
            ppr_alpha=cfg.ppr_alpha,
        )

    reserved_graph = (
        min(max(1, top // 3), top - 1)
        if (use_graph and graph_candidates and top >= 3)
        else 0
    )

    if reserved_graph > 0:
        direct_slots = top - reserved_graph
        ordered_pool = (
            base_candidates[: max(direct_slots * 2, 8)]
            + graph_candidates[: max(reserved_graph * 3, 6)]
            + base_candidates[max(direct_slots * 2, 8) :]
        )
    else:
        ordered_pool = base_candidates

    # Hydrate live candidate pages fail-closed from disk (verifying confinement & ID match)
    seen_pool: set[str] = set()
    candidate_spans: list[dict[str, Any]] = []
    symbol_table = build_symbol_table(pages)

    for cand in ordered_pool:
        pid = cand.get("id", "")
        if not pid or pid in seen_pool:
            continue
        seen_pool.add(pid)
        cat_page = by_id.get(pid)
        if not cat_page:
            continue
        page_path = resolve_public_wiki_path(root_path, cat_page.get("path"))
        if page_path is None:
            continue
        try:
            page_text, page_sha256 = read_text_with_digest(page_path)
            live_ir = parse_page_ir(
                root_path,
                page_path,
                text=page_text,
                content_sha256=page_sha256,
                include_field_terms=False,
            )
        except (OSError, RuntimeError, ValueError):
            continue

        # Fail-closed against catalog tampering (id/path mismatch)
        if live_ir.id != pid:
            continue

        sections = split_markdown_sections(page_text)
        if not sections:
            continue

        # Score sections on this live page; keep top 2 distinct sections if submodular, else top 1
        sec_scored = sorted(
            enumerate(sections),
            key=lambda item: (
                -section_lexical_relevance(
                    item[1][0], item[1][1], query, q_tokens, idf
                ),
                item[0],
            ),
        )
        best_idx, (best_heading, best_content) = sec_scored[0]
        sec_rel = section_lexical_relevance(
            best_heading, best_content, query, q_tokens, idf
        )
        sec_sha = hashlib.sha256(best_content.encode("utf-8")).hexdigest()[:16]
        span_tokens = set(
            tokenize(f"{live_ir.title} {best_heading} {best_content}", drop_stopwords=True)
        )

        # Build epistemic warnings (supersession or explicit contradiction edges)
        warnings: list[str] = []
        if live_ir.superseded_by:
            sup_id, _ = resolve_symbol(symbol_table, live_ir.superseded_by)
            warnings.append(f"superseded_by:{sup_id or live_ir.superseded_by}")
        for tl in live_ir.typed_links:
            if tl.get("relation") == "contradicts":
                t_id, _ = resolve_symbol(symbol_table, str(tl.get("target", "")))
                warnings.append(f"contradicts:{t_id or tl.get('target')}")

        candidate_spans.append(
            {
                "page_id": live_ir.id,
                "live_ir": live_ir,
                "page_sha256": page_sha256,
                "section_heading": best_heading,
                "section_sha256": sec_sha,
                "raw_section_text": best_content,
                "section_rel": sec_rel,
                "base_score": float(cand.get("score", 0.0)),
                "via": cand.get("via", "bm25"),
                "seed_id": graph_seed.get(live_ir.id),
                "query": query,
                "tokens": span_tokens,
                "epistemic_warnings": warnings,
            }
        )

    if submodular:
        chosen_spans = submodular_select_excerpts(
            candidate_spans,
            q_tokens,
            idf,
            top=top,
            max_chars=max_chars,
            max_source_chars=max_source_chars,
            reserved_graph_slots=reserved_graph,
            coverage_weight=cfg.submodular_coverage_weight,
            redundancy_weight=cfg.submodular_redundancy_weight,
            cost_exponent=cfg.submodular_cost_exponent,
        )
    else:
        # Baseline greedy top-K without submodular coverage/diversity optimization
        chosen_spans = []
        rem = max_chars
        for sp in candidate_spans:
            if len(chosen_spans) >= top or rem < 80:
                break
            slots_rem = min(top - len(chosen_spans), max(1, rem // 80))
            allow = min(max_source_chars, rem - 80 * max(0, slots_rem - 1))
            txt, trunc = trim_evidence_window(
                sp["raw_section_text"], query, q_tokens, allow
            )
            if not txt:
                continue
            item = dict(sp)
            item["excerpt"] = txt
            item["truncated"] = trunc
            chosen_spans.append(item)
            rem -= len(txt)

    citations: list[dict[str, Any]] = []
    total_chars_used = 0
    for idx, sp in enumerate(chosen_spans, 1):
        live_ir = sp["live_ir"]
        connected_to = None
        if use_graph and sp["via"] == "graph":
            sid = graph_seed.get(live_ir.id)
            seed_page = by_id.get(sid or "")
            if seed_page and resolve_public_wiki_path(root_path, seed_page.get("path")) is not None:
                connected_to = sid

        safe_spages, red_spages = sanitize_public_provenance(live_ir.source_pages)
        safe_sfiles, red_sfiles = sanitize_public_provenance(live_ir.source_files)
        excerpt_text = sp["excerpt"]
        total_chars_used += len(excerpt_text)

        entry: dict[str, Any] = {
            "citation_id": f"W{idx}",
            "id": live_ir.id,
            "legacy_id": live_ir.legacy_id,
            "title": live_ir.title,
            "type": live_ir.type,
            "path": live_ir.path,
            "page_sha256": sp["page_sha256"],
            "section_sha256": sp["section_sha256"],
            "score": round(sp["base_score"], 6),
            "via": sp["via"],
            "connected_to": connected_to,
            "section": sp["section_heading"],
            "excerpt": excerpt_text,
            "truncated": sp["truncated"],
            "confidence": live_ir.confidence,
            "confidence_label": live_ir.confidence_label,
            "source_pages": safe_spages,
            "source_files": safe_sfiles,
            "redacted_source_pages": red_spages,
            "redacted_source_files": red_sfiles,
        }
        if sp.get("epistemic_warnings"):
            entry["epistemic_warnings"] = sp["epistemic_warnings"]
        citations.append(entry)

    # Compute pack-level coverage & redundancy diagnostics
    q_unique = set(q_tokens)
    covered_terms = set()
    span_tok_sets = [sp["tokens"] for sp in chosen_spans]
    for ts in span_tok_sets:
        covered_terms |= q_unique & ts
    coverage_ratio = (
        round(len(covered_terms) / len(q_unique), 4) if q_unique else 1.0
    )
    pair_sims: list[float] = []
    for i in range(len(span_tok_sets)):
        for j in range(i + 1, len(span_tok_sets)):
            pair_sims.append(_jaccard(span_tok_sets[i], span_tok_sets[j]))
    mean_redundancy = (
        round(sum(pair_sims) / len(pair_sims), 4) if pair_sims else 0.0
    )

    retrieval_mode = (
        "bm25f+typed-ppr+submodular"
        if (use_graph and submodular)
        else ("bm25f+submodular" if submodular else ("lexical+bounded-wiki-graph" if use_graph else "lexical"))
    )
    total_candidates = len(base_candidates) + len(graph_candidates)
    return {
        "query": query,
        "retrieval": retrieval_mode,
        "requested_top": top,
        "returned": len(citations),
        "candidate_count": total_candidates,
        "omitted_candidates": max(0, total_candidates - len(citations)),
        "excerpt_char_budget": max_chars,
        "excerpt_chars_used": total_chars_used,
        "max_source_chars": max_source_chars,
        "query_term_coverage": coverage_ratio,
        "mean_pairwise_redundancy": mean_redundancy,
        "citations": citations,
    }


def recent_log_headings(log_path: Path, limit: int = 8) -> list[str]:
    if not log_path.is_file():
        return []
    headings = [
        line.strip()
        for line in read_text(log_path).splitlines()
        if line.startswith("## [")
    ]
    return headings[-limit:]


def build_l0_pack(root: str | Path = ".") -> str:
    root_path = resolve_root(root)
    parts = [
        "# L0 Context Pack (VeriWiki Orientation)",
        "",
        "## Reader Context",
        read_text(root_path / "reader-context.md").strip(),
        "",
        "## Purpose",
        read_text(root_path / "purpose.md").strip(),
        "",
        "## Overview",
        read_text(root_path / "wiki" / "overview.md").strip(),
        "",
        "## Recent Log Headings",
    ]
    parts.extend(f"- {h}" for h in recent_log_headings(root_path / "wiki" / "log.md"))
    return "\n".join(parts).strip() + "\n"


def build_l1_pack(root: str | Path = ".") -> str:
    root_path = resolve_root(root)
    return read_text(root_path / "wiki" / "index.md")


def format_l2_markdown(pack: dict[str, Any]) -> str:
    lines = [
        f"# L2 Evidence Pack: {pack['query']}",
        "",
        f"- retrieval: {pack['retrieval']}",
        f"- catalog: {pack.get('catalog', 'in-memory')}",
        f"- citations: {pack['returned']} / {pack['requested_top']}",
        f"- excerpt budget: {pack['excerpt_chars_used']} / {pack['excerpt_char_budget']} characters",
        f"- query term coverage: {pack.get('query_term_coverage', 0.0):.1%}",
        f"- mean pairwise redundancy: {pack.get('mean_pairwise_redundancy', 0.0):.3f}",
        "- citation rule: cite local evidence as `[W1]`, `[W2]`, etc.; paths and SHA-256 digests below are rebound from live files.",
        "",
    ]
    for item in pack["citations"]:
        lines.append(f"## [{item['citation_id']}] {item['title']}")
        lines.append(f"- id: {item['id']}")
        lines.append(f"- type: {item['type']}")
        lines.append(f"- path: {item['path']}")
        lines.append(f"- page sha256: {item['page_sha256']}")
        lines.append(f"- retrieval: {item['via']} (score {item['score']})")
        if item.get("confidence_label"):
            lines.append(
                f"- epistemic confidence: {item['confidence_label']} ({item.get('confidence')})"
            )
        if item.get("epistemic_warnings"):
            lines.append(
                f"- epistemic warnings: {', '.join(item['epistemic_warnings'])}"
            )
        if item.get("connected_to"):
            lines.append(f"- graph seed: {item['connected_to']}")
        if item.get("source_pages"):
            lines.append(f"- source pages: {', '.join(item['source_pages'])}")
        if item.get("source_files"):
            lines.append(f"- source files: {', '.join(item['source_files'])}")
        redacted = item.get("redacted_source_pages", 0) + item.get(
            "redacted_source_files", 0
        )
        if redacted:
            lines.append(f"- local/private provenance omitted: {redacted}")
        sec = item.get("section") or "Relevant excerpt"
        suffix = " (trimmed)" if item.get("truncated") else ""
        lines.append(f"- excerpt section: {sec}{suffix}")
        lines.append("")
        lines.extend(
            f"> {ln}" if ln else ">" for ln in str(item["excerpt"]).splitlines()
        )
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def build_l2_pack(
    root: str | Path,
    query: str,
    *,
    top: int = 6,
    graph: bool = True,
    max_chars: int = 12000,
    max_source_chars: int = 2400,
    as_json: bool = False,
    submodular: bool = True,
) -> str:
    root_path = resolve_root(root)
    catalog, state = load_catalog(root_path)
    pack = build_context_pack(
        root_path,
        catalog,
        query,
        top=top,
        max_chars=max_chars,
        max_source_chars=max_source_chars,
        use_graph=graph,
        submodular=submodular,
    )
    pack["catalog"] = state
    if as_json:
        return json.dumps(pack, ensure_ascii=False, indent=2) + "\n"
    return format_l2_markdown(pack)


def build_l3_page_pack(root: str | Path, page_query: str) -> str:
    root_path = resolve_root(root)
    catalog, _ = load_catalog(root_path)
    sym = build_symbol_table(catalog.get("pages", []))
    pid, cands = resolve_symbol(sym, page_query)
    if not pid:
        if len(cands) > 1:
            raise ValueError(
                f"Ambiguous page reference '{page_query}': {', '.join(cands)}"
            )
        raise ValueError(f"Page not found in catalog: {page_query}")
    by_id = {p["id"]: p for p in catalog.get("pages", [])}
    page_path = resolve_public_wiki_path(root_path, by_id[pid].get("path"))
    if page_path is None:
        raise ValueError(f"Page path is outside the public wiki: {page_query}")
    return read_text(page_path)
