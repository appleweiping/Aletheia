#!/usr/bin/env python3
"""Generate the publication-grade white-background VeriWiki Framework Diagram.

Outputs:
  - `assets/veriwiki-framework.svg` (lossless pure vector schematic)
  - `assets/veriwiki-framework.png` (high-DPI crisp raster via headless Chrome + Pillow)

Design language:
  - Pure `#FFFFFF` background, zero drop-shadows, zero gradients/3D PPT effects
  - Three-tier border hierarchy matching top-venue systems diagrams:
      1. Outer macro-containers: rounded medium-gray dashed stroke (`#94A3B8`)
      2. Stage & pipeline cards: rounded solid slate/black stroke (`#7C8590` / `#111827`)
      3. Internal mechanism sub-frames: dark-slate dashed stroke (`#273449`)
  - Bespoke geometric micro-schematics (Merkle SCC DAG, signed tension triangle,
    corroborated decay curves, submodular marginal-gain bars, stdio MCP bus)
    strictly faithful to `src/veriwiki/`.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"


def build_svg() -> str:
    W, H = 1860, 1140
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" style="background:#FFFFFF;font-family:'Inter','Helvetica Neue','Liberation Sans',Arial,sans-serif;">
  <defs>
    <marker id="arrow-solid" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0.5 1.5 L 9 5 L 0.5 8.5 z" fill="#111827"/>
    </marker>
    <marker id="arrow-slate" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0.5 1.5 L 9 5 L 0.5 8.5 z" fill="#334155"/>
    </marker>
    <marker id="arrow-coral" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0.5 1.5 L 9 5 L 0.5 8.5 z" fill="#C2410C"/>
    </marker>
  </defs>

  <!-- Pure White Canvas -->
  <rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>

  <!-- ===================================================================== -->
  <!-- TOP MACRO PANEL: DIAGNOSED PROBLEM                                    -->
  <!-- ===================================================================== -->
  <text x="{W // 2}" y="34" text-anchor="middle" font-size="22" font-weight="800" fill="#0F172A" letter-spacing="-0.2">
    Diagnosed Problem: Silent Cascade Drift &amp; Uncalibrated Context Collapse in Naive LLM Wikis / RAG
  </text>

  <rect x="24" y="48" width="{W - 48}" height="344" rx="20" ry="20" fill="#FFFFFF" stroke="#94A3B8" stroke-width="2.4" stroke-dasharray="10 6"/>

  <!-- Step 1: Raw Sources & Chats -->
  <text x="148" y="78" text-anchor="middle" font-size="15.5" font-weight="700" fill="#0F172A">Raw Docs &amp; Sessions</text>
  <g transform="translate(68, 90)">
    <rect x="0" y="0" width="160" height="96" rx="12" fill="#FFFFFF" stroke="#111827" stroke-width="2.2"/>
    <!-- Stacked raw sheets micro-schematic -->
    <rect x="18" y="16" width="44" height="56" rx="4" fill="#F8FAFC" stroke="#475569" stroke-width="1.6"/>
    <line x1="25" y1="28" x2="54" y2="28" stroke="#2563EB" stroke-width="2"/>
    <line x1="25" y1="38" x2="50" y2="38" stroke="#94A3B8" stroke-width="1.6"/>
    <line x1="25" y1="47" x2="53" y2="47" stroke="#94A3B8" stroke-width="1.6"/>
    <rect x="30" y="24" width="44" height="56" rx="4" fill="#FFFFFF" stroke="#334155" stroke-width="1.6"/>
    <line x1="37" y1="36" x2="66" y2="36" stroke="#0D9488" stroke-width="2"/>
    <line x1="37" y1="46" x2="62" y2="46" stroke="#94A3B8" stroke-width="1.6"/>
    <line x1="37" y1="55" x2="65" y2="55" stroke="#94A3B8" stroke-width="1.6"/>
    <!-- Unbound metadata tags -->
    <rect x="86" y="18" width="58" height="20" rx="4" fill="#FEF3C7" stroke="#D97706" stroke-width="1.3"/>
    <text x="115" y="32" text-anchor="middle" font-size="10.5" font-weight="700" fill="#92400E">raw/*.md</text>
    <rect x="86" y="44" width="58" height="20" rx="4" fill="#F1F5F9" stroke="#64748B" stroke-width="1.3"/>
    <text x="115" y="58" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">chat logs</text>
    <text x="115" y="81" text-anchor="middle" font-size="10" fill="#64748B">no digest</text>
  </g>

  <line x1="234" y1="138" x2="352" y2="138" stroke="#111827" stroke-width="2.4" marker-end="url(#arrow-solid)"/>

  <!-- Step 2: Prompt Summarizer / Fixed Chunker -->
  <text x="466" y="78" text-anchor="middle" font-size="15.5" font-weight="700" fill="#0F172A">Prompt Summarizer / Chunker</text>
  <g transform="translate(362, 90)">
    <rect x="0" y="0" width="208" height="96" rx="12" fill="#FFFFFF" stroke="#111827" stroke-width="2.2"/>
    <!-- Fixed chunk slicer schematic -->
    <rect x="16" y="18" width="84" height="58" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="1.6"/>
    <line x1="44" y1="18" x2="44" y2="52" stroke="#DC2626" stroke-width="1.7" stroke-dasharray="4 3"/>
    <line x1="72" y1="18" x2="72" y2="52" stroke="#DC2626" stroke-width="1.7" stroke-dasharray="4 3"/>
    <rect x="21" y="28" width="19" height="12" fill="#93C5FD" stroke="#2563EB" stroke-width="0.8"/>
    <rect x="48" y="28" width="19" height="12" fill="#FDBA74" stroke="#D97706" stroke-width="0.8"/>
    <rect x="76" y="28" width="19" height="12" fill="#CBD5E1" stroke="#64748B" stroke-width="0.8"/>
    <text x="58" y="68" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">blind split</text>
    <!-- One-shot LLM write -->
    <line x1="104" y1="48" x2="124" y2="48" stroke="#334155" stroke-width="1.8" marker-end="url(#arrow-slate)"/>
    <rect x="128" y="22" width="64" height="52" rx="7" fill="#FFFFFF" stroke="#1E293B" stroke-width="1.8"/>
    <text x="160" y="44" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">1-Pass</text>
    <text x="160" y="60" text-anchor="middle" font-size="10" fill="#64748B">prose dump</text>
  </g>

  <line x1="576" y1="138" x2="694" y2="138" stroke="#111827" stroke-width="2.4" marker-end="url(#arrow-solid)"/>

  <!-- Step 3: Untyped Flat Wiki / Bloated Store -->
  <text x="808" y="78" text-anchor="middle" font-size="15.5" font-weight="700" fill="#0F172A">Untyped Flat Wiki / Index</text>
  <g transform="translate(704, 90)">
    <rect x="0" y="0" width="208" height="96" rx="12" fill="#FFFFFF" stroke="#111827" stroke-width="2.2"/>
    <!-- Hub-tangled untyped graph -->
    <line x1="56" y1="48" x2="24" y2="22" stroke="#94A3B8" stroke-width="1.7"/>
    <line x1="56" y1="48" x2="24" y2="74" stroke="#94A3B8" stroke-width="1.7"/>
    <line x1="56" y1="48" x2="92" y2="22" stroke="#94A3B8" stroke-width="1.7"/>
    <line x1="56" y1="48" x2="92" y2="74" stroke="#94A3B8" stroke-width="1.7"/>
    <line x1="24" y1="22" x2="92" y2="22" stroke="#DC2626" stroke-width="1.5" stroke-dasharray="3 2"/>
    <circle cx="56" cy="48" r="13" fill="#FCA5A5" stroke="#B91C1C" stroke-width="1.8"/>
    <text x="56" y="52" text-anchor="middle" font-size="9.5" font-weight="800" fill="#7F1D1D">HUB</text>
    <circle cx="24" cy="22" r="6.5" fill="#E2E8F0" stroke="#475569" stroke-width="1.5"/>
    <circle cx="24" cy="74" r="6.5" fill="#E2E8F0" stroke="#475569" stroke-width="1.5"/>
    <circle cx="92" cy="22" r="6.5" fill="#E2E8F0" stroke="#475569" stroke-width="1.5"/>
    <circle cx="92" cy="74" r="6.5" fill="#E2E8F0" stroke="#475569" stroke-width="1.5"/>
    <!-- Bloated JSON badge -->
    <rect x="114" y="18" width="78" height="60" rx="6" fill="#F8FAFC" stroke="#64748B" stroke-width="1.5"/>
    <text x="153" y="38" text-anchor="middle" font-size="11" font-weight="700" fill="#1E293B">3× Body</text>
    <text x="153" y="54" text-anchor="middle" font-size="10.5" font-weight="700" fill="#B91C1C">32.0 MB</text>
    <text x="153" y="69" text-anchor="middle" font-size="9.5" fill="#64748B">untyped links</text>
  </g>

  <line x1="918" y1="138" x2="1036" y2="138" stroke="#111827" stroke-width="2.4" marker-end="url(#arrow-solid)"/>

  <!-- Step 4: Greedy Top-K BM25 / Cosine -->
  <text x="1150" y="78" text-anchor="middle" font-size="15.5" font-weight="700" fill="#0F172A">Greedy Top-K BM25 / Cosine</text>
  <g transform="translate(1046, 90)">
    <rect x="0" y="0" width="208" height="96" rx="12" fill="#FFFFFF" stroke="#111827" stroke-width="2.2"/>
    <!-- Duplicate horizontal rank bars -->
    <rect x="18" y="16" width="172" height="18" rx="3" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>
    <rect x="22" y="20" width="122" height="10" rx="2" fill="#3B82F6"/>
    <text x="168" y="29" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1E293B">clone 1</text>

    <rect x="18" y="39" width="172" height="18" rx="3" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>
    <rect x="22" y="43" width="118" height="10" rx="2" fill="#3B82F6" opacity="0.85"/>
    <text x="168" y="52" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1E293B">clone 2</text>

    <rect x="18" y="62" width="172" height="18" rx="3" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>
    <rect x="22" y="66" width="114" height="10" rx="2" fill="#3B82F6" opacity="0.7"/>
    <text x="168" y="75" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1E293B">clone 3</text>
  </g>

  <line x1="1260" y1="138" x2="1378" y2="138" stroke="#111827" stroke-width="2.4" marker-end="url(#arrow-solid)"/>

  <!-- Step 5: Drifted & Redundant Prompt -->
  <text x="1590" y="78" text-anchor="middle" font-size="15.5" font-weight="700" fill="#0F172A">Fragile Agent Context Window</text>
  <g transform="translate(1388, 90)">
    <rect x="0" y="0" width="404" height="96" rx="12" fill="#FFFFFF" stroke="#111827" stroke-width="2.2"/>
    <!-- Context budget bar showing overlap + conflict + leak -->
    <rect x="20" y="18" width="230" height="26" rx="4" fill="#F1F5F9" stroke="#475569" stroke-width="1.5"/>
    <rect x="22" y="20" width="136" height="22" rx="3" fill="#FDBA74"/>
    <text x="90" y="35" text-anchor="middle" font-size="10.5" font-weight="700" fill="#7C2D12">62% Redundant Intros</text>
    <rect x="160" y="20" width="88" height="22" rx="3" fill="#FCA5A5"/>
    <text x="204" y="35" text-anchor="middle" font-size="10.5" font-weight="700" fill="#7F1D1D">Stale / Conflict</text>

    <text x="22" y="64" font-size="11.5" font-weight="600" fill="#334155">• Missing tail aspects (62.5% cov.)</text>
    <text x="22" y="81" font-size="11.5" font-weight="600" fill="#B91C1C">• Unverified provenance &amp; path leaks</text>

    <rect x="266" y="18" width="120" height="62" rx="8" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.6"/>
    <text x="326" y="39" text-anchor="middle" font-size="11.5" font-weight="800" fill="#991B1B">Hallucinated</text>
    <text x="326" y="55" text-anchor="middle" font-size="11" font-weight="700" fill="#991B1B">Consensus &amp;</text>
    <text x="326" y="71" text-anchor="middle" font-size="11" font-weight="700" fill="#991B1B">Stale Answers</text>
  </g>

  <!-- Diagonal Dashed Pointers from Failure Callouts to Bottleneck Points -->
  <line x1="516" y1="246" x2="634" y2="148" stroke="#111827" stroke-width="2.4" stroke-dasharray="7 5" marker-end="url(#arrow-solid)"/>
  <line x1="910" y1="246" x2="824" y2="194" stroke="#111827" stroke-width="2.4" stroke-dasharray="7 5" marker-end="url(#arrow-solid)"/>
  <line x1="1438" y1="246" x2="1320" y2="148" stroke="#111827" stroke-width="2.4" stroke-dasharray="7 5" marker-end="url(#arrow-solid)"/>

  <!-- Failure Callout 1 -->
  <g transform="translate(68, 246)">
    <rect x="0" y="0" width="524" height="122" rx="14" fill="#FFFFFF" stroke="#1E293B" stroke-width="2.2" stroke-dasharray="8 5"/>
    <!-- Severed hash chain diagram -->
    <g transform="translate(18, 20)">
      <rect x="0" y="8" width="42" height="28" rx="5" fill="#FEE2E2" stroke="#DC2626" stroke-width="1.8"/>
      <text x="21" y="26" text-anchor="middle" font-size="10.5" font-weight="800" fill="#991B1B">raw′</text>
      <line x1="44" y1="22" x2="68" y2="22" stroke="#DC2626" stroke-width="2" stroke-dasharray="3 3"/>
      <text x="56" y="16" text-anchor="middle" font-size="13" font-weight="800" fill="#DC2626">≠</text>
      <rect x="70" y="8" width="46" height="28" rx="5" fill="#F1F5F9" stroke="#64748B" stroke-width="1.8"/>
      <text x="93" y="26" text-anchor="middle" font-size="10" font-weight="700" fill="#475569">stale</text>
      <rect x="14" y="48" width="90" height="24" rx="4" fill="#FFF7ED" stroke="#EA580C" stroke-width="1.4"/>
      <text x="59" y="64" text-anchor="middle" font-size="9.5" font-weight="700" fill="#9A3412">no Merkle DAG</text>
    </g>
    <text x="152" y="34" font-size="16" font-weight="800" fill="#0F172A">1. Silent Cascade Drift &amp; Unbound Provenance</text>
    <text x="152" y="58" font-size="13" fill="#334155">Upstream edits to raw files or core concepts leave downstream</text>
    <text x="152" y="78" font-size="13" fill="#334155">syntheses silently outdated; catalog lacks transitive digests</text>
    <text x="152" y="98" font-size="13" fill="#334155">and duplicates full page text 3× (32 MB Git bloat).</text>
  </g>

  <!-- Failure Callout 2 -->
  <g transform="translate(646, 246)">
    <rect x="0" y="0" width="564" height="122" rx="14" fill="#FFFFFF" stroke="#1E293B" stroke-width="2.2" stroke-dasharray="8 5"/>
    <!-- Signed conflict triangle diagram -->
    <g transform="translate(20, 18)">
      <polygon points="48,8 12,72 84,72" fill="none" stroke="#475569" stroke-width="1.8"/>
      <line x1="12" y1="72" x2="84" y2="72" stroke="#DC2626" stroke-width="2.2" stroke-dasharray="4 2"/>
      <circle cx="48" cy="8" r="9" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.6"/>
      <circle cx="12" cy="72" r="9" fill="#DCFCE7" stroke="#15803D" stroke-width="1.6"/>
      <circle cx="84" cy="72" r="9" fill="#FEE2E2" stroke="#B91C1C" stroke-width="1.6"/>
      <text x="24" y="42" font-size="12" font-weight="800" fill="#15803D">+</text>
      <text x="69" y="42" font-size="12" font-weight="800" fill="#15803D">+</text>
      <text x="48" y="86" text-anchor="middle" font-size="11" font-weight="800" fill="#B91C1C">− conflict</text>
    </g>
    <text x="132" y="34" font-size="16" font-weight="800" fill="#0F172A">2. Hub Flood &amp; Contradiction Blindness</text>
    <text x="132" y="58" font-size="13" fill="#334155">Uniform [[wikilinks]] let generic navigation hubs monopolize</text>
    <text x="132" y="78" font-size="13" fill="#334155">1-hop expansion while opposing polarity claims, signed triangle</text>
    <text x="132" y="98" font-size="13" fill="#334155">tensions, and uncollapsed supersession chains go undetected.</text>
  </g>

  <!-- Failure Callout 3 -->
  <g transform="translate(1264, 246)">
    <rect x="0" y="0" width="528" height="122" rx="14" fill="#FFFFFF" stroke="#1E293B" stroke-width="2.2" stroke-dasharray="8 5"/>
    <!-- Redundancy saturation mini-plot -->
    <g transform="translate(18, 18)">
      <rect x="4" y="10" width="92" height="16" rx="3" fill="#FDBA74" stroke="#C2410C" stroke-width="1.4"/>
      <rect x="4" y="30" width="92" height="16" rx="3" fill="#FDBA74" stroke="#C2410C" stroke-width="1.4"/>
      <rect x="4" y="50" width="92" height="16" rx="3" fill="#E2E8F0" stroke="#94A3B8" stroke-width="1.4" stroke-dasharray="3 2"/>
      <text x="50" y="22" text-anchor="middle" font-size="9.5" font-weight="700" fill="#7C2D12">overlap A</text>
      <text x="50" y="42" text-anchor="middle" font-size="9.5" font-weight="700" fill="#7C2D12">overlap A′</text>
      <text x="50" y="62" text-anchor="middle" font-size="9.5" font-weight="700" fill="#64748B">aspect B dropped</text>
      <text x="50" y="83" text-anchor="middle" font-size="9.5" font-weight="700" fill="#B91C1C">Jaccard = 0.25</text>
    </g>
    <text x="128" y="34" font-size="16" font-weight="800" fill="#0F172A">3. Redundant Top-K &amp; Protocol Coupling</text>
    <text x="128" y="58" font-size="13" fill="#334155">Independent top-K ranking packs repetitive definitions instead</text>
    <text x="128" y="78" font-size="13" fill="#334155">of diverse aspects, trusts mutable catalog paths without live</text>
    <text x="128" y="98" font-size="13" fill="#334155">SHA-256 rebinding, and lacks zero-dep MCP agent transport.</text>
  </g>

  <!-- ===================================================================== -->
  <!-- BOTTOM MACRO PANEL: PROPOSED FRAMEWORK (VERIWIKI — 4 STAGES)          -->
  <!-- ===================================================================== -->
  <text x="{W // 2}" y="434" text-anchor="middle" font-size="22.5" font-weight="800" fill="#0F172A" letter-spacing="-0.2">
    Proposed Framework: VeriWiki — Provenance-Bound Incremental Epistemic Compiler &amp; Submodular Context Runtime
  </text>

  <rect x="24" y="450" width="{W - 48}" height="666" rx="22" ry="22" fill="#FFFFFF" stroke="#94A3B8" stroke-width="2.4" stroke-dasharray="10 6"/>

  <!-- ===================================================================== -->
  <!-- STAGE 1: PROVENANCE-BOUND EPISTEMIC IR & MERKLE COMPILER              -->
  <!-- ===================================================================== -->
  <g transform="translate(44, 472)">
    <rect x="0" y="0" width="424" height="622" rx="18" fill="#FFFFFF" stroke="#7C8590" stroke-width="2.5"/>
    <text x="212" y="28" text-anchor="middle" font-size="16.5" font-weight="800" fill="#0F172A">Stage 1: Epistemic IR &amp; Merkle Compiler</text>
    <text x="212" y="47" text-anchor="middle" font-size="12" font-weight="600" fill="#475569">ir.py · compiler.py · codegraph.py</text>

    <!-- Sub-frame 1A: Multi-Source Confinement & Privacy Scrub -->
    <rect x="16" y="60" width="392" height="136" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="81" font-size="13" font-weight="800" fill="#0F172A">Confinement Intake &amp; Pre-Ingest Scrub</text>

    <rect x="28" y="92" width="104" height="36" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="1.6"/>
    <text x="80" y="108" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">wiki/*.md</text>
    <text x="80" y="121" text-anchor="middle" font-size="9.5" fill="#475569">1,063 public notes</text>

    <rect x="28" y="136" width="104" height="48" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="1.6"/>
    <text x="80" y="153" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">raw/ + AST</text>
    <text x="80" y="167" text-anchor="middle" font-size="9.5" fill="#475569">primary sources &amp;</text>
    <text x="80" y="179" text-anchor="middle" font-size="9.5" fill="#475569">Python/TS symbols</text>

    <line x1="136" y1="110" x2="168" y2="128" stroke="#111827" stroke-width="1.8" marker-end="url(#arrow-solid)"/>
    <line x1="136" y1="160" x2="168" y2="144" stroke="#111827" stroke-width="1.8" marker-end="url(#arrow-solid)"/>

    <rect x="174" y="94" width="220" height="88" rx="9" fill="#FFFFFF" stroke="#111827" stroke-width="2.0"/>
    <rect x="186" y="104" width="196" height="28" rx="5" fill="#ECFDF5" stroke="#059669" stroke-width="1.4"/>
    <text x="284" y="122" text-anchor="middle" font-size="11" font-weight="700" fill="#065F46">Non-Symlink Physical Guard</text>
    <rect x="186" y="140" width="196" height="32" rx="5" fill="#FFFBEB" stroke="#D97706" stroke-width="1.4"/>
    <text x="284" y="154" text-anchor="middle" font-size="10.5" font-weight="700" fill="#92400E">Secret &amp; Local-Path Scrubber</text>
    <text x="284" y="167" text-anchor="middle" font-size="9.5" fill="#78350F">blocks sk-*, ghp_*, private-*</text>

    <line x1="212" y1="196" x2="212" y2="214" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 1B: Content-Addressed PageIR -->
    <rect x="16" y="218" width="392" height="172" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="239" font-size="13" font-weight="800" fill="#0F172A">Typed Epistemic IR Extraction (PageIR)</text>

    <rect x="28" y="250" width="178" height="58" rx="7" fill="#F8FAFC" stroke="#1E40AF" stroke-width="1.6"/>
    <text x="117" y="268" text-anchor="middle" font-size="11" font-weight="700" fill="#1E3A8A">SectionSpan [a..b]</text>
    <text x="117" y="284" text-anchor="middle" font-size="10" fill="#334155">Heading AST + SHA-256</text>
    <text x="117" y="298" text-anchor="middle" font-size="10" fill="#334155">+ Tiered Symbol Table</text>

    <rect x="218" y="250" width="178" height="58" rx="7" fill="#F8FAFC" stroke="#0F766E" stroke-width="1.6"/>
    <text x="307" y="268" text-anchor="middle" font-size="11" font-weight="700" fill="#115E59">ClaimRecord (1,940)</text>
    <text x="307" y="284" text-anchor="middle" font-size="9.8" fill="#334155">EXTRACTED · INFERRED</text>
    <text x="307" y="298" text-anchor="middle" font-size="9.8" fill="#334155">±Polarity · Numerics · Subj</text>

    <rect x="28" y="318" width="178" height="58" rx="7" fill="#F8FAFC" stroke="#B45309" stroke-width="1.6"/>
    <text x="117" y="336" text-anchor="middle" font-size="11" font-weight="700" fill="#92400E">TypedEdge Relations</text>
    <text x="117" y="352" text-anchor="middle" font-size="9.8" fill="#334155">extends · supports · compares</text>
    <text x="117" y="366" text-anchor="middle" font-size="9.8" fill="#334155">contradicts · supersedes</text>

    <rect x="218" y="318" width="178" height="58" rx="7" fill="#F8FAFC" stroke="#475569" stroke-width="1.6"/>
    <text x="307" y="336" text-anchor="middle" font-size="11" font-weight="700" fill="#1E293B">BM25F Field Vectors</text>
    <text x="307" y="352" text-anchor="middle" font-size="9.8" fill="#334155">Title(3.5) · Tag(2.5) · Head(2.0)</text>
    <text x="307" y="366" text-anchor="middle" font-size="9.8" fill="#334155">Claim(1.8) · Body(1.0) + CJK</text>

    <line x1="212" y1="390" x2="212" y2="408" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 1C: Tarjan-SCC Merkle DAG & Compact Catalog v3 -->
    <rect x="16" y="412" width="392" height="172" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="433" font-size="13" font-weight="800" fill="#0F172A">Tarjan-SCC Merkle DAG &amp; Dirty Wavefronts</text>

    <!-- Custom Merkle SCC DAG Schematic -->
    <g transform="translate(28, 444)">
      <rect x="0" y="0" width="152" height="86" rx="8" fill="#F8FAFC" stroke="#334155" stroke-width="1.5"/>
      <!-- SCC dashed ellipse -->
      <ellipse cx="42" cy="43" rx="28" ry="30" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.4" stroke-dasharray="3 2"/>
      <circle cx="42" cy="26" r="7.5" fill="#3B82F6"/>
      <circle cx="42" cy="60" r="7.5" fill="#3B82F6"/>
      <line x1="42" y1="34" x2="42" y2="52" stroke="#1D4ED8" stroke-width="1.6"/>
      <!-- Wavefront propagation -->
      <line x1="70" y1="34" x2="96" y2="26" stroke="#C2410C" stroke-width="1.8" marker-end="url(#arrow-coral)"/>
      <line x1="70" y1="52" x2="96" y2="60" stroke="#C2410C" stroke-width="1.8" marker-end="url(#arrow-coral)"/>
      <circle cx="106" cy="24" r="8" fill="#FDBA74" stroke="#C2410C" stroke-width="1.6"/>
      <circle cx="106" cy="62" r="8" fill="#FDBA74" stroke="#C2410C" stroke-width="1.6"/>
      <line x1="115" y1="28" x2="132" y2="40" stroke="#C2410C" stroke-width="1.6"/>
      <circle cx="138" cy="43" r="8" fill="#FED7AA" stroke="#EA580C" stroke-width="1.6"/>
      <text x="42" y="81" text-anchor="middle" font-size="9" font-weight="700" fill="#1E40AF">SCC</text>
      <text x="118" y="81" text-anchor="middle" font-size="9" font-weight="700" fill="#9A3412">Wave 1→2</text>
    </g>

    <rect x="190" y="444" width="206" height="42" rx="7" fill="#FFFFFF" stroke="#111827" stroke-width="1.8"/>
    <text x="293" y="462" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A" font-family="'IBM Plex Mono',monospace">H_m(u) = SHA256(h_u ‖ ⊕H_m(v))</text>
    <text x="293" y="478" text-anchor="middle" font-size="9.8" fill="#475569">cycle-safe topological digest</text>

    <rect x="190" y="494" width="206" height="36" rx="7" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
    <text x="293" y="510" text-anchor="middle" font-size="11" font-weight="800" fill="#065F46">Compact Catalog v3 (5.9 MB)</text>
    <text x="293" y="523" text-anchor="middle" font-size="9.8" font-weight="600" fill="#047857">−80.1% size · pages_sha256 seal</text>

    <text x="212" y="554" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">Warm Incremental Compile: 482 ms (12.4× speedup)</text>
    <text x="212" y="572" text-anchor="middle" font-size="10.5" fill="#475569">Re-parses changed files only; emits transitive rebuild plan</text>

    <text x="212" y="607" text-anchor="middle" font-size="13" font-weight="800" fill="#0F172A">Incremental Compilation Phase</text>
  </g>

  <!-- Inter-Stage Arrow 1 -> 2 -->
  <line x1="470" y1="783" x2="496" y2="783" stroke="#111827" stroke-width="2.6" marker-end="url(#arrow-solid)"/>

  <!-- ===================================================================== -->
  <!-- STAGE 2: EPISTEMIC VERIFIER & BELIEF LIFECYCLE ENGINE                 -->
  <!-- ===================================================================== -->
  <g transform="translate(500, 472)">
    <rect x="0" y="0" width="424" height="622" rx="18" fill="#FFFFFF" stroke="#7C8590" stroke-width="2.5"/>
    <text x="212" y="28" text-anchor="middle" font-size="16.5" font-weight="800" fill="#0F172A">Stage 2: Epistemic Verifier &amp; Lifecycle</text>
    <text x="212" y="47" text-anchor="middle" font-size="12" font-weight="600" fill="#475569">verifier.py · crystallizer.py</text>

    <!-- Sub-frame 2A: Contradiction, Polarity & Supersession Audit -->
    <rect x="16" y="60" width="392" height="178" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="81" font-size="13" font-weight="800" fill="#0F172A">Epistemic Tension &amp; Supersession Verifier</text>

    <!-- Signed Balance & Supersession Chain Micro-Plot -->
    <g transform="translate(28, 94)">
      <rect x="0" y="0" width="150" height="128" rx="8" fill="#F8FAFC" stroke="#334155" stroke-width="1.5"/>
      <!-- Signed balance check -->
      <circle cx="40" cy="30" r="8" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.5"/>
      <circle cx="110" cy="30" r="8" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.5"/>
      <circle cx="75" cy="68" r="8" fill="#DCFCE7" stroke="#15803D" stroke-width="1.5"/>
      <line x1="48" y1="30" x2="102" y2="30" stroke="#DC2626" stroke-width="2" stroke-dasharray="4 2"/>
      <line x1="45" y1="37" x2="70" y2="62" stroke="#15803D" stroke-width="1.8"/>
      <line x1="105" y1="37" x2="80" y2="62" stroke="#15803D" stroke-width="1.8"/>
      <text x="75" y="24" text-anchor="middle" font-size="9.5" font-weight="800" fill="#B91C1C">contradicts</text>
      <!-- Supersession chain A -> B -> C collapsed to A -> C -->
      <line x1="18" y1="104" x2="62" y2="104" stroke="#94A3B8" stroke-width="1.6" stroke-dasharray="3 2"/>
      <line x1="78" y1="104" x2="122" y2="104" stroke="#059669" stroke-width="2"/>
      <circle cx="18" cy="104" r="6" fill="#CBD5E1"/>
      <circle cx="70" cy="104" r="6" fill="#FDE68A" stroke="#D97706" stroke-width="1.4"/>
      <circle cx="128" cy="104" r="6.5" fill="#34D399" stroke="#059669" stroke-width="1.5"/>
      <text x="75" y="121" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">supersession audit</text>
    </g>

    <rect x="188" y="94" width="208" height="38" rx="6" fill="#FFF7ED" stroke="#EA580C" stroke-width="1.5"/>
    <text x="292" y="110" text-anchor="middle" font-size="10.8" font-weight="700" fill="#9A3412">Signed Triangle &amp; Dual-Edge</text>
    <text x="292" y="124" text-anchor="middle" font-size="9.8" fill="#7C2D12">u→w (+), v→w (+), u↔v (−)</text>

    <rect x="188" y="139" width="208" height="38" rx="6" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.5"/>
    <text x="292" y="155" text-anchor="middle" font-size="10.8" font-weight="700" fill="#991B1B">Claim Polarity Divergence</text>
    <text x="292" y="169" text-anchor="middle" font-size="9.8" fill="#7F1D1D">opposing ±1 claims on shared entity</text>

    <rect x="188" y="184" width="208" height="38" rx="6" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.5"/>
    <text x="292" y="200" text-anchor="middle" font-size="10.8" font-weight="700" fill="#1E3A8A">Supersession &amp; Freshness Gate</text>
    <text x="292" y="214" text-anchor="middle" font-size="9.8" fill="#1E40AF">cycle / 2-hop chain / strict catalog</text>

    <line x1="212" y1="238" x2="212" y2="256" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 2B: Hub-Penalized Typed Personalized PageRank -->
    <rect x="16" y="260" width="392" height="142" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="281" font-size="13" font-weight="800" fill="#0F172A">Hub-Penalized Typed Personalized PageRank</text>

    <rect x="28" y="292" width="224" height="52" rx="8" fill="#FFFFFF" stroke="#111827" stroke-width="1.9"/>
    <text x="140" y="313" text-anchor="middle" font-size="11.2" font-weight="700" fill="#0F172A" font-family="'IBM Plex Mono',monospace">w(u→v) = ρ(rel) / log₂(2+d_in)^γ</text>
    <text x="140" y="332" text-anchor="middle" font-size="9.8" fill="#475569">γ = 0.85 · α_ppr = 0.20 · hubs zeroed</text>

    <!-- Conductance bar comparison -->
    <g transform="translate(260, 292)">
      <rect x="0" y="0" width="136" height="52" rx="7" fill="#F8FAFC" stroke="#475569" stroke-width="1.4"/>
      <text x="7" y="16" font-size="9.2" font-weight="700" fill="#0F766E">typed</text>
      <rect x="52" y="7" width="74" height="10" rx="2" fill="#0D9488"/>
      <text x="7" y="32" font-size="9.2" font-weight="700" fill="#475569">mention</text>
      <rect x="52" y="23" width="38" height="10" rx="2" fill="#64748B"/>
      <text x="7" y="47" font-size="9.2" font-weight="700" fill="#B91C1C">hub</text>
      <rect x="52" y="39" width="6" height="8" rx="1" fill="#EF4444"/>
    </g>

    <text x="212" y="366" text-anchor="middle" font-size="10.8" fill="#334155">Suppresses index/home hub flooding while amplifying</text>
    <text x="212" y="384" text-anchor="middle" font-size="10.8" fill="#334155">high-signal epistemic edges (supersedes 1.6×, contradicts 1.55×)</text>

    <line x1="212" y1="402" x2="212" y2="420" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 2C: Multi-Source Corroboration Retention -->
    <rect x="16" y="424" width="392" height="160" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="445" font-size="13" font-weight="800" fill="#0F172A">Corroboration-Weighted Belief Retention</text>

    <!-- Retention Decay Curves Plot -->
    <g transform="translate(28, 456)">
      <rect x="0" y="0" width="142" height="112" rx="8" fill="#F8FAFC" stroke="#334155" stroke-width="1.5"/>
      <!-- Axes -->
      <line x1="20" y1="14" x2="20" y2="92" stroke="#334155" stroke-width="1.5"/>
      <line x1="20" y1="92" x2="132" y2="92" stroke="#334155" stroke-width="1.5"/>
      <!-- Stale threshold dashed line -->
      <line x1="20" y1="68" x2="132" y2="68" stroke="#DC2626" stroke-width="1.2" stroke-dasharray="4 3"/>
      <text x="128" y="64" text-anchor="end" font-size="8.2" font-weight="700" fill="#B91C1C">θ=0.35</text>
      <!-- Corroborated curve (slow decay) -->
      <path d="M 20 28 Q 72 33, 130 48" fill="none" stroke="#0D9488" stroke-width="2.4"/>
      <!-- Unverified single-source curve (fast decay) -->
      <path d="M 20 50 Q 54 78, 130 88" fill="none" stroke="#D97706" stroke-width="2.2" stroke-dasharray="5 3"/>
      <text x="26" y="21" font-size="8.5" font-weight="700" fill="#0F766E">corroborated</text>
      <text x="76" y="106" text-anchor="middle" font-size="9" font-weight="600" fill="#475569">age Δt →</text>
    </g>

    <rect x="178" y="456" width="218" height="54" rx="7" fill="#FFFFFF" stroke="#111827" stroke-width="1.8"/>
    <text x="287" y="476" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0F172A" font-family="'IBM Plex Mono',monospace">R(p,t) = c₀(p)·2^(−Δt/τ_eff)</text>
    <text x="287" y="495" text-anchor="middle" font-size="8.8" fill="#475569" font-family="'IBM Plex Mono',monospace">τ_eff = τ₀(1+α·ln(1+k)+β·ln(1+d))</text>

    <rect x="178" y="518" width="218" height="50" rx="7" fill="#F8FAFC" stroke="#475569" stroke-width="1.4"/>
    <text x="287" y="536" text-anchor="middle" font-size="10.2" font-weight="700" fill="#1E293B">Taxonomy → Numeric Prior c₀</text>
    <text x="287" y="553" text-anchor="middle" font-size="9.4" fill="#334155">EXT:0.95 · INF:0.80 · AMB:0.55 · UNV:0.35</text>

    <text x="212" y="607" text-anchor="middle" font-size="13" font-weight="800" fill="#0F172A">Epistemic Verification Phase (7/7 Fault Recall)</text>
  </g>

  <!-- Inter-Stage Arrow 2 -> 3 -->
  <line x1="926" y1="783" x2="952" y2="783" stroke="#111827" stroke-width="2.6" marker-end="url(#arrow-solid)"/>

  <!-- ===================================================================== -->
  <!-- STAGE 3: SUBMODULAR BUDGETED CONTEXT COMPILER                         -->
  <!-- ===================================================================== -->
  <g transform="translate(956, 472)">
    <rect x="0" y="0" width="424" height="622" rx="18" fill="#FFFFFF" stroke="#7C8590" stroke-width="2.5"/>
    <text x="212" y="28" text-anchor="middle" font-size="16.5" font-weight="800" fill="#0F172A">Stage 3: Submodular Context Compiler</text>
    <text x="212" y="47" text-anchor="middle" font-size="12" font-weight="600" fill="#475569">packager.py (L0 · L1 · L2 · L3)</text>

    <!-- Sub-frame 3A: Hybrid BM25F + Seed-Balanced Typed PPR -->
    <rect x="16" y="60" width="392" height="128" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="81" font-size="13" font-weight="800" fill="#0F172A">Hybrid Lexical + Seed-Balanced Graph Pool</text>

    <rect x="28" y="92" width="166" height="44" rx="7" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="1.6"/>
    <text x="111" y="111" text-anchor="middle" font-size="11" font-weight="700" fill="#1E3A8A">BM25F Direct Anchors</text>
    <text x="111" y="126" text-anchor="middle" font-size="9.6" fill="#334155">5-field saturation + phrase</text>

    <rect x="230" y="92" width="166" height="44" rx="7" fill="#F0FDFA" stroke="#0F766E" stroke-width="1.6"/>
    <text x="313" y="111" text-anchor="middle" font-size="11" font-weight="700" fill="#115E59">Typed-PPR Graph Lane</text>
    <text x="313" y="126" text-anchor="middle" font-size="9.6" fill="#334155">round-robin seed quotas</text>

    <text x="212" y="119" text-anchor="middle" font-size="15" font-weight="800" fill="#0F172A">⊕</text>
    <text x="212" y="164" text-anchor="middle" font-size="10.6" font-weight="600" fill="#334155">Reciprocal Rank Fusion + Superseded-Node Discount (0.55×)</text>
    <text x="212" y="179" text-anchor="middle" font-size="10" fill="#64748B">Optional dense semantic adapter via VERIWIKI_SEMANTIC_URL</text>

    <line x1="212" y1="188" x2="212" y2="206" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 3B: Lazy-Greedy Submodular Excerpt Optimizer -->
    <rect x="16" y="210" width="392" height="190" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="231" font-size="13" font-weight="800" fill="#0F172A">Budgeted Submodular Marginal-Gain Selector</text>

    <rect x="28" y="242" width="368" height="50" rx="8" fill="#FFFFFF" stroke="#111827" stroke-width="1.9"/>
    <text x="212" y="262" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A" font-family="'IBM Plex Mono',monospace">ΔF(s|S) = Rel(q,s) + λ_c Σ idf(t) − λ_r max J(s,s′)</text>
    <text x="212" y="280" text-anchor="middle" font-size="9.8" fill="#475569">maximized by ΔF(s|S) / |s|^η  s.t.  Σ|s| ≤ B_total , |s| ≤ B_src</text>

    <!-- Submodular segmented cell budget schematic (non-PPT grid style) -->
    <g transform="translate(28, 302)">
      <rect x="0" y="0" width="368" height="84" rx="8" fill="#F8FAFC" stroke="#334155" stroke-width="1.5"/>
      <text x="14" y="19" font-size="10" font-weight="700" fill="#0F172A">Knapsack Budget B_total Partition (Orthogonal Evidence Cells):</text>
      <rect x="14" y="27" width="340" height="24" rx="4" fill="#FFFFFF" stroke="#1E293B" stroke-width="1.5"/>
      <rect x="15" y="28" width="88" height="22" fill="#DBEAFE"/>
      <line x1="103" y1="27" x2="103" y2="51" stroke="#1E293B" stroke-width="1.4"/>
      <rect x="104" y="28" width="86" height="22" fill="#CCFBF1"/>
      <line x1="190" y1="27" x2="190" y2="51" stroke="#1E293B" stroke-width="1.4"/>
      <rect x="191" y="28" width="84" height="22" fill="#FEF3C7"/>
      <line x1="275" y1="27" x2="275" y2="51" stroke="#1E293B" stroke-width="1.4"/>
      <rect x="276" y="28" width="77" height="22" fill="#FCE7F3"/>
      <text x="59" y="43" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1E3A8A">[W1] Direct</text>
      <text x="147" y="43" text-anchor="middle" font-size="9.5" font-weight="700" fill="#115E59">[W2] Aspect</text>
      <text x="233" y="43" text-anchor="middle" font-size="9.5" font-weight="700" fill="#92400E">[W3] Graph</text>
      <text x="314" y="43" text-anchor="middle" font-size="9.5" font-weight="700" fill="#9D174D">[W4] Caveat</text>
      <text x="184" y="71" text-anchor="middle" font-size="10.2" font-weight="700" fill="#065F46">85.4% Aspect Coverage · 0.037 Redundancy (6.7× lower)</text>
    </g>

    <line x1="212" y1="400" x2="212" y2="418" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 3C: Cryptographic Live Rebinding & L0-L3 Tiers -->
    <rect x="16" y="422" width="392" height="162" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="443" font-size="13" font-weight="800" fill="#0F172A">Fail-Closed Live SHA-256 Rebinding (L0–L3)</text>

    <!-- L0-L3 Tier stack -->
    <g transform="translate(28, 454)">
      <rect x="0" y="0" width="132" height="26" rx="5" fill="#F1F5F9" stroke="#64748B" stroke-width="1.4"/>
      <text x="66" y="17" text-anchor="middle" font-size="10" font-weight="700" fill="#1E293B">L0: Orientation</text>
      <rect x="0" y="31" width="132" height="26" rx="5" fill="#EFF6FF" stroke="#3B82F6" stroke-width="1.4"/>
      <text x="66" y="48" text-anchor="middle" font-size="10" font-weight="700" fill="#1E3A8A">L1: Master Index</text>
      <rect x="0" y="62" width="132" height="28" rx="5" fill="#ECFDF5" stroke="#059669" stroke-width="1.8"/>
      <text x="66" y="80" text-anchor="middle" font-size="10.2" font-weight="800" fill="#065F46">L2: [W1..Wk] Pack</text>
      <rect x="0" y="95" width="132" height="24" rx="5" fill="#F8FAFC" stroke="#64748B" stroke-width="1.4"/>
      <text x="66" y="111" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">L3: Full Source</text>
    </g>

    <rect x="172" y="454" width="224" height="118" rx="8" fill="#FFFFFF" stroke="#111827" stroke-width="1.8"/>
    <text x="284" y="474" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Auditable Citation Contract</text>
    <text x="184" y="494" font-size="10" fill="#334155">• Live disk SHA-256 &amp; ID match</text>
    <text x="184" y="512" font-size="10" fill="#334155">• Section-scoped anchor trim</text>
    <text x="184" y="530" font-size="10" fill="#334155">• Unsafe local/URL query redaction</text>
    <text x="184" y="548" font-size="10" font-weight="700" fill="#B45309">• Attached epistemic_warnings</text>
    <text x="184" y="564" font-size="9.5" fill="#64748B">  (contradicts / superseded_by)</text>

    <text x="212" y="607" text-anchor="middle" font-size="13" font-weight="800" fill="#0F172A">Context Compilation Phase (82.5 Terms / 1k Chars)</text>
  </g>

  <!-- Inter-Stage Arrow 3 -> 4 -->
  <line x1="1382" y1="783" x2="1408" y2="783" stroke="#111827" stroke-width="2.6" marker-end="url(#arrow-solid)"/>

  <!-- ===================================================================== -->
  <!-- STAGE 4: PROTOCOL-NATIVE AGENT & PUBLISHING RUNTIME                   -->
  <!-- ===================================================================== -->
  <g transform="translate(1412, 472)">
    <rect x="0" y="0" width="404" height="622" rx="18" fill="#FFFFFF" stroke="#7C8590" stroke-width="2.5"/>
    <text x="202" y="28" text-anchor="middle" font-size="16.5" font-weight="800" fill="#0F172A">Stage 4: Protocol &amp; Publishing Runtime</text>
    <text x="202" y="47" text-anchor="middle" font-size="12" font-weight="600" fill="#475569">mcp_server.py · cli.py · obsidian.py · site/</text>

    <!-- Sub-frame 4A: Zero-Dependency Stdio MCP Server -->
    <rect x="16" y="60" width="372" height="194" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="81" font-size="13" font-weight="800" fill="#0F172A">Zero-Dependency Stdio MCP Server</text>

    <rect x="28" y="92" width="348" height="38" rx="7" fill="#FFFFFF" stroke="#111827" stroke-width="1.9"/>
    <text x="202" y="109" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A" font-family="'IBM Plex Mono',monospace">JSON-RPC 2.0 (NDJSON + Content-Length)</text>
    <text x="202" y="123" text-anchor="middle" font-size="9.6" fill="#475569">Claude Code · Codex · OpenCode · Cursor · Windsurf</text>

    <rect x="28" y="138" width="168" height="102" rx="7" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.5"/>
    <text x="112" y="156" text-anchor="middle" font-size="10.8" font-weight="800" fill="#1E3A8A">8 Deterministic Tools</text>
    <text x="38" y="173" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">• context_pack / search</text>
    <text x="38" y="189" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">• verify / compile_plan</text>
    <text x="38" y="205" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">• crystallize / scrub</text>
    <text x="38" y="221" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">• graph_neighbors</text>
    <text x="38" y="235" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">• status</text>

    <rect x="208" y="138" width="168" height="102" rx="7" fill="#F0FDFA" stroke="#0F766E" stroke-width="1.5"/>
    <text x="292" y="156" text-anchor="middle" font-size="10.8" font-weight="800" fill="#115E59">4 URI Resources</text>
    <text x="218" y="176" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">veriwiki://overview</text>
    <text x="218" y="194" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">veriwiki://index</text>
    <text x="218" y="212" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">veriwiki://schema</text>
    <text x="218" y="230" font-size="9.6" fill="#1E293B" font-family="'IBM Plex Mono',monospace">veriwiki://page/{{id}}</text>

    <line x1="202" y1="254" x2="202" y2="272" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 4B: Unified CLI & Closed-Loop Crystallization -->
    <rect x="16" y="276" width="372" height="140" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="297" font-size="13" font-weight="800" fill="#0F172A">Unified Python CLI &amp; Crystallize Loop</text>

    <rect x="28" y="308" width="348" height="42" rx="7" fill="#F8FAFC" stroke="#334155" stroke-width="1.6"/>
    <text x="202" y="326" text-anchor="middle" font-size="10.8" font-weight="700" fill="#0F172A" font-family="'IBM Plex Mono',monospace">veriwiki &lt;compile|verify|pack|benchmark&gt;</text>
    <text x="202" y="342" text-anchor="middle" font-size="9.6" fill="#475569">PEP 517/660 offline editable install · zero external deps</text>

    <rect x="28" y="358" width="348" height="46" rx="7" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
    <text x="202" y="376" text-anchor="middle" font-size="10.8" font-weight="800" fill="#065F46">Closed-Loop Crystallization → Stage 1</text>
    <text x="202" y="393" text-anchor="middle" font-size="9.6" fill="#047857">Scrubs secrets → writes wiki/ → updates index/log/Merkle DAG</text>

    <line x1="202" y1="416" x2="202" y2="434" stroke="#111827" stroke-width="2.0" marker-end="url(#arrow-solid)"/>

    <!-- Sub-frame 4C: Dual-Stack Human IDE & Static Web -->
    <rect x="16" y="438" width="372" height="146" rx="13" fill="#FFFFFF" stroke="#273449" stroke-width="2.0" stroke-dasharray="7 5"/>
    <text x="30" y="459" font-size="13" font-weight="800" fill="#0F172A">Dual-Stack Human IDE &amp; Static Web</text>

    <rect x="28" y="472" width="168" height="96" rx="8" fill="#FFFFFF" stroke="#111827" stroke-width="1.8"/>
    <text x="112" y="492" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Obsidian Local IDE</text>
    <text x="112" y="512" text-anchor="middle" font-size="9.8" fill="#334155">• .obsidian config</text>
    <text x="112" y="529" text-anchor="middle" font-size="9.8" fill="#334155">• Architecture Canvas</text>
    <text x="112" y="546" text-anchor="middle" font-size="9.8" fill="#334155">• Bases &amp; Backlinks</text>

    <rect x="208" y="472" width="168" height="96" rx="8" fill="#FFFFFF" stroke="#111827" stroke-width="1.8"/>
    <text x="292" y="492" text-anchor="middle" font-size="11" font-weight="800" fill="#0F172A">Quartz Static Site</text>
    <text x="292" y="512" text-anchor="middle" font-size="9.8" fill="#334155">• GitHub Pages CI/CD</text>
    <text x="292" y="529" text-anchor="middle" font-size="9.8" fill="#334155">• Interactive Graph</text>
    <text x="292" y="546" text-anchor="middle" font-size="9.8" fill="#065F46">• 0 Private Leaks Gate</text>

    <text x="202" y="607" text-anchor="middle" font-size="13" font-weight="800" fill="#0F172A">Agent &amp; Human Delivery Phase</text>
  </g>
</svg>
"""


def render_png(svg_path: Path, png_path: Path) -> None:
    """Render SVG to crisp high-DPI PNG on pure white via headless Google Chrome."""
    html_doc = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{
    margin: 0;
    padding: 0;
    background: #FFFFFF;
    overflow: hidden;
  }}
  .wrap {{
    display: inline-block;
    padding: 18px;
    background: #FFFFFF;
  }}
</style>
</head>
<body>
  <div class="wrap">{svg_path.read_text(encoding="utf-8")}</div>
</body>
</html>
"""
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "diagram.html"
        raw_shot = Path(tmp) / "raw.png"
        html_path.write_text(html_doc, encoding="utf-8")

        subprocess.run(
            [
                "/usr/bin/google-chrome",
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--hide-scrollbars",
                "--force-device-scale-factor=2",
                "--window-size=1960,1240",
                f"--screenshot={raw_shot}",
                f"file://{html_path}",
            ],
            check=True,
            capture_output=True,
        )

        img = Image.open(raw_shot).convert("RGB")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        diff = ImageChops.difference(img, bg)
        bbox = diff.getbbox()
        if bbox:
            pad = 28
            crop_box = (
                max(0, bbox[0] - pad),
                max(0, bbox[1] - pad),
                min(img.width, bbox[2] + pad),
                min(img.height, bbox[3] + pad),
            )
            img = img.crop(crop_box)
        img.save(png_path, format="PNG", optimize=True)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    svg_path = ASSETS_DIR / "veriwiki-framework.svg"
    png_path = ASSETS_DIR / "veriwiki-framework.png"
    svg_path.write_text(build_svg(), encoding="utf-8")
    render_png(svg_path, png_path)
    print(f"Wrote {svg_path} and {png_path} ({png_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
