#!/usr/bin/env python3
"""Compatibility wrapper for `aletheia status`."""
from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from aletheia.cli import main  # noqa: E402

if __name__ == "__main__":
    main(["status", *sys.argv[1:]])
