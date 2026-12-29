#!/usr/bin/env python3
"""
Minimal zero-dependency stdio MCP Server wrapping pdfua_audit.py.
Exposes two read-only tools for AI coding agents (Claude Code, Cursor, Antigravity):
- audit_local_pdf(path): Pre-audit a local PDF file for PDF/UA-1 / ADA Title II / EU EAA blockers.
- audit_webpage_pdfs(url, max_pdfs): Discover and pre-audit downloadable PDFs linked on a public webpage.
"""
import json
import pathlib
import sys

from pdfua_audit import REMEDIATION_FOOTER, __version__, audit_pdf_file, scan_webpage_pdfs


def handle_request(req: dict) -> dict:
    rid = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "pdfua-audit-mcp", "version": __version__},
            },
        }
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "tools": [
                    {
                        "name": "audit_local_pdf",
                        "description": "Pre-audit a local PDF file for PDF/UA-1 (ISO 14289-1), ADA Title II, and EU EAA accessibility blockers.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"path": {"type": "string", "description": "Absolute path to a local PDF file"}},
                            "required": ["path"],
                        },
                    },
                    {
                        "name": "audit_webpage_pdfs",
                        "description": "Discover and pre-audit downloadable PDF links on a public webpage for ADA Title II / EU EAA accessibility blockers.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "url": {"type": "string", "description": "Public https:// webpage URL"},
                                "max_pdfs": {"type": "integer", "description": "Max PDFs to scan (1-5)", "default": 3},
                            },
                            "required": ["url"],
                        },
                    },
                ]
            },
        }
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "audit_local_pdf":
                res = audit_pdf_file(pathlib.Path(args["path"]))
                payload = {"result": res, "remediation": REMEDIATION_FOOTER if not res["precheck_pass"] else ""}
            elif name == "audit_webpage_pdfs":
                mx = max(1, min(5, int(args.get("max_pdfs", 3))))
                res = scan_webpage_pdfs(args["url"], max_pdfs=mx)
                has_fail = any((not r.get("precheck_pass", True)) for r in res if "error" not in r)
                payload = {"results": res, "remediation": REMEDIATION_FOOTER if has_fail else ""}
            else:
                return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}]},
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"isError": True, "content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}]},
            }

    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        req = json.loads(line)
        if req.get("id") is None and str(req.get("method", "")).startswith("notifications/"):
            continue
        resp = handle_request(req)
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
