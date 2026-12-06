#!/usr/bin/env python3
"""Session-end helper for Aletheia: advisory crystallization check."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _changed_files() -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    return [line[3:].strip() for line in result.stdout.splitlines() if line.strip()]


def main() -> int:
    changed = _changed_files()
    wiki_changed = [f for f in changed if f.startswith("wiki/") and f.endswith(".md")]
    print("# Aletheia Session-End Crystallize Check\n")
    if not wiki_changed:
        print("- No wiki/ markdown changes this session; nothing to crystallize.")
        return 0
    print("- Consider preserving reusable outcomes with:")
    print('    aletheia crystallize --title "<title>" --type query --from-file <notes.md>')
    print(f"- Changed wiki/ pages this session ({len(wiki_changed)}):")
    for path in wiki_changed[:20]:
        print(f"  - {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
