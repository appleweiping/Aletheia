"""Zero-dependency PEP 517 & PEP 660 build backend for VeriWiki.

Allows `pip install .` and `pip install -e . --no-build-isolation` to succeed in
air-gapped, minimal, or sandboxed Python environments without requiring external
build packages such as `setuptools`, `wheel`, or `flit_core`.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
from pathlib import Path
import zipfile

NAME = "veriwiki"
VERSION = "1.0.0"
DIST_INFO = f"{NAME}-{VERSION}.dist-info"

METADATA = f"""Metadata-Version: 2.1
Name: {NAME}
Version: {VERSION}
Summary: VeriWiki: Provenance-Bound Incremental Epistemic Knowledge Compiler & Submodular Context Engine for AI Agents
Author: Weiping Yan
License: MIT
Requires-Python: >=3.10
"""

WHEEL_TEXT = """Wheel-Version: 1.0
Generator: veriwiki-pep517
Root-Is-Purelib: true
Tag: py3-none-any
"""

ENTRY_POINTS = """[console_scripts]
veriwiki = veriwiki.cli:main
"""


def _hash_bytes(data: bytes) -> str:
    digest = hashlib.sha256(data).digest()
    b64 = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return f"sha256={b64}"


def _write_wheel(wheel_path: Path, files: list[tuple[str, bytes]]) -> str:
    records: list[tuple[str, str, str]] = []
    with zipfile.ZipFile(wheel_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in files:
            zf.writestr(arcname, content)
            records.append((arcname, _hash_bytes(content), str(len(content))))

        rec_buf = io.StringIO()
        writer = csv.writer(rec_buf, lineterminator="\n")
        for row in records:
            writer.writerow(row)
        record_arc = f"{DIST_INFO}/RECORD"
        writer.writerow((record_arc, "", ""))
        zf.writestr(record_arc, rec_buf.getvalue().encode("utf-8"))
    return wheel_path.name


def get_requires_for_build_wheel(config_settings=None) -> list[str]:
    return []


def get_requires_for_build_editable(config_settings=None) -> list[str]:
    return []


def build_wheel(wheel_directory: str, config_settings=None, metadata_directory=None) -> str:
    root = Path(__file__).resolve().parent
    src_dir = root / "src"
    files: list[tuple[str, bytes]] = []
    for p in sorted((src_dir / "veriwiki").rglob("*.py")):
        rel = p.relative_to(src_dir).as_posix()
        files.append((rel, p.read_bytes()))

    readme = root / "README.md"
    meta = METADATA
    if readme.is_file():
        meta += "Description-Content-Type: text/markdown\n\n" + readme.read_text(encoding="utf-8")

    files.extend(
        [
            (f"{DIST_INFO}/METADATA", meta.encode("utf-8")),
            (f"{DIST_INFO}/WHEEL", WHEEL_TEXT.encode("utf-8")),
            (f"{DIST_INFO}/entry_points.txt", ENTRY_POINTS.encode("utf-8")),
        ]
    )
    out = Path(wheel_directory) / f"{NAME}-{VERSION}-py3-none-any.whl"
    return _write_wheel(out, files)


def build_editable(wheel_directory: str, config_settings=None, metadata_directory=None) -> str:
    root = Path(__file__).resolve().parent
    src_path = (root / "src").as_posix() + "\n"
    files: list[tuple[str, bytes]] = [
        (f"{NAME}.pth", src_path.encode("utf-8")),
        (f"{DIST_INFO}/METADATA", METADATA.encode("utf-8")),
        (f"{DIST_INFO}/WHEEL", WHEEL_TEXT.encode("utf-8")),
        (f"{DIST_INFO}/entry_points.txt", ENTRY_POINTS.encode("utf-8")),
    ]
    out = Path(wheel_directory) / f"{NAME}-{VERSION}-0.editable-py3-none-any.whl"
    return _write_wheel(out, files)
