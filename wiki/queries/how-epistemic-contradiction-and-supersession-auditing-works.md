---
title: "How Epistemic Contradiction and Supersession Auditing Works"
type: query
status: active
created: 2026-12-03
updated: 2026-12-03
confidence: EXTRACTED
tags:
  - query
  - epistemic-verification
  - contradiction
  - supersession
source_pages:
  - concepts/epistemic-contradiction-and-drift
---

# How Epistemic Contradiction and Supersession Auditing Works

## Question

How does `veriwiki verify` detect conflicting claims and outdated supersession references across Markdown pages?

## Answer

- EXTRACTED: During Stage 1 IR compilation, VeriWiki parses inline typed relations (`supports [[X]]`, `contradicts [[Y]]`, `supersedes [[Z]]`), frontmatter `superseded_by`, and structured `ClaimRecord` lines tagged with `EXTRACTED`, `INFERRED`, `AMBIGUOUS`, or `UNVERIFIED`.
- EXTRACTED: During Stage 2 verification (`src/veriwiki/verifier.py`), `_detect_epistemic_tensions` flags unacknowledged `contradicts` edges, dual-sign edges, unbalanced signed triangles ($u \to w$, $v \to w$, $u \leftrightarrow_{\text{contradicts}} v$), and opposing-polarity claims sharing $\ge 3$ topical terms on the same target entity.
- EXTRACTED: Simultaneously, `_detect_supersession_anomalies` flags `superseded_by` cycles, uncollapsed multi-hop chains ($A \to B \to C$), and active notes that cite a superseded page without linking its live replacement.

See [[epistemic-contradiction-and-drift]].
