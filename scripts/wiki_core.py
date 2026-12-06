#!/usr/bin/env python3
"""Compatibility adapter exposing Aletheia core APIs under legacy `wiki_core` names."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from aletheia.cli import build_status_dict as build_status  # noqa: E402
from aletheia.compiler import (  # noqa: E402
    CATALOG_SCHEMA_VERSION,
    catalog_freshness as _vw_catalog_freshness,
    compile_wiki,
    load_catalog,
)
from aletheia.crystallizer import quality_score  # noqa: E402
from aletheia.ir import (  # noqa: E402
    PageIR as PageRecord,
    body_without_frontmatter as _vw_body_no_fm,
    canonical_page_id,
    infer_type_from_path,
    iter_public_wiki_pages as wiki_pages,
    parse_frontmatter,
    parse_page_ir as parse_page,
    read_text,
    resolve_public_wiki_path,
    resolve_root,
    sanitize_public_provenance as _public_provenance,
    tokenize,
)
from aletheia.packager import (  # noqa: E402
    build_context_pack,
    recent_log_headings,
    search_bm25f as search_catalog,
    search_hybrid_graph as search_catalog_graph,
    select_best_section as relevant_excerpt,
)
from aletheia.verifier import (  # noqa: E402
    belief_retention_audit as lifecycle_audit,
    build_typed_graph as build_link_graph,
    compute_corroborated_retention,
    graph_neighbors,
    graph_shortest_path as graph_path,
    graph_stats,
    verify_wiki,
)


def body_without_frontmatter(text: str) -> str:
    body, _ = _vw_body_no_fm(text)
    return body


def build_catalog(root: str | Path = ".") -> dict[str, Any]:
    cat, _ = compile_wiki(root, incremental=False)
    return cat


def catalog_freshness(root: str | Path = ".") -> str:
    state, _ = _vw_catalog_freshness(root)
    return state


def load_catalog_if_fresh(root: str | Path = ".") -> tuple[dict[str, Any] | None, str]:
    state, cat = _vw_catalog_freshness(root)
    return (cat if state == "fresh" else None), state


def lint_wiki(root: str | Path = ".", *, strict_catalog: bool = False) -> dict[str, Any]:
    rep = verify_wiki(root, require_fresh_catalog=strict_catalog)
    return rep.to_legacy_lint_dict(strict_catalog=strict_catalog)


def build_evidence_pack(
    root: str | Path,
    catalog: dict[str, Any],
    query: str,
    top: int = 6,
    max_chars: int = 12000,
    max_source_chars: int = 2400,
    use_graph: bool = False,
) -> dict[str, Any]:
    return build_context_pack(
        root,
        catalog,
        query,
        top=top,
        max_chars=max_chars,
        max_source_chars=max_source_chars,
        use_graph=use_graph,
        submodular=True,
    )


def resolve_page(catalog: dict[str, Any], page_id: str) -> dict[str, Any] | None:
    from aletheia.compiler import build_symbol_table, resolve_symbol

    pages = catalog.get("pages", [])
    sym = build_symbol_table(pages)
    pid, _ = resolve_symbol(sym, page_id)
    if not pid:
        return None
    for p in pages:
        if p.get("id") == pid:
            return p
    return None


def retention_score(
    page_type: str,
    last_reinforced: dt.date | None,
    today: dt.date | None = None,
    confidence: float | None = None,
) -> float | None:
    if last_reinforced is None:
        return None
    today = today or dt.date.today()
    age = max(0, (today - last_reinforced).days)
    score, _ = compute_corroborated_retention(
        page_type, age, confidence=confidence
    )
    return score
