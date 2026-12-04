"""Static Codebase Causal Graph & Blast-Radius Analyzer for VeriWiki.

Extracts module symbols, import dependencies, and function call graphs from Python
and TypeScript/JavaScript source trees using pure standard-library AST / regex
analysis, enabling code-to-wiki blast-radius inspection without OS-bound paths.
"""
from __future__ import annotations

import ast
import re
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

SKIP_CODE_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build",
        ".quartz-build",
        ".wiki-tmp",
        "wiki",
        "raw",
    }
)

JS_IMPORT_RE = re.compile(
    r"""(?:import\s+.*?\s+from\s+|require\(\s*)['"]([^'"]+)['"]"""
)


def scan_codebase_graph(target_root: str | Path = ".") -> dict[str, Any]:
    """Scan Python and JS/TS source files into a module dependency & symbol graph."""
    root = Path(target_root).resolve()
    modules: dict[str, dict[str, Any]] = {}
    module_by_dotted: dict[str, str] = {}

    py_files: list[Path] = []
    js_files: list[Path] = []
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_CODE_DIRS for part in p.relative_to(root).parts):
            continue
        if not p.is_file():
            continue
        if p.suffix == ".py":
            py_files.append(p)
        elif p.suffix in {".ts", ".tsx", ".js", ".mjs"}:
            js_files.append(p)

    for p in py_files:
        rel = p.relative_to(root).as_posix()
        dotted = rel[:-3].replace("/", ".")
        if dotted.startswith("src."):
            dotted_short = dotted[4:]
            module_by_dotted[dotted_short] = rel
        if dotted.endswith(".__init__"):
            pkg = dotted[: -len(".__init__")]
            module_by_dotted[pkg] = rel
            if pkg.startswith("src."):
                module_by_dotted[pkg[4:]] = rel
        module_by_dotted[dotted] = rel

    for p in py_files:
        rel = p.relative_to(root).as_posix()
        src = p.read_text(encoding="utf-8", errors="ignore")
        classes: list[str] = []
        functions: list[str] = []
        raw_imports: list[str] = []
        try:
            tree = ast.parse(src, filename=rel)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(node.name)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        raw_imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    base = node.module or ""
                    if node.level > 0:
                        pkg_parts = rel[:-3].split("/")[:-1]
                        if pkg_parts and pkg_parts[0] == "src":
                            pkg_parts = pkg_parts[1:]
                        up = max(0, len(pkg_parts) - (node.level - 1))
                        prefix = ".".join(pkg_parts[:up])
                        full = f"{prefix}.{base}".strip(".") if base else prefix
                        if full:
                            raw_imports.append(full)
                        for alias in node.names:
                            cand = f"{full}.{alias.name}".strip(".")
                            raw_imports.append(cand)
                    elif base:
                        raw_imports.append(base)
                        for alias in node.names:
                            raw_imports.append(f"{base}.{alias.name}")
        except SyntaxError:
            pass

        resolved_deps: list[str] = []
        for imp in raw_imports:
            target_rel = module_by_dotted.get(imp)
            if target_rel and target_rel != rel and target_rel not in resolved_deps:
                resolved_deps.append(target_rel)

        modules[rel] = {
            "path": rel,
            "language": "python",
            "classes": sorted(set(classes)),
            "functions": sorted(set(functions)),
            "imports": sorted(resolved_deps),
            "lines": src.count("\n") + 1,
        }

    for p in js_files:
        rel = p.relative_to(root).as_posix()
        src = p.read_text(encoding="utf-8", errors="ignore")
        deps: list[str] = []
        for spec in JS_IMPORT_RE.findall(src):
            if spec.startswith("."):
                base_candidate = (p.parent / spec).resolve()
                for ext in ("", ".ts", ".tsx", ".js", ".mjs"):
                    cand = Path(str(base_candidate) + ext)
                    if cand.is_file():
                        try:
                            c_rel = cand.relative_to(root).as_posix()
                            if c_rel != rel and c_rel not in deps:
                                deps.append(c_rel)
                        except ValueError:
                            pass
        modules[rel] = {
            "path": rel,
            "language": "javascript/typescript",
            "classes": [],
            "functions": [],
            "imports": sorted(deps),
            "lines": src.count("\n") + 1,
        }

    reverse_deps: dict[str, set[str]] = defaultdict(set)
    for mod_path, info in modules.items():
        for dep in info["imports"]:
            reverse_deps[dep].add(mod_path)

    for mod_path, info in modules.items():
        info["imported_by"] = sorted(reverse_deps.get(mod_path, set()))

    return {
        "root": str(root),
        "module_count": len(modules),
        "edge_count": sum(len(m["imports"]) for m in modules.values()),
        "modules": dict(sorted(modules.items())),
    }


def compute_blast_radius(
    codegraph: dict[str, Any],
    module_query: str,
) -> dict[str, Any]:
    """Compute transitive downstream modules affected if `module_query` changes."""
    modules = codegraph.get("modules", {})
    target = None
    if module_query in modules:
        target = module_query
    else:
        matches = [m for m in modules if m.endswith(module_query) or module_query in m]
        if len(matches) == 1:
            target = matches[0]
        elif matches:
            target = sorted(matches, key=len)[0]
    if not target:
        raise ValueError(f"Module not found in codegraph: {module_query}")

    visited = {target: 0}
    queue = deque([target])
    waves: dict[int, list[str]] = defaultdict(list)
    while queue:
        cur = queue.popleft()
        d = visited[cur]
        for caller in modules[cur].get("imported_by", []):
            if caller not in visited:
                visited[caller] = d + 1
                waves[d + 1].append(caller)
                queue.append(caller)

    return {
        "module": target,
        "direct_dependents": modules[target].get("imported_by", []),
        "transitive_dependents": sorted(m for m, d in visited.items() if d > 0),
        "wavefronts": {str(k): sorted(v) for k, v in sorted(waves.items())},
        "blast_radius_size": len(visited) - 1,
    }
