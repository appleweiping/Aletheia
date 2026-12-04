"""Portable, OS-independent configuration for VeriWiki."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]


DEFAULT_TYPE_HALFLIFE_DAYS: dict[str, float] = {
    "concept": 365.0,
    "entity": 300.0,
    "topic": 270.0,
    "comparison": 180.0,
    "synthesis": 180.0,
    "source": 240.0,
    "analysis": 120.0,
    "query": 90.0,
    "timeline": 180.0,
    "overview": 365.0,
    "index": 365.0,
    "log": 365.0,
}

CONFIDENCE_TAXONOMY_SCORES: dict[str, float] = {
    "EXTRACTED": 0.95,
    "INFERRED": 0.80,
    "AMBIGUOUS": 0.55,
    "UNVERIFIED": 0.35,
}

RELATION_WEIGHTS: dict[str, float] = {
    "supersedes": 1.60,
    "superseded-by": 1.50,
    "contradicts": 1.55,
    "supports": 1.40,
    "extends": 1.35,
    "compares": 1.30,
    "depends-on": 1.25,
    "derived-from": 1.25,
    "mentions": 0.65,
}

STRUCTURAL_HUB_STEMS: frozenset[str] = frozenset(
    {
        "home",
        "home-zh",
        "home-ja",
        "overview",
        "index",
        "log",
        "queries-home",
        "synthesis-home",
        "timelines-home",
        "topics-home",
        "comparisons-home",
        "obsidian-dashboard",
        "knowledge-graph",
        "README",
    }
)


@dataclass(frozen=True)
class VeriWikiConfig:
    """Immutable configuration resolved from project root, config file, and env vars."""

    root: Path
    wiki_dir_name: str = "wiki"
    raw_dir_name: str = "raw"
    private_wiki_dir_name: str = "wiki-private"
    catalog_relpath: str = "wiki/catalog.json"
    semantic_endpoint: str | None = None
    default_max_chars: int = 12000
    default_max_source_chars: int = 2400
    default_top_k: int = 6
    ppr_alpha: float = 0.20
    ppr_iterations: int = 18
    hub_degree_exponent: float = 0.85
    submodular_coverage_weight: float = 2.40
    submodular_redundancy_weight: float = 3.20
    submodular_cost_exponent: float = 0.35
    corroboration_alpha: float = 0.32
    citation_beta: float = 0.18
    drift_lag_days: int = 30
    stale_retention_threshold: float = 0.35
    type_halflife_days: dict[str, float] = field(
        default_factory=lambda: dict(DEFAULT_TYPE_HALFLIFE_DAYS)
    )

    @property
    def wiki_dir(self) -> Path:
        return self.root / self.wiki_dir_name

    @property
    def raw_dir(self) -> Path:
        return self.root / self.raw_dir_name

    @property
    def private_wiki_dir(self) -> Path:
        return self.root / self.private_wiki_dir_name

    @property
    def catalog_path(self) -> Path:
        return self.root / self.catalog_relpath

    @classmethod
    def load(cls, root: str | Path | None = None) -> "VeriWikiConfig":
        resolved_root = Path(
            root or os.environ.get("VERIWIKI_ROOT") or "."
        ).resolve()

        overrides: dict[str, Any] = {}
        toml_path = resolved_root / "veriwiki.toml"
        json_path = resolved_root / ".veriwiki.json"
        if toml_path.is_file() and tomllib is not None:
            try:
                raw_toml = tomllib.loads(toml_path.read_text(encoding="utf-8"))
                if isinstance(raw_toml.get("veriwiki"), dict):
                    overrides.update(raw_toml["veriwiki"])
                else:
                    overrides.update(raw_toml)
            except (OSError, ValueError):
                pass
        elif json_path.is_file():
            try:
                raw_json = json.loads(json_path.read_text(encoding="utf-8"))
                if isinstance(raw_json, dict):
                    overrides.update(raw_json)
            except (OSError, ValueError):
                pass

        semantic_url = os.environ.get("VERIWIKI_SEMANTIC_URL") or overrides.get(
            "semantic_endpoint"
        )
        halflives = dict(DEFAULT_TYPE_HALFLIFE_DAYS)
        if isinstance(overrides.get("type_halflife_days"), dict):
            for k, v in overrides["type_halflife_days"].items():
                try:
                    halflives[str(k)] = float(v)
                except (TypeError, ValueError):
                    continue

        return cls(
            root=resolved_root,
            wiki_dir_name=str(overrides.get("wiki_dir_name", "wiki")),
            raw_dir_name=str(overrides.get("raw_dir_name", "raw")),
            private_wiki_dir_name=str(
                overrides.get("private_wiki_dir_name", "wiki-private")
            ),
            catalog_relpath=str(overrides.get("catalog_relpath", "wiki/catalog.json")),
            semantic_endpoint=str(semantic_url) if semantic_url else None,
            default_max_chars=int(overrides.get("default_max_chars", 12000)),
            default_max_source_chars=int(
                overrides.get("default_max_source_chars", 2400)
            ),
            default_top_k=int(overrides.get("default_top_k", 6)),
            ppr_alpha=float(overrides.get("ppr_alpha", 0.20)),
            ppr_iterations=int(overrides.get("ppr_iterations", 18)),
            hub_degree_exponent=float(overrides.get("hub_degree_exponent", 0.85)),
            submodular_coverage_weight=float(
                overrides.get("submodular_coverage_weight", 2.40)
            ),
            submodular_redundancy_weight=float(
                overrides.get("submodular_redundancy_weight", 3.20)
            ),
            submodular_cost_exponent=float(
                overrides.get("submodular_cost_exponent", 0.35)
            ),
            corroboration_alpha=float(overrides.get("corroboration_alpha", 0.32)),
            citation_beta=float(overrides.get("citation_beta", 0.18)),
            drift_lag_days=int(overrides.get("drift_lag_days", 30)),
            stale_retention_threshold=float(
                overrides.get("stale_retention_threshold", 0.35)
            ),
            type_halflife_days=halflives,
        )


def parse_confidence_value(raw: object) -> tuple[float | None, str | None]:
    """Normalize frontmatter confidence (numeric 0..1 OR taxonomy label) into (score, label).

    Fixes the legacy bug where qualitative frontmatter labels (`EXTRACTED`, `INFERRED`,
    `AMBIGUOUS`, `UNVERIFIED`) were silently dropped by `float(raw)`.
    """
    if raw is None:
        return None, None
    text = str(raw).strip()
    if not text:
        return None, None
    upper = text.upper()
    if upper in CONFIDENCE_TAXONOMY_SCORES:
        return CONFIDENCE_TAXONOMY_SCORES[upper], upper
    try:
        val = float(text)
    except (TypeError, ValueError):
        return None, None
    clamped = max(0.0, min(1.0, val))
    if clamped >= 0.90:
        label = "EXTRACTED"
    elif clamped >= 0.70:
        label = "INFERRED"
    elif clamped >= 0.45:
        label = "AMBIGUOUS"
    else:
        label = "UNVERIFIED"
    return round(clamped, 4), label
