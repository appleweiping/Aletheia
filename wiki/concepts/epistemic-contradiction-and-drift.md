---
title: "Epistemic Contradiction and Drift Verification"
type: concept
status: active
created: 2026-12-03
updated: 2026-12-03
confidence: EXTRACTED
tags:
  - epistemic-verification
  - contradiction-detection
  - belief-lifecycle
  - veriwiki
source_pages:
  - concepts/veriwiki-architecture
source_files:
  - src/veriwiki/verifier.py
---

# Epistemic Contradiction and Drift Verification

**Epistemic Contradiction and Drift Verification** elevates wiki linting from syntactic link checking to graph-theoretic belief auditing and corroboration-aware retention modeling.

depends-on [[veriwiki-architecture]]
extends [[llm-wiki]]

## Four Verification Passes

1. **Boundary & Symbol-Table Integrity**: Enforces zero broken or ambiguous wikilinks, full `wiki/index.md` registration, non-symlink confinement, private-layer leak blocking, and explicit `catalog_status == "fresh"` gating.
2. **Signed Graph & Claim Polarity Tension Audit**:
   - EXTRACTED: Audits `supports` ($+1$) and `contradicts` ($-1$) edges for dual-sign conflicts and unbalanced signed triangles ($u \to w$, $v \to w$, and $u \leftrightarrow_{\text{contradicts}} v$), plus cross-page `ClaimRecord` polarity divergence on shared subject entities.
3. **Supersession Chain & Stale Citation Audit**: Detects `superseded_by` cycles, uncollapsed multi-hop chains ($A \to B \to C$), and active pages citing superseded nodes without linking their canonical replacement.
4. **Multi-Source Corroboration Retention (`R(p, t)`)**:
   - EXTRACTED: Extends baseline Ebbinghaus decay by scaling page half-life $\tau_{\text{type}}(p)$ with independent source corroboration $k_{\text{ind}}(p)$ and non-hub inbound citations $d_{\text{cite}}(p)$:
     $$\tau_{\text{eff}}(p) = \tau_{\text{type}}(p)\cdot\big(1 + \alpha\ln(1 + k_{\text{ind}}(p)) + \beta\ln(1 + d_{\text{cite}}(p))\big)$$
     and weighting initial belief $c_0(p)$ from both numeric scores and qualitative taxonomy labels (`EXTRACTED` = 0.95, `INFERRED` = 0.80, `AMBIGUOUS` = 0.55, `UNVERIFIED` = 0.35).

## Counterpoints and Gaps

- INFERRED: High inbound citation degree correlates with foundational utility inside a curated wiki, but popular early hypotheses can still be wrong; explicit `contradicts` and `superseded_by` annotations therefore override citation reinforcement during retrieval ranking.
