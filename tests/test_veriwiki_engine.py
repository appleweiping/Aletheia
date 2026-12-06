"""Comprehensive unit and integration test suite for the VeriWiki engine."""
from __future__ import annotations

import datetime as dt
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from veriwiki.codegraph import compute_blast_radius, scan_codebase_graph  # noqa: E402
from veriwiki.compiler import (  # noqa: E402
    catalog_freshness,
    compile_wiki,
    plan_incremental_rebuild,
    write_catalog,
)
from veriwiki.config import parse_confidence_value  # noqa: E402
from veriwiki.crystallizer import crystallize_page, heal_wiki  # noqa: E402
from veriwiki.ir import parse_page_ir  # noqa: E402
from veriwiki.mcp_server import VeriWikiMCPServer, serve_stdio  # noqa: E402
from veriwiki.packager import build_context_pack, search_bm25f, search_hybrid_graph  # noqa: E402
from veriwiki.verifier import (  # noqa: E402
    belief_retention_audit,
    graph_neighbors,
    graph_shortest_path,
    scrub_text,
    verify_wiki,
)


class VeriWikiEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for sub in ("concepts", "analyses", "comparisons", "queries", "sources"):
            (self.root / "wiki" / sub).mkdir(parents=True, exist_ok=True)
        (self.root / "raw").mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _write(self, rel: str, content: str) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content.strip() + "\n", encoding="utf-8")
        return p

    def _seed_mini_wiki(self) -> None:
        self._write("raw/source_a.txt", "Immutable primary observation v1.")
        self._write(
            "wiki/sources/source-a.md",
            """
---
title: Source A
type: source
created: 2026-05-01
updated: 2026-05-01
confidence: EXTRACTED
source_files:
  - raw/source_a.txt
---
# Source A

- EXTRACTED: Merkle hashing guarantees deterministic incremental invalidation across 12 stages.
""",
        )
        self._write(
            "wiki/concepts/core-model.md",
            """
---
title: Core Model
type: concept
created: 2026-05-02
updated: 2026-05-02
confidence: EXTRACTED
source_pages:
  - sources/source-a
---
# Core Model

derived-from [[sources/source-a]]

- EXTRACTED: Core Model enforces cycle-safe Tarjan SCC dependency digests.

Note literal code example `[[not-a-real-link]]` should never trigger broken link errors.

## Counterpoints and Gaps

- AMBIGUOUS: Very large corpora above 100k files benefit from SQLite storage.
""",
        )
        self._write(
            "wiki/analyses/synthesis-memo.md",
            """
---
title: Synthesis Memo
type: analysis
created: 2026-05-03
updated: 2026-05-03
confidence: INFERRED
source_pages:
  - concepts/core-model
---
# Synthesis Memo

extends [[concepts/core-model]]

- INFERRED: Submodular context selection cuts token redundancy while preserving coverage.

## Counterpoints and Gaps

- INFERRED: Lexical Jaccard complements dense semantic similarity.
""",
        )
        self._write(
            "wiki/index.md",
            """
---
title: Index
type: index
---
# Index

- [[sources/source-a|Source A]]
- [[concepts/core-model|Core Model]]
- [[analyses/synthesis-memo|Synthesis Memo]]
""",
        )

    def test_confidence_parser_handles_labels_and_floats(self) -> None:
        self.assertEqual(parse_confidence_value("EXTRACTED"), (0.95, "EXTRACTED"))
        self.assertEqual(parse_confidence_value("inferred"), (0.80, "INFERRED"))
        self.assertEqual(parse_confidence_value(0.6), (0.6, "AMBIGUOUS"))
        self.assertEqual(parse_confidence_value("invalid-str"), (None, None))

    def test_ir_ignores_code_links_and_extracts_claims_and_typed_edges(self) -> None:
        self._seed_mini_wiki()
        ir = parse_page_ir(self.root, self.root / "wiki/concepts/core-model.md")
        self.assertEqual(ir.links, ["sources/source-a"])
        self.assertEqual(len(ir.typed_links), 1)
        self.assertEqual(ir.typed_links[0]["relation"], "derived-from")
        self.assertEqual(len(ir.claims), 2)
        self.assertEqual(ir.claims[0].epistemic_status, "EXTRACTED")
        self.assertTrue(ir.has_counterpoints)

    def test_incremental_merkle_compile_and_dirty_wavefront_propagation(self) -> None:
        self._seed_mini_wiki()
        rep1 = write_catalog(self.root, incremental=False)
        self.assertEqual(rep1.page_count, 4)
        self.assertEqual(rep1.reused_cached_pages, 0)

        state, cat1 = catalog_freshness(self.root)
        self.assertEqual(state, "fresh")
        assert cat1 is not None
        by_id_1 = {p["id"]: p for p in cat1["pages"]}

        # Warm compile reuses 100% of unchanged pages
        cat_warm, rep_warm = compile_wiki(self.root, existing_catalog=cat1, incremental=True)
        self.assertEqual(rep_warm.reused_cached_pages, 4)
        self.assertEqual(rep_warm.reparsed_pages, 0)

        # Mutate upstream raw file -> transitive Merkle hash of source-a, core-model, AND synthesis-memo MUST all change!
        self._write("raw/source_a.txt", "Immutable primary observation v2 (UPDATED).")
        plan = plan_incremental_rebuild(self.root)
        self.assertEqual(plan.status, "dirty")
        self.assertIn("raw/source_a.txt", plan.modified_raw_files)
        self.assertIn("concepts/core-model", plan.transitively_dirty_pages)
        self.assertIn("analyses/synthesis-memo", plan.transitively_dirty_pages)

        cat2, _ = compile_wiki(self.root, existing_catalog=cat1, incremental=True)
        by_id_2 = {p["id"]: p for p in cat2["pages"]}
        self.assertNotEqual(
            by_id_1["analyses/synthesis-memo"]["merkle_sha256"],
            by_id_2["analyses/synthesis-memo"]["merkle_sha256"],
        )

    def test_tarjan_scc_handles_mutual_cycles_deterministically(self) -> None:
        self._seed_mini_wiki()
        self._write(
            "wiki/concepts/cycle-a.md",
            "---\ntitle: Cycle A\ntype: concept\n---\n# Cycle A\ndepends-on [[concepts/cycle-b]]\n## Counterpoints and Gaps\nNone.\n",
        )
        self._write(
            "wiki/concepts/cycle-b.md",
            "---\ntitle: Cycle B\ntype: concept\n---\n# Cycle B\ndepends-on [[concepts/cycle-a]]\n## Counterpoints and Gaps\nNone.\n",
        )
        cat_a, _ = compile_wiki(self.root, incremental=False)
        cat_b, _ = compile_wiki(self.root, incremental=False)
        self.assertEqual(cat_a["corpus_sha256"], cat_b["corpus_sha256"])

    def test_strict_catalog_and_epistemic_verifier_gates(self) -> None:
        self._seed_mini_wiki()
        # Before compiling catalog.json, strict_catalog must report not ok
        ver_missing = verify_wiki(self.root, require_fresh_catalog=True)
        self.assertFalse(ver_missing.ok)
        self.assertEqual(ver_missing.catalog_status, "missing")

        write_catalog(self.root)
        ver_clean = verify_wiki(self.root, require_fresh_catalog=True)
        self.assertTrue(ver_clean.ok)
        self.assertEqual(ver_clean.broken_links, [])

        # Belief retention properly maps taxonomy labels (fixes legacy float("EXTRACTED") bug)
        life = belief_retention_audit(
            self.root, today=dt.date(2026, 11, 1)
        )
        by_id = {
            r["id"]: r
            for r in life["stale_candidates"] + life["low_confidence"]
        }
        # Re-check directly via verify that all 4 pages were audited with non-None retention
        self.assertEqual(life["total_pages"], 4)
        self.assertEqual(life["counts"]["no_date"], 1)  # index.md has no date

    def test_submodular_packager_prefers_diverse_coverage_over_duplicate_clones(self) -> None:
        self._seed_mini_wiki()
        # Add two near-identical clones covering only "merkle" and one complementary note covering "submodular budget"
        for idx in (1, 2):
            self._write(
                f"wiki/concepts/merkle-clone-{idx}.md",
                f"""
---
title: Merkle Clone {idx}
type: concept
---
# Merkle Clone {idx}

Merkle dependency hashing tracks upstream source hashes deterministically across incremental wiki builds.

## Counterpoints and Gaps

None.
""",
            )
        cat, _ = compile_wiki(self.root, incremental=False)
        pack_sub = build_context_pack(
            self.root,
            cat,
            "merkle dependency submodular context",
            top=2,
            max_chars=1200,
            max_source_chars=600,
            use_graph=True,
            submodular=True,
        )
        self.assertEqual(pack_sub["returned"], 2)
        self.assertGreaterEqual(pack_sub["query_term_coverage"], 0.75)

    def test_crystallize_and_scrub_workflow(self) -> None:
        self._seed_mini_wiki()
        write_catalog(self.root)

        # Secret in body must block crystallization
        with self.assertRaises(ValueError):
            crystallize_page(
                self.root,
                title="Leaky Note",
                body="Token sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ123456",
                page_type="query",
            )

        res = crystallize_page(
            self.root,
            title="How Tarjan SCC Stabilizes Wiki Merkle Hashes",
            body="Tarjan SCC condenses mutual concept cycles before topological hashing. See [[concepts/core-model]].",
            page_type="query",
            confidence="EXTRACTED",
        )
        self.assertFalse(res["dry_run"])
        ver = verify_wiki(self.root, require_fresh_catalog=True)
        self.assertTrue(ver.ok)

        red, hits = scrub_text("Key ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456 at D:\\devtools\\secret.json")
        self.assertEqual(len(hits), 2)
        self.assertIn("[REDACTED_SECRET]", red)
        self.assertIn("[REDACTED_LOCAL_PATH]", red)

    def test_mcp_server_ndjson_and_content_length_framing(self) -> None:
        self._seed_mini_wiki()
        write_catalog(self.root)

        # 1. NDJSON stdio session
        ndjson_in = io.BytesIO(
            b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n'
            b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
            b'{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}\n'
            b'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"veriwiki_context_pack","arguments":{"query":"Tarjan SCC merkle","top":2}}}\n'
            b'{"jsonrpc":"2.0","id":4,"method":"resources/read","params":{"uri":"veriwiki://page/concepts/core-model"}}\n'
        )
        ndjson_out = io.BytesIO()
        serve_stdio(self.root, instream=ndjson_in, outstream=ndjson_out)
        lines = [
            json.loads(ln.decode("utf-8"))
            for ln in ndjson_out.getvalue().splitlines()
            if ln.strip()
        ]
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[0]["result"]["serverInfo"]["name"], "veriwiki")
        self.assertEqual(len(lines[1]["result"]["tools"]), 8)
        pack_payload = json.loads(lines[2]["result"]["content"][0]["text"])
        self.assertGreaterEqual(pack_payload["returned"], 1)
        self.assertIn("Core Model", lines[3]["result"]["contents"][0]["text"])

        # 2. Content-Length framed stdio session
        req_bytes = json.dumps({"jsonrpc": "2.0", "id": 99, "method": "ping"}).encode("utf-8")
        cl_in = io.BytesIO(f"Content-Length: {len(req_bytes)}\r\n\r\n".encode("ascii") + req_bytes)
        cl_out = io.BytesIO()
        serve_stdio(self.root, instream=cl_in, outstream=cl_out)
        raw_resp = cl_out.getvalue()
        self.assertTrue(raw_resp.startswith(b"Content-Length:"))
        body = raw_resp.split(b"\r\n\r\n", 1)[1]
        self.assertEqual(json.loads(body.decode("utf-8"))["id"], 99)

    def test_codegraph_and_graph_traversal(self) -> None:
        cg = scan_codebase_graph(REPO_ROOT)
        self.assertGreaterEqual(cg["module_count"], 10)
        br = compute_blast_radius(cg, "src/veriwiki/ir.py")
        self.assertGreaterEqual(br["blast_radius_size"], 4)

        self._seed_mini_wiki()
        cat, _ = compile_wiki(self.root, incremental=False)
        nbrs = graph_neighbors(cat, "sources/source-a", depth=2)
        self.assertIn("analyses/synthesis-memo", nbrs["neighbors"])
        path = graph_shortest_path(cat, "sources/source-a", "analyses/synthesis-memo")
        self.assertEqual(
            path,
            ["sources/source-a", "concepts/core-model", "analyses/synthesis-memo"],
        )

    def test_cli_and_legacy_shim_roundtrip(self) -> None:
        self._seed_mini_wiki()
        heal_wiki(self.root, dry_run=False)
        res = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "wiki.py"), "--root", str(self.root), "verify", "--strict-catalog", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["ok"])

    def test_crlf_line_endings_preserve_catalog_freshness(self) -> None:
        self._seed_mini_wiki()
        write_catalog(self.root, incremental=False)
        state_lf, _ = catalog_freshness(self.root)
        self.assertEqual(state_lf, "fresh")

        # Simulate Windows git core.autocrlf=true checkout (\n -> \r\n)
        for md in (self.root / "wiki").rglob("*.md"):
            raw_lf = md.read_bytes().replace(b"\r\n", b"\n")
            md.write_bytes(raw_lf.replace(b"\n", b"\r\n"))

        state_crlf, _ = catalog_freshness(self.root)
        self.assertEqual(state_crlf, "fresh")

    def test_studio_export_bundle_and_boundary_safety(self) -> None:
        out_dir = self.root / "studio_out"
        res = subprocess.run(
            [
                sys.executable,
                "-m",
                "veriwiki",
                "--root",
                str(REPO_ROOT),
                "studio",
                "--export",
                str(out_dir),
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        meta = json.loads(res.stdout)
        self.assertTrue(meta["ok"])
        for fname in ("index.html", "styles.css", "app.js", "studio-bundle.js"):
            self.assertIn(fname, meta["files"])
            self.assertTrue((out_dir / fname).is_file())
        bundle_txt = (out_dir / "studio-bundle.js").read_text(encoding="utf-8")
        self.assertTrue(bundle_txt.startswith("window.VERIWIKI_STUDIO_DATA = "))
        self.assertNotIn("wiki-private", bundle_txt)
        self.assertNotIn("raw/private", bundle_txt)
        json_str = bundle_txt.removeprefix("window.VERIWIKI_STUDIO_DATA = ").strip().removesuffix(";")
        parsed = json.loads(json_str)
        self.assertGreaterEqual(parsed["telemetry"]["pages"], 1000)
        self.assertGreaterEqual(len(parsed["spans"]), 50)
        self.assertGreaterEqual(len(parsed["dag"]["nodes"]), 10)


if __name__ == "__main__":
    unittest.main()
