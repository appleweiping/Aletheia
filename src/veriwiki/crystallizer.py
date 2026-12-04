"""Crystallization & Self-Healing Engine for VeriWiki.

Promotes verified answers, syntheses, and comparisons into durable `wiki/` pages,
automatically runs privacy-scrub preflight, updates `wiki/index.md` and
`wiki/log.md`, triggers incremental Merkle recompilation, and provides
non-destructive self-healing (`heal_wiki`).
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

from .compiler import catalog_freshness, load_catalog, write_catalog
from .config import STRUCTURAL_HUB_STEMS
from .ir import (
    FRONTMATTER_RE,
    infer_type_from_path,
    iter_public_wiki_pages,
    parse_frontmatter,
    read_text,
    resolve_root,
)
from .verifier import DEBATABLE_TYPES, scrub_text, verify_wiki

DEBATABLE_DEFAULT = DEBATABLE_TYPES

TYPE_TO_SUBDIR: dict[str, tuple[str, str]] = {
    "query": ("queries", "query"),
    "analysis": ("analyses", "analysis"),
    "comparison": ("comparisons", "comparison"),
    "concept": ("concepts", "concept"),
    "topic": ("topics", "topic"),
    "entity": ("entities", "entity"),
    "source": ("sources", "source"),
    "synthesis": ("synthesis", "synthesis"),
    "synthesis-session": ("synthesis/sessions", "synthesis"),
    "timeline": ("timelines", "timeline"),
}

DATED_TYPES: frozenset[str] = frozenset(
    {"query", "analysis", "synthesis-session", "source"}
)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9\u3400-\u9fff]+", "-", title.casefold()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug[:80] or "untitled"


def crystallize_page(
    root: str | Path,
    *,
    title: str,
    body: str,
    page_type: str = "query",
    tags: list[str] | None = None,
    sources: list[str] | None = None,
    confidence: str = "INFERRED",
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Crystallize a reusable output into a routed, indexed, verified `wiki/` page."""
    root_path = resolve_root(root)
    if page_type not in TYPE_TO_SUBDIR:
        raise ValueError(
            f"Unsupported type '{page_type}'. Choose from: {', '.join(sorted(TYPE_TO_SUBDIR))}"
        )
    if not title.strip():
        raise ValueError("title must not be empty")
    if not body.strip():
        raise ValueError("body must not be empty")

    # Privacy preflight gate
    _redacted, findings = scrub_text(body)
    if findings:
        raise ValueError(
            f"Privacy scrub blocked crystallization ({len(findings)} finding(s), e.g. {findings[0]['kind']} at line {findings[0]['line']}). Run `veriwiki scrub` first."
        )

    subdir, canonical_type = TYPE_TO_SUBDIR[page_type]
    today_str = dt.date.today().isoformat()
    base_slug = slugify(title)
    if page_type in DATED_TYPES and not re.match(r"^\d{4}-\d{2}-\d{2}-", base_slug):
        filename = f"{today_str}-{base_slug}.md"
    else:
        filename = f"{base_slug}.md"

    target_path = (root_path / "wiki" / subdir / filename).resolve()
    wiki_root = (root_path / "wiki").resolve()
    target_path.relative_to(wiki_root)

    if target_path.exists() and not force:
        raise FileExistsError(
            f"Target page already exists: {target_path.relative_to(root_path)} (pass --force to overwrite)"
        )

    clean_tags = [t.strip() for t in (tags or [canonical_type]) if t.strip()]
    clean_sources = [s.strip() for s in (sources or []) if s.strip()]

    fm_lines = [
        "---",
        f'title: "{title.strip()}"',
        f"type: {canonical_type}",
        "status: active",
        f"created: {today_str}",
        f"updated: {today_str}",
        f"confidence: {confidence.upper()}",
        "tags:",
    ]
    fm_lines.extend(f"  - {t}" for t in clean_tags)
    if clean_sources:
        fm_lines.append("source_pages:")
        fm_lines.extend(f"  - {s}" for s in clean_sources)
    fm_lines.extend(["---", ""])

    stripped_body = body.strip()
    if not stripped_body.startswith("# "):
        stripped_body = f"# {title.strip()}\n\n{stripped_body}"
    if canonical_type in DEBATABLE_DEFAULT and "counterpoint" not in stripped_body.casefold():
        stripped_body += (
            "\n\n## Counterpoints and Gaps\n\n"
            "- AMBIGUOUS: Boundary conditions and external generalizations require continued empirical verification.\n"
        )
    if clean_sources and "[[" not in stripped_body:
        links_block = "\n".join(f"- [[{s}]]" for s in clean_sources)
        stripped_body += f"\n\n## Sources\n\n{links_block}\n"

    full_markdown = "\n".join(fm_lines) + stripped_body + "\n"
    rel_path = target_path.relative_to(root_path).as_posix()
    page_id = target_path.relative_to(wiki_root).with_suffix("").as_posix()

    if dry_run:
        return {
            "dry_run": True,
            "id": page_id,
            "path": rel_path,
            "type": canonical_type,
            "chars": len(full_markdown),
        }

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(full_markdown, encoding="utf-8")

    # Register in wiki/index.md if absent
    index_path = root_path / "wiki" / "index.md"
    if index_path.is_file():
        idx_text = read_text(index_path)
        stem = target_path.stem
        if f"[[{stem}]]" not in idx_text and f"[[{page_id}]]" not in idx_text:
            entry = f"- [[{page_id}|{title.strip()}]] — {canonical_type} ({today_str})\n"
            idx_text = idx_text.rstrip() + "\n" + entry
            index_path.write_text(idx_text, encoding="utf-8")

    # Append to wiki/log.md
    log_path = root_path / "wiki" / "log.md"
    if log_path.is_file():
        now_stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        log_entry = (
            f"\n## [{now_stamp}] {canonical_type} | crystallize: {title.strip()}\n\n"
            f"- Created `{rel_path}` (`[[{page_id}]]`).\n"
        )
        log_path.write_text(read_text(log_path).rstrip() + "\n" + log_entry, encoding="utf-8")

    compile_rep = write_catalog(root_path, incremental=True)
    return {
        "dry_run": False,
        "id": page_id,
        "path": rel_path,
        "type": canonical_type,
        "catalog_pages": compile_rep.page_count,
    }


def quality_score(page: dict[str, Any]) -> float:
    """Compute 0..1 structural + epistemic quality score for a compiled page."""
    score = 0.0
    if page.get("title"):
        score += 0.10
    if page.get("type"):
        score += 0.08
    wc = int(page.get("word_count", 0))
    if wc >= 80:
        score += 0.16
    elif wc >= 25:
        score += 0.08
    if page.get("source_pages") or page.get("source_files"):
        score += 0.18
    if page.get("resolved_links"):
        score += 0.12
    if page.get("backlinks"):
        score += 0.14
    if page.get("claims") or page.get("confidence") is not None:
        score += 0.06
    debatable = page.get("type") in DEBATABLE_DEFAULT
    if not debatable or page.get("has_counterpoints"):
        score += 0.16
    return round(min(1.0, score), 3)


def build_health_report(root: str | Path = ".") -> dict[str, Any]:
    """Comprehensive structural + epistemic health summary."""
    root_path = resolve_root(root)
    cat_status, _ = catalog_freshness(root_path)
    catalog, _ = load_catalog(root_path)
    ver = verify_wiki(root_path, require_fresh_catalog=False)
    pages = catalog.get("pages", [])

    scores = [quality_score(p) for p in pages if p.get("legacy_id") not in STRUCTURAL_HUB_STEMS]
    avg_q = round(sum(scores) / len(scores), 3) if scores else 1.0

    missing_title = 0
    missing_type = 0
    missing_created = 0
    empty_pages = 0
    for md_path in sorted(iter_public_wiki_pages(root_path)):
        txt = read_text(md_path)
        fm = parse_frontmatter(txt)
        if not fm.get("title"):
            missing_title += 1
        if not fm.get("type"):
            missing_type += 1
        if not fm.get("created") and md_path.stem not in STRUCTURAL_HUB_STEMS:
            missing_created += 1
        if not txt.strip():
            empty_pages += 1

    large_pages = sorted(
        (
            {"path": p["path"], "words": p.get("word_count", 0)}
            for p in pages
            if p.get("word_count", 0) >= 4000
        ),
        key=lambda x: -x["words"],
    )[:10]

    return {
        "total_pages": len(pages),
        "catalog_status": cat_status,
        "schema_version": catalog.get("schema_version", 3),
        "claim_count": catalog.get("claim_count", 0),
        "typed_edge_count": catalog.get("typed_edge_count", 0),
        "mean_quality_score": avg_q,
        "section_counts": catalog.get("section_counts", {}),
        "lint_issues": {
            "broken_links": len(ver.broken_links),
            "ambiguous_links": len(ver.ambiguous_links),
            "orphan_pages": len(ver.orphan_pages),
            "missing_from_index": len(ver.missing_from_index),
            "missing_counterpoints": len(ver.missing_counterpoints),
            "missing_attribution": len(ver.missing_attribution),
            "private_leaks": len(ver.private_leaks),
            "epistemic_tensions": len(ver.epistemic_tensions),
            "supersession_anomalies": len(ver.supersession_anomalies),
        },
        "metadata_quality": {
            "missing_title": missing_title,
            "missing_type": missing_type,
            "missing_created": missing_created,
            "empty_pages": empty_pages,
        },
        "large_pages": large_pages,
    }


def heal_wiki(root: str | Path = ".", *, dry_run: bool = False) -> dict[str, Any]:
    """Non-destructive self-healing: repair missing frontmatter & rebuild stale catalog."""
    root_path = resolve_root(root)
    today_str = dt.date.today().isoformat()
    repaired_files: list[str] = []

    for md_path in sorted(iter_public_wiki_pages(root_path)):
        if md_path.stem in {"index", "log"}:
            continue
        txt = read_text(md_path)
        fm = parse_frontmatter(txt)
        inferred_type = infer_type_from_path(md_path)
        need_patch = not fm or not fm.get("title") or not fm.get("type")
        if not need_patch:
            continue

        repaired_files.append(md_path.relative_to(root_path).as_posix())
        if dry_run:
            continue

        if not FRONTMATTER_RE.match(txt.lstrip("\ufeff")):
            h_match = re.search(r"^#\s+(.+?)\s*$", txt, re.MULTILINE)
            title = h_match.group(1).strip() if h_match else md_path.stem
            header = (
                f"---\ntitle: \"{title}\"\ntype: {inferred_type}\n"
                f"status: active\ncreated: {today_str}\nupdated: {today_str}\n---\n\n"
            )
            md_path.write_text(header + txt.lstrip("\ufeff"), encoding="utf-8")

    cat_status, _ = catalog_freshness(root_path)
    rebuilt_catalog = False
    if cat_status != "fresh" or repaired_files:
        rebuilt_catalog = True
        if not dry_run:
            write_catalog(root_path, incremental=True)

    return {
        "dry_run": dry_run,
        "repaired_frontmatter_files": repaired_files,
        "catalog_was": cat_status,
        "rebuilt_catalog": rebuilt_catalog,
    }
