#!/usr/bin/env python3
"""Session-start helper for Aletheia: event-driven L0 orientation injection."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WIKI = ROOT / "scripts" / "wiki.py"


def _run(*cmd_args: str) -> None:
    subprocess.run([sys.executable, str(WIKI), "--root", str(ROOT), *cmd_args], check=False)


def main() -> int:
    print("# Aletheia Session-Start Context\n")
    _run("status")
    print("\n---\n")
    _run("context", "L0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
