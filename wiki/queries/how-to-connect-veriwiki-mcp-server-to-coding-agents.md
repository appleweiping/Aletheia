---
title: "How to Connect VeriWiki MCP Server to Coding Agents"
type: query
status: active
created: 2026-12-03
updated: 2026-12-03
confidence: EXTRACTED
tags:
  - query
  - mcp
  - claude-code
  - codex
  - opencode
source_pages:
  - concepts/veriwiki-architecture
  - entities/veriwiki
---

# How to Connect VeriWiki MCP Server to Coding Agents

## Question

How do Claude Code, Codex, OpenCode, Cursor, or Windsurf connect to **VeriWiki** without installing external SDK dependencies?

## Answer

- EXTRACTED: `veriwiki mcp --root /path/to/repo` (`src/veriwiki/mcp_server.py`) implements a pure standard-library JSON-RPC 2.0 server over `stdio`, auto-detecting both newline-delimited JSON-RPC (MCP 2024-11-05+) and `Content-Length` framed transports.
- EXTRACTED: Register the server in `.mcp.json`, `claude_desktop_config.json`, `.codex/config.toml`, or Cursor MCP settings pointing to `veriwiki` (or `python3 -m veriwiki`) with arguments `["mcp", "--root", "."]`.
- EXTRACTED: Agents immediately gain 8 deterministic tools (`veriwiki_status`, `veriwiki_search`, `veriwiki_context_pack`, `veriwiki_verify`, `veriwiki_compile_plan`, `veriwiki_graph_neighbors`, `veriwiki_crystallize`, `veriwiki_scrub`) and 4 Markdown resources (`veriwiki://overview`, `veriwiki://index`, `veriwiki://schema`, `veriwiki://page/{page_id}`).

See [[veriwiki]] and [[veriwiki-architecture]].
