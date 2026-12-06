"""Stage 1B: Merkle Dependency DAG & Incremental Dirty-Propagation Compiler.

Compiles public `wiki/` Markdown sources into Normalized Compact Catalog v3:
  - Symbol-table link resolution (canonical ID, stem, title, aliases) with
    explicit ambiguity & broken-target tracking
  - Cycle-safe Tarjan SCC Epistemic Merkle DAG (`merkle_sha256`) over upstream
    `raw/` files, `source_pages`, and typed semantic dependencies
  - Incremental recompilation (`compile_wiki(..., incremental=True)`) that re-parses
    only content-drifted files while updating global graph topology and Merkle hashes
  - Transitive dirty-propagation wavefront planner (`plan_incremental_rebuild`)
    computing exact topological blast radius when raw sources or concepts change.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .ir import (
    PageIR,
    SectionSpan,
    ClaimRecord,
    canonical_page_id,
    iter_public_wiki_pages,
    parse_iso_date,
    parse_page_ir,
    read_text_with_digest,
    resolve_public_wiki_path,
    resolve_root,
)

CATALOG_SCHEMA_VERSION = 3
UPSTREAM_RELATIONS: frozenset[str] = frozenset(
    {"depends-on", "derived-from", "extends", "supports", "compares"}
)


@dataclass
class CompileReport:
    root: str
    schema_version: int
    page_count: int
    claim_count: int
    typed_edge_count: int
    resolved_edge_count: int
    reused_cached_pages: int
    reparsed_pages: int
    elapsed_ms: float
    corpus_sha256: str
    catalog_bytes: int = 0


@dataclass
class RebuildPlan:
    status: str  # "clean" | "dirty"
    added_pages: list[str] = field(default_factory=list)
    removed_pages: list[str] = field(default_factory=list)
    modified_pages: list[str] = field(default_factory=list)
    modified_raw_files: list[str] = field(default_factory=list)
    transitively_dirty_pages: list[str] = field(default_factory=list)
    temporal_drift_pages: list[dict[str, Any]] = field(default_factory=list)
    wavefronts: list[list[str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "added_pages": self.added_pages,
            "removed_pages": self.removed_pages,
            "modified_pages": self.modified_pages,
            "modified_raw_files": self.modified_raw_files,
            "transitively_dirty_pages": self.transitively_dirty_pages,
            "temporal_drift_pages": self.temporal_drift_pages,
            "wavefronts": self.wavefronts,
            "total_affected": len(
                set(self.added_pages)
                | set(self.modified_pages)
                | set(self.transitively_dirty_pages)
            ),
        }


def compute_corpus_digest(entries: list[tuple[str, str, str]]) -> str:
    """Deterministic Merkle root over sorted `(page_id, rel_path, content_sha256)`."""
    h = hashlib.sha256()
    for page_id, rel_path, sha in sorted(entries):
        h.update(f"{page_id}\t{rel_path}\t{sha}\n".encode("utf-8"))
    return h.hexdigest()


def build_symbol_table(pages: list[dict[str, Any]]) -> dict[str, dict[str, list[str]]]:
    """Build tiered lookup tables matching Obsidian/Quartz shortest-path resolution:
      Tier 1 (`id`): canonical path ID (`concepts/llm-wiki`)
      Tier 2 (`stem`): filename stem (`llm-wiki`)
      Tier 3 (`label`): aliases and titles
    """
    by_id: dict[str, list[str]] = defaultdict(list)
    by_stem: dict[str, list[str]] = defaultdict(list)
    by_label: dict[str, list[str]] = defaultdict(list)

    for page in pages:
        pid = page["id"]
        for k in (pid, pid.casefold()):
            if k and pid not in by_id[k]:
                by_id[k].append(pid)

        stem = str(page.get("legacy_id", "")).strip()
        for k in (stem, stem.casefold()):
            if k and pid not in by_stem[k]:
                by_stem[k].append(pid)

        title = str(page.get("title", "")).strip()
        labels = [title, title.casefold()]
        for alias in page.get("aliases", []):
            if isinstance(alias, str) and alias.strip():
                labels.extend([alias.strip(), alias.strip().casefold()])
        for k in labels:
            if k and pid not in by_label[k]:
                by_label[k].append(pid)

    return {"id": by_id, "stem": by_stem, "label": by_label}


def resolve_symbol(
    symbol_table: dict[str, Any],
    raw_target: str,
) -> tuple[str | None, list[str]]:
    """Resolve a wikilink target via tiered Obsidian/Quartz resolution.

    Returns `(resolved_id, candidates)`.
    """
    clean = raw_target.split("|", 1)[0].split("#", 1)[0].strip().strip("/")
    if clean.endswith(".md"):
        clean = clean[:-3]
    if clean.startswith("wiki/"):
        clean = clean[5:]
    if not clean:
        return None, []

    for tier in ("id", "stem", "label"):
        table = symbol_table.get(tier, {})
        for probe in (clean, clean.casefold()):
            matches = table.get(probe, [])
            if len(matches) == 1:
                return matches[0], matches
            if len(matches) > 1:
                return None, sorted(matches)
    return None, []


def _hash_safe_raw_file(root: Path, rel_raw: str) -> str | None:
    norm = rel_raw.replace("\\", "/").strip()
    if not norm or norm.startswith(("/", "~")) or ".." in norm.split("/"):
        return None
    if "private-" in norm.casefold() or "wiki-private" in norm.casefold():
        return None
    try:
        candidate = (root / norm).resolve(strict=True)
        candidate.relative_to(root.resolve())
        if candidate.is_file() and candidate.stat().st_size <= 25 * 1024 * 1024:
            return hashlib.sha256(candidate.read_bytes()).hexdigest()
    except (OSError, RuntimeError, ValueError):
        return None
    return None


def compute_merkle_dag_hashes(
    pages: list[dict[str, Any]],
    raw_digests: dict[str, str],
) -> dict[str, str]:
    """Compute cycle-safe transitive Merkle hashes using Tarjan's SCC condensation."""
    by_id = {p["id"]: p for p in pages}
    deps: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for p in pages:
        pid = p["id"]
        seen_edges: set[tuple[str, str]] = set()
        for sp in p.get("resolved_source_pages", []):
            if sp in by_id and sp != pid and ("source_page", sp) not in seen_edges:
                deps[pid].append(("source_page", sp))
                seen_edges.add(("source_page", sp))
        for tl in p.get("typed_links", []):
            rel = tl.get("relation", "")
            resolved = tl.get("resolved_target")
            if (
                rel in UPSTREAM_RELATIONS
                and isinstance(resolved, str)
                and resolved in by_id
                and resolved != pid
                and (rel, resolved) not in seen_edges
            ):
                deps[pid].append((rel, resolved))
                seen_edges.add((rel, resolved))
        deps[pid].sort()

    # Tarjan's Strongly Connected Components
    index_counter = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(node: str) -> None:
        nonlocal index_counter
        indices[node] = index_counter
        lowlink[node] = index_counter
        index_counter += 1
        stack.append(node)
        on_stack.add(node)

        for _rel, target in deps.get(node, []):
            if target not in indices:
                strongconnect(target)
                lowlink[node] = min(lowlink[node], lowlink[target])
            elif target in on_stack:
                lowlink[node] = min(lowlink[node], indices[target])

        if lowlink[node] == indices[node]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == node:
                    break
            comp.sort()
            sccs.append(comp)

    for pid in sorted(by_id):
        if pid not in indices:
            strongconnect(pid)

    # Tarjan emits SCCs in reverse topological order (dependencies first!)
    merkle: dict[str, str] = {}
    for comp in sccs:
        comp_set = set(comp)
        comp_seed = hashlib.sha256()
        for pid in comp:
            p = by_id[pid]
            comp_seed.update(f"SELF:{pid}:{p['content_sha256']}\n".encode("utf-8"))
            for sf in sorted(p.get("source_files", [])):
                if sf in raw_digests:
                    comp_seed.update(f"RAW:{sf}:{raw_digests[sf]}\n".encode("utf-8"))
            for rel, target in deps.get(pid, []):
                if target in comp_set:
                    comp_seed.update(f"CYCLE:{rel}:{target}\n".encode("utf-8"))
                else:
                    comp_seed.update(
                        f"DEP:{rel}:{target}:{merkle[target]}\n".encode("utf-8")
                    )
        scc_digest = comp_seed.hexdigest()
        for pid in comp:
            if len(comp) == 1:
                merkle[pid] = scc_digest
            else:
                merkle[pid] = hashlib.sha256(
                    f"{pid}:{scc_digest}".encode("utf-8")
                ).hexdigest()
    return merkle


def compile_wiki(
    root: str | Path = ".",
    *,
    existing_catalog: dict[str, Any] | None = None,
    incremental: bool = True,
) -> tuple[dict[str, Any], CompileReport]:
    """Compile the public `wiki/` corpus into a Normalized Compact Catalog v3."""
    t0 = time.perf_counter()
    root_path = resolve_root(root)

    cached_by_path: dict[str, dict[str, Any]] = {}
    if (
        incremental
        and isinstance(existing_catalog, dict)
        and existing_catalog.get("schema_version") == CATALOG_SCHEMA_VERSION
        and isinstance(existing_catalog.get("pages"), list)
    ):
        for item in existing_catalog["pages"]:
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                cached_by_path[item["path"]] = item

    page_dicts: list[dict[str, Any]] = []
    corpus_entries: list[tuple[str, str, str]] = []
    reused_count = 0
    reparsed_count = 0

    for md_path in sorted(iter_public_wiki_pages(root_path)):
        rel_path = md_path.relative_to(root_path).as_posix()
        text, sha = read_text_with_digest(md_path)
        pid = canonical_page_id(root_path, md_path)
        corpus_entries.append((pid, rel_path, sha))

        cached = cached_by_path.get(rel_path)
        if (
            cached is not None
            and cached.get("id") == pid
            and cached.get("content_sha256") == sha
            and isinstance(cached.get("field_terms"), dict)
        ):
            cloned = dict(cached)
            cloned["resolved_links"] = []
            cloned["backlinks"] = []
            if "typed_links" in cloned:
                cloned["typed_links"] = [dict(tl) for tl in cloned["typed_links"]]
            page_dicts.append(cloned)
            reused_count += 1
        else:
            ir: PageIR = parse_page_ir(
                root_path, md_path, text=text, content_sha256=sha
            )
            page_dicts.append(ir.to_catalog_dict())
            reparsed_count += 1

    page_dicts.sort(key=lambda p: p["id"])
    symbol_table = build_symbol_table(page_dicts)

    backlinks_map: dict[str, set[str]] = defaultdict(set)
    raw_digests: dict[str, str] = {}
    resolved_edge_count = 0
    typed_edge_count = 0
    claim_count = 0

    for p in page_dicts:
        pid = p["id"]
        claim_count += len(p.get("claims", []))
        resolved: list[str] = []
        seen_resolved: set[str] = set()
        for raw_link in p.get("links", []):
            target_id, _cands = resolve_symbol(symbol_table, raw_link)
            if target_id and target_id != pid and target_id not in seen_resolved:
                resolved.append(target_id)
                seen_resolved.add(target_id)
                backlinks_map[target_id].add(pid)
                resolved_edge_count += 1
        p["resolved_links"] = resolved

        resolved_sources: list[str] = []
        for sp in p.get("source_pages", []):
            sp_id, _ = resolve_symbol(symbol_table, sp)
            if sp_id and sp_id not in resolved_sources:
                resolved_sources.append(sp_id)
                if sp_id != pid:
                    backlinks_map[sp_id].add(pid)
        if resolved_sources:
            p["resolved_source_pages"] = resolved_sources

        if p.get("typed_links"):
            enriched_typed: list[dict[str, Any]] = []
            for tl in p["typed_links"]:
                t_id, _ = resolve_symbol(symbol_table, str(tl.get("target", "")))
                entry = {
                    "relation": tl["relation"],
                    "target": tl["target"],
                }
                if t_id:
                    entry["resolved_target"] = t_id
                    if t_id != pid:
                        backlinks_map[t_id].add(pid)
                enriched_typed.append(entry)
                typed_edge_count += 1
            p["typed_links"] = enriched_typed

        for sf in p.get("source_files", []):
            if isinstance(sf, str) and sf not in raw_digests:
                digest = _hash_safe_raw_file(root_path, sf)
                if digest:
                    raw_digests[sf] = digest

    for p in page_dicts:
        p["backlinks"] = sorted(backlinks_map.get(p["id"], set()))

    merkle_hashes = compute_merkle_dag_hashes(page_dicts, raw_digests)
    for p in page_dicts:
        p["merkle_sha256"] = merkle_hashes.get(p["id"], p["content_sha256"])

    corpus_sha = compute_corpus_digest(corpus_entries)
    pages_sha = hashlib.sha256(
        json.dumps(page_dicts, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    section_counts: dict[str, int] = defaultdict(int)
    for p in page_dicts:
        section_counts[p.get("type", "overview")] += 1

    catalog: dict[str, Any] = {
        "engine": "aletheia",
        "schema_version": CATALOG_SCHEMA_VERSION,
        "corpus_sha256": corpus_sha,
        "meta": {
            "schema_version": CATALOG_SCHEMA_VERSION,
            "corpus_sha256": corpus_sha,
            "pages_sha256": pages_sha,
            "page_count": len(page_dicts),
        },
        "page_count": len(page_dicts),
        "claim_count": claim_count,
        "typed_edge_count": typed_edge_count,
        "resolved_edge_count": resolved_edge_count,
        "section_counts": dict(sorted(section_counts.items())),
        "raw_digests": dict(sorted(raw_digests.items())),
        "pages": page_dicts,
    }

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    report = CompileReport(
        root=str(root_path),
        schema_version=CATALOG_SCHEMA_VERSION,
        page_count=len(page_dicts),
        claim_count=claim_count,
        typed_edge_count=typed_edge_count,
        resolved_edge_count=resolved_edge_count,
        reused_cached_pages=reused_count,
        reparsed_pages=reparsed_count,
        elapsed_ms=elapsed_ms,
        corpus_sha256=corpus_sha,
    )
    return catalog, report


def catalog_freshness(root: str | Path = ".") -> tuple[str, dict[str, Any] | None]:
    """Validate on-disk `wiki/catalog.json` against live `wiki/` Markdown digests.

    Returns `(status, catalog_or_none)` where status is one of:
      `"fresh"`, `"stale"`, `"missing"`, `"invalid"`.
    """
    root_path = resolve_root(root)
    catalog_path = root_path / "wiki" / "catalog.json"
    if not catalog_path.is_file():
        return "missing", None

    try:
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "invalid", None

    if not isinstance(raw, dict) or not isinstance(raw.get("pages"), list):
        return "invalid", None

    version = raw.get("schema_version")
    if version not in (2, CATALOG_SCHEMA_VERSION):
        return "invalid", None

    live_entries: list[tuple[str, str, str]] = []
    live_map: dict[str, tuple[str, str]] = {}
    for md_path in sorted(iter_public_wiki_pages(root_path)):
        rel = md_path.relative_to(root_path).as_posix()
        pid = canonical_page_id(root_path, md_path)
        _txt, sha = read_text_with_digest(md_path)
        live_entries.append((pid, rel, sha))
        live_map[pid] = (rel, sha)

    pages = raw["pages"]
    seen_ids: set[str] = set()
    for item in pages:
        if not isinstance(item, dict):
            return "invalid", None
        pid = item.get("id")
        rel = item.get("path")
        sha = item.get("content_sha256")
        if (
            not isinstance(pid, str)
            or not isinstance(rel, str)
            or not isinstance(sha, str)
            or pid in seen_ids
        ):
            return "invalid", None
        if resolve_public_wiki_path(root_path, rel) is None:
            return "invalid", None
        seen_ids.add(pid)

    if version == CATALOG_SCHEMA_VERSION:
        meta = raw.get("meta")
        if not isinstance(meta, dict) or not isinstance(meta.get("pages_sha256"), str):
            return "invalid", None
        actual_pages_sha = hashlib.sha256(
            json.dumps(pages, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if actual_pages_sha != meta["pages_sha256"]:
            return "invalid", None

    if len(pages) != len(live_map):
        return "stale", raw

    for item in pages:
        expected = live_map.get(item["id"])
        if expected is None or expected != (item["path"], item["content_sha256"]):
            return "stale", raw

    if version == CATALOG_SCHEMA_VERSION:
        if raw.get("corpus_sha256") != compute_corpus_digest(live_entries):
            return "stale", raw
    else:
        return "stale", raw

    return "fresh", raw


def load_catalog(root: str | Path = ".") -> tuple[dict[str, Any], str]:
    """Return `(catalog, state)` rebuilding read-only in memory if stale/missing/invalid."""
    status, existing = catalog_freshness(root)
    if status == "fresh" and existing is not None:
        return existing, "catalog.json:fresh"
    rebuilt, _report = compile_wiki(
        root,
        existing_catalog=existing if status == "stale" else None,
        incremental=(status == "stale"),
    )
    label = "invalid-catalog" if status == "invalid" else status
    return rebuilt, f"in-memory:{label}"


def write_catalog(root: str | Path = ".", *, incremental: bool = True) -> CompileReport:
    """Compile and atomically write `wiki/catalog.json`."""
    root_path = resolve_root(root)
    _status, existing = catalog_freshness(root_path)
    catalog, report = compile_wiki(
        root_path, existing_catalog=existing, incremental=incremental
    )
    payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":")) + "\n"
    catalog_path = root_path / "wiki" / "catalog.json"
    tmp_path = catalog_path.with_suffix(".json.tmp")
    tmp_path.write_text(payload, encoding="utf-8")
    tmp_path.replace(catalog_path)
    report.catalog_bytes = len(payload.encode("utf-8"))
    return report


def plan_incremental_rebuild(
    root: str | Path = ".",
    *,
    drift_lag_days: int = 30,
) -> RebuildPlan:
    """Compute dirty files and transitive downstream rebuild wavefronts."""
    root_path = resolve_root(root)
    status, baseline = catalog_freshness(root_path)
    live_catalog, _ = compile_wiki(
        root_path, existing_catalog=baseline, incremental=False
    )

    old_pages = (
        {p["id"]: p for p in baseline.get("pages", []) if isinstance(p, dict) and "id" in p}
        if isinstance(baseline, dict)
        else {}
    )
    new_pages = {p["id"]: p for p in live_catalog["pages"]}

    added = sorted(set(new_pages) - set(old_pages))
    removed = sorted(set(old_pages) - set(new_pages))
    modified = sorted(
        pid
        for pid in (set(new_pages) & set(old_pages))
        if new_pages[pid].get("content_sha256") != old_pages[pid].get("content_sha256")
    )

    old_raw = baseline.get("raw_digests", {}) if isinstance(baseline, dict) else {}
    new_raw = live_catalog.get("raw_digests", {})
    modified_raw = sorted(
        rf for rf, digest in new_raw.items() if old_raw.get(rf) and old_raw.get(rf) != digest
    )

    # Reverse epistemic dependency graph: upstream -> [downstream dependents]
    dependents: dict[str, set[str]] = defaultdict(set)
    for pid, p in new_pages.items():
        for sp in p.get("resolved_source_pages", []):
            if sp != pid:
                dependents[sp].add(pid)
        for tl in p.get("typed_links", []):
            rel = tl.get("relation", "")
            target = tl.get("resolved_target")
            if rel in UPSTREAM_RELATIONS and isinstance(target, str) and target != pid:
                dependents[target].add(pid)

    # Also detect temporal drift: downstream page updated significantly earlier than its source_pages
    temporal_drift: list[dict[str, Any]] = []
    drift_ids: set[str] = set()
    for pid, p in new_pages.items():
        if p.get("type") not in {"analysis", "comparison", "synthesis", "concept", "topic", "query"}:
            continue
        p_date = parse_iso_date(p.get("last_confirmed") or p.get("updated") or p.get("created"))
        if p_date is None:
            continue
        for sp in p.get("resolved_source_pages", []):
            sp_page = new_pages.get(sp)
            if not sp_page:
                continue
            sp_date = parse_iso_date(sp_page.get("updated") or sp_page.get("created"))
            if sp_date and (sp_date - p_date).days > drift_lag_days:
                temporal_drift.append(
                    {
                        "page": pid,
                        "upstream": sp,
                        "page_date": p_date.isoformat(),
                        "upstream_date": sp_date.isoformat(),
                        "lag_days": (sp_date - p_date).days,
                    }
                )
                drift_ids.add(pid)

    # BFS wavefront propagation from modified + added + raw-affected seeds
    raw_affected = {
        pid
        for pid, p in new_pages.items()
        if any(sf in modified_raw for sf in p.get("source_files", []))
    }
    direct_seeds = set(modified) | set(added) | raw_affected
    visited = set(direct_seeds)
    wavefronts: list[list[str]] = []
    if direct_seeds:
        wavefronts.append(sorted(direct_seeds))
    frontier = set(direct_seeds)
    transitively_dirty: set[str] = set()

    while frontier:
        next_wave: set[str] = set()
        for node in frontier:
            for dep in dependents.get(node, set()):
                if dep not in visited:
                    visited.add(dep)
                    next_wave.add(dep)
                    transitively_dirty.add(dep)
        if next_wave:
            wavefronts.append(sorted(next_wave))
        frontier = next_wave

    # Also catch any Merkle hash difference vs old catalog
    for pid in set(new_pages) & set(old_pages):
        if (
            pid not in direct_seeds
            and old_pages[pid].get("merkle_sha256")
            and new_pages[pid].get("merkle_sha256") != old_pages[pid].get("merkle_sha256")
        ):
            transitively_dirty.add(pid)

    is_dirty = bool(
        status != "fresh"
        or added
        or removed
        or modified
        or modified_raw
        or transitively_dirty
        or temporal_drift
    )
    return RebuildPlan(
        status="dirty" if is_dirty else "clean",
        added_pages=added,
        removed_pages=removed,
        modified_pages=modified,
        modified_raw_files=modified_raw,
        transitively_dirty_pages=sorted(transitively_dirty),
        temporal_drift_pages=temporal_drift,
        wavefronts=wavefronts,
    )
