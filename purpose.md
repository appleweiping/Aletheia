# Purpose

**VeriWiki** (`veriwiki`) is an open-source epistemic knowledge compiler and submodular context engine paired with a live, verified technical Markdown corpus.

## Primary Engineering & Research Domains

- epistemic compilation, incremental Merkle dependency graphs, and contradiction auditing
- submodular context optimization and provenance-verified RAG / LLM-Wiki hybrids
- large language models, language agents, and MCP tool protocols
- uncertainty quantification and calibration in LLM-based recommendation
- static documentation & knowledge-graph publishing architectures

## Design Priorities

1. **Verifiable provenance over fluent guesswork**: Every retrieved span binds to a live SHA-256 digest and safe repository path.
2. **Incremental efficiency**: Recompile only drifted dependencies while tracking transitive downstream impact.
3. **Epistemic honesty**: Surface `EXTRACTED`, `INFERRED`, `AMBIGUOUS`, and `UNVERIFIED` tiers alongside explicit counterpoints.
4. **Zero-dependency portability**: Run out of the box on Python 3.10+ across Linux, macOS, and Windows.
5. **Strict public/private isolation**: Enforce non-symlink confinement and pre-ingest secret scrubbing.
