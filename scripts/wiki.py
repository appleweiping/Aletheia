#!/usr/bin/env python3
"""Compatibility CLI shim forwarding `python scripts/wiki.py` to `aletheia.cli:main`."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from aletheia.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
