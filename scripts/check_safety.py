#!/usr/bin/env python3
"""Cross-platform repository safety, secret, and public/private boundary scanner.

Replaces the legacy Windows-only `Test-PrePushSafety.ps1` with a zero-dependency
Python gate that runs identically on Linux, macOS, and Windows.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from veriwiki.verifier import PRIVATE_LEAK_PATTERNS  # noqa: E402

FORBIDDEN_PATH_PREFIXES = (
    "wiki-private/",
    "raw/private-",
    "raw/pdfs/",
    "raw/voice-notes/",
)

WORKSTATION_LEAK_RE = re.compile(
    r"(?i)(?:\b[CDG]:\\(?:Users|Research|devtools|agent-resources|AGENT_RESOURCE)\\[A-Za-z0-9_]|/(?:Users|home)/(?:admin|ajifang)/)"
)

BINARY_SKIP_SUFFIXES = frozenset(
    {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".woff", ".woff2"}
)


def list_candidate_files(root: Path, *, include_untracked: bool = True) -> list[Path]:
    cmd = ["git", "-C", str(root), "ls-files"]
    if include_untracked:
        cmd.extend(["--cached", "--others", "--exclude-standard"])
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out: list[Path] = []
    for line in res.stdout.splitlines():
        rel = line.strip()
        if rel:
            p = root / rel
            if p.is_file():
                out.append(p)
    return out


def scan_repository(root: Path, *, include_untracked: bool = True) -> list[str]:
    violations: list[str] = []
    files = list_candidate_files(root, include_untracked=include_untracked)
    for fpath in files:
        rel = fpath.relative_to(root).as_posix()
        if any(rel.startswith(pref) for pref in FORBIDDEN_PATH_PREFIXES):
            violations.append(f"{rel}: forbidden private path tracked")
            continue
        if fpath.suffix.casefold() in BINARY_SKIP_SUFFIXES:
            continue

        is_scanner_or_test = (
            rel
            in {
                "src/veriwiki/ir.py",
                "src/veriwiki/verifier.py",
                "src/veriwiki/benchmark.py",
                "scripts/check_safety.py",
                "scripts/test_context_pack.py",
            }
            or rel.startswith("tests/")
        )
        is_public_wiki = rel.startswith("wiki/")

        text = fpath.read_text(encoding="utf-8", errors="ignore")
        for kind, pat in PRIVATE_LEAK_PATTERNS:
            if kind in {"private_wiki_ref", "private_raw_ref"} and not is_public_wiki:
                continue
            if is_scanner_or_test and kind == "private_key_block":
                continue
            m = pat.search(text)
            if m:
                if is_scanner_or_test and "ABCDEFGHIJKLMNOP" in m.group(0):
                    continue
                violations.append(f"{rel}: {kind} ({m.group(0)[:36]})")
        if not is_scanner_or_test:
            wm = WORKSTATION_LEAK_RE.search(text)
            if wm:
                violations.append(f"{rel}: hardcoded workstation path ({wm.group(0)[:48]})")
    return violations


def main() -> None:
    parser = argparse.ArgumentParser(description="VeriWiki secret & boundary pre-push gate")
    parser.add_argument("--root", default=".")
    parser.add_argument("--tracked-only", action="store_true")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    violations = scan_repository(root, include_untracked=not args.tracked_only)
    if violations:
        print(f"Safety check FAILED ({len(violations)} violation(s)):", file=sys.stderr)
        for v in violations[:30]:
            print(f"  - {v}", file=sys.stderr)
        raise SystemExit(1)
    print("VeriWiki safety check passed (0 secret/private/workstation leaks).")


if __name__ == "__main__":
    main()
