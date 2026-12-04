"""Portable Obsidian Vault & Canvas Adapter for VeriWiki."""
from __future__ import annotations

import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .compiler import build_symbol_table, load_catalog, resolve_symbol
from .ir import iter_public_wiki_pages, parse_frontmatter, read_text, resolve_root


def export_obsidian_vault(root: str | Path = ".") -> dict[str, Any]:
    """Generate clean, OS-independent Obsidian config, Bases, Canvas, and Dashboard."""
    root_path = resolve_root(root)
    catalog, _ = load_catalog(root_path)
    obs_dir = root_path / ".obsidian"
    obs_dir.mkdir(parents=True, exist_ok=True)

    written: list[str] = []

    def _write_json(path: Path, obj: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(path.relative_to(root_path).as_posix())

    _write_json(
        obs_dir / "app.json",
        {
            "alwaysUpdateLinks": True,
            "newFileLocation": "folder",
            "newFileFolderPath": "wiki/queries",
            "attachmentFolderPath": "raw/assets",
            "useMarkdownLinks": False,
            "showFrontmatter": True,
        },
    )
    _write_json(
        obs_dir / "core-plugins.json",
        [
            "file-explorer",
            "global-search",
            "switcher",
            "graph",
            "backlink",
            "canvas",
            "outgoing-link",
            "tag-pane",
            "properties",
            "page-preview",
            "daily-notes",
            "templates",
            "command-palette",
            "bookmarks",
            "outline",
            "word-count",
            "slides",
        ],
    )
    _write_json(
        obs_dir / "templates.json",
        {"folder": "wiki/_templates", "dateFormat": "YYYY-MM-DD", "timeFormat": "HH:mm"},
    )
    _write_json(
        obs_dir / "daily-notes.json",
        {
            "folder": "wiki/synthesis/sessions",
            "format": "YYYY-MM-DD",
            "template": "wiki/_templates/daily",
        },
    )
    _write_json(
        obs_dir / "bookmarks.json",
        {
            "items": [
                {"type": "file", "path": "wiki/home.md", "title": "VeriWiki Command Center"},
                {"type": "file", "path": "wiki/index.md", "title": "Master Catalog"},
                {"type": "file", "path": "wiki/concepts/veriwiki-architecture.md", "title": "VeriWiki Architecture"},
                {"type": "file", "path": "wiki/comparisons/agentic-knowledge-systems-2026.md", "title": "Agentic Knowledge Systems Comparison"},
                {"type": "file", "path": "wiki/canvases/veriwiki-architecture.canvas", "title": "Architecture Canvas"},
            ]
        },
    )
    _write_json(
        obs_dir / "graph.json",
        {
            "collapse-filter": False,
            "search": "-path:wiki/_templates",
            "showTags": False,
            "showAttachments": False,
            "hideUnresolved": False,
            "colorGroups": [
                {"query": "path:wiki/concepts", "color": {"a": 1, "rgb": 2654603}},
                {"query": "path:wiki/comparisons", "color": {"a": 1, "rgb": 12872485}},
                {"query": "path:wiki/analyses", "color": {"a": 1, "rgb": 7829454}},
                {"query": "path:wiki/entities", "color": {"a": 1, "rgb": 2986344}},
                {"query": "path:wiki/sources", "color": {"a": 1, "rgb": 9868950}},
            ],
        },
    )

    # Architecture Canvas
    canvas_path = root_path / "wiki" / "canvases" / "veriwiki-architecture.canvas"
    _write_json(
        canvas_path,
        {
            "nodes": [
                {"id": "n1", "type": "file", "file": "wiki/home.md", "x": -480, "y": -120, "width": 360, "height": 240},
                {"id": "n2", "type": "file", "file": "wiki/concepts/veriwiki-architecture.md", "x": -40, "y": -260, "width": 400, "height": 260},
                {"id": "n3", "type": "file", "file": "wiki/concepts/incremental-merkle-compilation.md", "x": 440, "y": -340, "width": 380, "height": 200},
                {"id": "n4", "type": "file", "file": "wiki/concepts/epistemic-contradiction-and-drift.md", "x": 440, "y": -90, "width": 380, "height": 200},
                {"id": "n5", "type": "file", "file": "wiki/concepts/submodular-context-packaging.md", "x": 440, "y": 160, "width": 380, "height": 200},
                {"id": "n6", "type": "file", "file": "wiki/comparisons/agentic-knowledge-systems-2026.md", "x": -40, "y": 80, "width": 400, "height": 240},
            ],
            "edges": [
                {"id": "e1", "fromNode": "n1", "fromSide": "right", "toNode": "n2", "toSide": "left", "label": "architecture"},
                {"id": "e2", "fromNode": "n2", "fromSide": "right", "toNode": "n3", "toSide": "left", "label": "Stage 1: Merkle IR"},
                {"id": "e3", "fromNode": "n2", "fromSide": "right", "toNode": "n4", "toSide": "left", "label": "Stage 2: Verifier"},
                {"id": "e4", "fromNode": "n2", "fromSide": "right", "toNode": "n5", "toSide": "left", "label": "Stage 3: Packager"},
                {"id": "e5", "fromNode": "n1", "fromSide": "right", "toNode": "n6", "toSide": "left", "label": "benchmarks"},
            ],
        },
    )

    # Obsidian Dashboard note inside wiki/
    sec = catalog.get("section_counts", {})
    dash_path = root_path / "wiki" / "obsidian-dashboard.md"
    dash_md = "\n".join(
        [
            "---",
            'title: "Obsidian Vault Dashboard"',
            "type: overview",
            "status: active",
            "created: 2026-06-19",
            "updated: 2026-12-03",
            "tags:",
            "  - obsidian",
            "  - dashboard",
            "---",
            "",
            "# Obsidian Vault Dashboard",
            "",
            "Local-first IDE entrypoint for browsing the compiled **VeriWiki** knowledge graph in Obsidian.",
            "",
            "## Corpus Telemetry",
            "",
            f"- Total compiled public pages: **{catalog.get('page_count', 0)}**",
            f"- Extracted structured claims: **{catalog.get('claim_count', 0)}**",
            f"- Resolved wikilink edges: **{catalog.get('resolved_edge_count', 0)}**",
            f"- Typed epistemic relations: **{catalog.get('typed_edge_count', 0)}**",
            f"- Concepts (`{sec.get('concept', 0)}`), Entities (`{sec.get('entity', 0)}`), Analyses (`{sec.get('analysis', 0)}`), Comparisons (`{sec.get('comparison', 0)}`), Queries (`{sec.get('query', 0)}`), Sources (`{sec.get('source', 0)}`)",
            "",
            "## Core Navigation",
            "",
            "- [[home|Command Center]]",
            "- [[index|Master Index]]",
            "- [[overview|Architecture Overview]]",
            "- [[veriwiki-architecture|VeriWiki Epistemic Compiler]]",
            "- [[obsidian-feature-parity|Obsidian Feature Parity]]",
            "",
        ]
    )
    dash_path.write_text(dash_md, encoding="utf-8")
    written.append("wiki/obsidian-dashboard.md")

    return {
        "ok": True,
        "written_files": written,
        "page_count": catalog.get("page_count", 0),
    }


def inspect_obsidian(
    root: str | Path,
    action: str,
    target: str | None = None,
) -> dict[str, Any]:
    """Query vault metadata (backlinks, outgoing, outline, tags, properties, random)."""
    root_path = resolve_root(root)
    catalog, _ = load_catalog(root_path)
    pages = catalog.get("pages", [])
    by_id = {p["id"]: p for p in pages}
    sym = build_symbol_table(pages)

    if action == "report":
        return {
            "vault_root": str(root_path),
            "obsidian_configured": (root_path / ".obsidian" / "app.json").is_file(),
            "page_count": len(pages),
            "bases_count": len(list((root_path / "wiki" / "bases").glob("*.base")))
            if (root_path / "wiki" / "bases").is_dir()
            else 0,
            "canvases_count": len(
                list((root_path / "wiki" / "canvases").glob("*.canvas"))
            )
            if (root_path / "wiki" / "canvases").is_dir()
            else 0,
        }
    if action in {"backlinks", "outgoing", "outline"}:
        if not target:
            raise ValueError(f"obsidian {action} requires a page target")
        pid, _ = resolve_symbol(sym, target)
        if not pid:
            raise ValueError(f"Page not found: {target}")
        page = by_id[pid]
        if action == "backlinks":
            return {"id": pid, "backlinks": page.get("backlinks", [])}
        if action == "outgoing":
            return {
                "id": pid,
                "resolved_links": page.get("resolved_links", []),
                "typed_links": page.get("typed_links", []),
            }
        return {"id": pid, "headings": page.get("headings", [])}
    if action == "tags":
        counts: Counter[str] = Counter()
        for p in pages:
            for t in p.get("tags", []):
                counts[t] += 1
        return {"tags": dict(counts.most_common(50))}
    if action == "properties":
        prop_counts: Counter[str] = Counter()
        for md in iter_public_wiki_pages(root_path):
            for k in parse_frontmatter(read_text(md)):
                prop_counts[k] += 1
        return {"properties": dict(prop_counts.most_common())}
    if action == "random":
        choice = random.choice(pages) if pages else {}
        return {"id": choice.get("id"), "path": choice.get("path"), "title": choice.get("title")}
    if action == "commands":
        return {
            "commands": [
                "report",
                "export",
                "backlinks",
                "outgoing",
                "outline",
                "tags",
                "properties",
                "random",
            ]
        }
    raise ValueError(f"Unsupported obsidian subcommand: {action}")
