"""Stage 4A: Native Zero-Dependency Model Context Protocol (MCP) Stdio Server.

Implements JSON-RPC 2.0 over stdio supporting both newline-delimited JSON-RPC
(MCP 2024-11-05 / 2025-03-26 stdio transport) and `Content-Length` framed
messages, requiring zero external runtime dependencies.

Exposed MCP Tools:
  - `aletheia_status`          — Corpus scale, catalog freshness, and health summary
  - `aletheia_search`          — BM25F + Hub-Penalized Typed-PPR hybrid search
  - `aletheia_context_pack`    — Budgeted Submodular `[W1..Wk]` evidence pack
  - `aletheia_verify`          — Epistemic tension, supersession, link & leak audit
  - `aletheia_compile_plan`    — Incremental Merkle DAG dirty-propagation plan
  - `aletheia_graph_neighbors` — Typed knowledge-graph neighborhood & shortest path
  - `aletheia_crystallize`     — Promote verified knowledge into durable `wiki/`
  - `aletheia_scrub`           — Privacy & secret preflight check

Exposed MCP Resources:
  - `aletheia://overview`
  - `aletheia://index`
  - `aletheia://schema`
  - `aletheia://page/{page_id}`
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, BinaryIO

from . import __version__
from .compiler import load_catalog, plan_incremental_rebuild
from .crystallizer import build_health_report, crystallize_page
from .ir import read_text, resolve_root
from .packager import (
    build_context_pack,
    build_l3_page_pack,
    search_bm25f,
    search_hybrid_graph,
)
from .verifier import (
    graph_neighbors,
    graph_shortest_path,
    graph_stats,
    scrub_text,
    verify_wiki,
)

MCP_PROTOCOL_VERSION = "2024-11-05"

MCP_TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "aletheia_status",
        "description": "Return Aletheia corpus telemetry, catalog freshness, claim/edge counts, and verification summary.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "aletheia_search",
        "description": "Search the compiled Aletheia knowledge graph using BM25F and optional Hub-Penalized Typed Personalized PageRank.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query string."},
                "top": {"type": "integer", "default": 8, "minimum": 1, "maximum": 50},
                "graph": {
                    "type": "boolean",
                    "default": True,
                    "description": "Enable Typed-PPR graph expansion.",
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "aletheia_context_pack",
        "description": "Compile a strictly budgeted, submodular, SHA-256 rebound evidence pack ([W1..Wk]) with epistemic warnings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Question or topic to ground."},
                "top": {"type": "integer", "default": 6, "minimum": 1, "maximum": 20},
                "max_chars": {"type": "integer", "default": 8000, "minimum": 200},
                "max_source_chars": {"type": "integer", "default": 2000, "minimum": 80},
                "graph": {"type": "boolean", "default": True},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "aletheia_verify",
        "description": "Run static + epistemic verification (broken/ambiguous links, privacy leaks, contradiction tensions, supersession chains).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "require_fresh_catalog": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "aletheia_compile_plan",
        "description": "Inspect the Merkle Dependency DAG and compute incremental dirty-propagation rebuild wavefronts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "drift_lag_days": {"type": "integer", "default": 30, "minimum": 1},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "aletheia_graph_neighbors",
        "description": "Inspect typed graph statistics, k-hop semantic neighbors of a page, or shortest path between two pages.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "page": {"type": "string", "description": "Source page ID or title (omit for global graph stats)."},
                "target": {"type": "string", "description": "Optional destination page ID/title for shortest path."},
                "depth": {"type": "integer", "default": 1, "minimum": 1, "maximum": 4},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "aletheia_crystallize",
        "description": "Crystallize a verified answer, analysis, or comparison into a durable `wiki/` page and update the index, log, and catalog.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "body": {"type": "string"},
                "type": {
                    "type": "string",
                    "enum": [
                        "query",
                        "analysis",
                        "comparison",
                        "concept",
                        "topic",
                        "synthesis",
                        "synthesis-session",
                        "timeline",
                    ],
                    "default": "query",
                },
                "tags": {"type": "array", "items": {"type": "string"}},
                "sources": {"type": "array", "items": {"type": "string"}},
                "confidence": {
                    "type": "string",
                    "enum": ["EXTRACTED", "INFERRED", "AMBIGUOUS", "UNVERIFIED"],
                    "default": "INFERRED",
                },
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["title", "body"],
            "additionalProperties": False,
        },
    },
    {
        "name": "aletheia_scrub",
        "description": "Scan candidate text for API keys, credentials, private keys, and local workstation paths.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
]


class AletheiaMCPServer:
    """Deterministic MCP request dispatcher bound to an Aletheia repository root."""

    def __init__(self, root: str | Path = ".") -> None:
        self.root = resolve_root(root)

    def handle_request(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method", "")
        req_id = message.get("id")
        params = message.get("params") or {}

        # Notifications carry no `id` and expect no response frame
        if req_id is None:
            return None

        try:
            if method == "initialize":
                result = {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                    },
                    "serverInfo": {
                        "name": "aletheia",
                        "version": __version__,
                    },
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": MCP_TOOLS_SPEC}
            elif method == "tools/call":
                result = self._call_tool(
                    str(params.get("name", "")),
                    params.get("arguments") or {},
                )
            elif method == "resources/list":
                result = {"resources": self._list_resources()}
            elif method == "resources/templates/list":
                result = {
                    "resourceTemplates": [
                        {
                            "uriTemplate": "aletheia://page/{page_id}",
                            "name": "Aletheia Compiled Page",
                            "mimeType": "text/markdown",
                            "description": "Read any public compiled page in `wiki/` by canonical ID or stem.",
                        }
                    ]
                }
            elif method == "resources/read":
                result = self._read_resource(str(params.get("uri", "")))
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method not found: {method}",
                    },
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        try:
            if name == "aletheia_status":
                payload: Any = build_health_report(self.root)
            elif name == "aletheia_search":
                catalog, _ = load_catalog(self.root)
                q = str(args["query"])
                top = int(args.get("top", 8))
                if args.get("graph", True):
                    payload = search_hybrid_graph(catalog, q, top=top)
                else:
                    payload = search_bm25f(catalog, q, top=top)
            elif name == "aletheia_context_pack":
                catalog, state = load_catalog(self.root)
                pack = build_context_pack(
                    self.root,
                    catalog,
                    str(args["query"]),
                    top=int(args.get("top", 6)),
                    max_chars=int(args.get("max_chars", 8000)),
                    max_source_chars=int(args.get("max_source_chars", 2000)),
                    use_graph=bool(args.get("graph", True)),
                    submodular=True,
                )
                pack["catalog"] = state
                payload = pack
            elif name == "aletheia_verify":
                rep = verify_wiki(
                    self.root,
                    require_fresh_catalog=bool(args.get("require_fresh_catalog", False)),
                )
                payload = rep.to_dict()
            elif name == "aletheia_compile_plan":
                plan = plan_incremental_rebuild(
                    self.root,
                    drift_lag_days=int(args.get("drift_lag_days", 30)),
                )
                payload = plan.to_dict()
            elif name == "aletheia_graph_neighbors":
                catalog, _ = load_catalog(self.root)
                src = args.get("page")
                dst = args.get("target")
                if src and dst:
                    payload = {"path": graph_shortest_path(catalog, str(src), str(dst))}
                elif src:
                    payload = graph_neighbors(
                        catalog, str(src), depth=int(args.get("depth", 1))
                    )
                else:
                    payload = graph_stats(catalog)
            elif name == "aletheia_crystallize":
                payload = crystallize_page(
                    self.root,
                    title=str(args["title"]),
                    body=str(args["body"]),
                    page_type=str(args.get("type", "query")),
                    tags=list(args.get("tags") or []),
                    sources=list(args.get("sources") or []),
                    confidence=str(args.get("confidence", "INFERRED")),
                    dry_run=bool(args.get("dry_run", False)),
                )
            elif name == "aletheia_scrub":
                redacted, findings = scrub_text(str(args["text"]))
                payload = {
                    "clean": len(findings) == 0,
                    "finding_count": len(findings),
                    "findings": findings,
                    "redacted_text": redacted,
                }
            else:
                return {
                    "isError": True,
                    "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
                }
            return {
                "isError": False,
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(payload, ensure_ascii=False, indent=2),
                    }
                ],
            }
        except Exception as exc:
            return {
                "isError": True,
                "content": [{"type": "text", "text": f"Tool error ({name}): {exc}"}],
            }

    def _list_resources(self) -> list[dict[str, Any]]:
        return [
            {
                "uri": "aletheia://overview",
                "name": "Aletheia Overview",
                "mimeType": "text/markdown",
                "description": "High-level architecture and domain overview of the wiki.",
            },
            {
                "uri": "aletheia://index",
                "name": "Aletheia Master Index",
                "mimeType": "text/markdown",
                "description": "Human-readable master catalog of public wiki pages.",
            },
            {
                "uri": "aletheia://schema",
                "name": "Aletheia Epistemic Schema",
                "mimeType": "text/markdown",
                "description": "Authoritative object taxonomy, confidence markers, and relation rules.",
            },
        ]

    def _read_resource(self, uri: str) -> dict[str, Any]:
        if uri == "aletheia://overview":
            txt = read_text(self.root / "wiki" / "overview.md")
        elif uri == "aletheia://index":
            txt = read_text(self.root / "wiki" / "index.md")
        elif uri == "aletheia://schema":
            txt = read_text(self.root / ".wiki-schema.md")
        elif uri.startswith("aletheia://page/"):
            pid = uri[len("aletheia://page/") :].strip("/")
            txt = build_l3_page_pack(self.root, pid)
        else:
            raise ValueError(f"Unsupported resource URI: {uri}")
        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": "text/markdown",
                    "text": txt,
                }
            ]
        }


def serve_stdio(
    root: str | Path = ".",
    *,
    instream: BinaryIO | None = None,
    outstream: BinaryIO | None = None,
) -> None:
    """Run the MCP JSON-RPC 2.0 loop over stdio (auto-detects framing style)."""
    reader = instream if instream is not None else sys.stdin.buffer
    writer = outstream if outstream is not None else sys.stdout.buffer
    server = AletheiaMCPServer(root)

    while True:
        first_line = reader.readline()
        if not first_line:
            break
        stripped = first_line.strip()
        if not stripped:
            continue

        use_content_length = stripped.lower().startswith(b"content-length:")
        if use_content_length:
            length = int(stripped.split(b":", 1)[1].strip())
            # Consume remaining headers up to blank line
            while True:
                hdr = reader.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body_bytes = reader.read(length)
            if not body_bytes:
                break
        else:
            body_bytes = stripped

        try:
            msg = json.loads(body_bytes.decode("utf-8"))
        except ValueError:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
            _write_frame(writer, err, content_length=use_content_length)
            continue

        resp = server.handle_request(msg)
        if resp is not None:
            _write_frame(writer, resp, content_length=use_content_length)


def _write_frame(
    writer: BinaryIO, payload: dict[str, Any], *, content_length: bool = False
) -> None:
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if content_length:
        header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
        writer.write(header + encoded)
    else:
        writer.write(encoded + b"\n")
    writer.flush()
