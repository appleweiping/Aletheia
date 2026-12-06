"""VeriWiki: Provenance-Bound Incremental Epistemic Knowledge Compiler & Submodular Context Engine."""
from __future__ import annotations

__version__ = "1.0.0"

from .config import VeriWikiConfig
from .ir import ClaimRecord, PageIR, SectionSpan, TypedEdge
from .compiler import CompileReport, compile_wiki, load_catalog, plan_incremental_rebuild
from .verifier import (
    VerificationReport,
    belief_retention_audit,
    scrub_text,
    typed_personalized_pagerank,
    verify_wiki,
)
from .packager import build_context_pack, submodular_select_excerpts
from .studio import build_studio_payload, export_studio_site

__all__ = [
    "__version__",
    "VeriWikiConfig",
    "ClaimRecord",
    "PageIR",
    "SectionSpan",
    "TypedEdge",
    "CompileReport",
    "VerificationReport",
    "compile_wiki",
    "load_catalog",
    "plan_incremental_rebuild",
    "verify_wiki",
    "belief_retention_audit",
    "typed_personalized_pagerank",
    "scrub_text",
    "build_context_pack",
    "submodular_select_excerpts",
    "build_studio_payload",
    "export_studio_site",
]
