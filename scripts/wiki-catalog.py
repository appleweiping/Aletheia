#!/usr/bin/env python3
"""Compatibility wrapper for `veriwiki compile`."""
from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from veriwiki.cli import main  # noqa: E402

if __name__ == "__main__":
    main(["compile", *sys.argv[1:]])
