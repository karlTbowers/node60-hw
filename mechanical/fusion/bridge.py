#!/usr/bin/env python3
"""Run a Python script inside Autodesk Fusion through Fusion's local MCP server.

Fusion must be running with its MCP server on (Preferences > General > API > Fusion MCP Server, port 27182).
This speaks the server's own protocol (MCP over HTTP, the same endpoint Claude's Fusion connector uses), calls
its `fusion_mcp_execute` tool with featureType "script", and returns what the script printed.

    python3 mechanical/fusion/bridge.py script.py          # run any script (it must define run(_context))
    python3 mechanical/fusion/bridge.py script.py --ro     # read-only: Fusion refuses any change to the design

As a library: run(source, read_only=False) -> printed text; raises FusionError when the script fails.
"""
import json
import os
import sys
import urllib.request

URL = f"http://127.0.0.1:{os.environ.get('FUSION_MCP_PORT', '27182')}/mcp"


class FusionError(RuntimeError):
    pass


def _post(body, session=None):
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST", headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
        **({"MCP-Session-Id": session} if session else {})})
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            text = r.read().decode()
            sid = r.headers.get("MCP-Session-Id")
    except OSError as e:
        raise FusionError(f"no Fusion MCP server at {URL} ({e}): start Fusion and turn the server on in "
                          "Preferences > General > API > Fusion MCP Server") from e
    if text.startswith("event:") or text.startswith("data:"):          # an event stream: take the last data line
        text = [ln[5:].strip() for ln in text.splitlines() if ln.startswith("data:")][-1]
    return (json.loads(text) if text.strip() else None), sid


def isolated(source):
    """The script run in a namespace of its own. Fusion keeps one Python session for all scripts, and names left by
    earlier runs hid that model.py had lost five of its own (2026-12-12 to 2026-12-16)."""
    return f"def run(_context):\n    ns = {{'__name__': 'node60_script'}}\n    exec(compile({source!r}, 'node60_script', 'exec'), ns)\n    ns['run'](_context)\n"


def run(source, read_only=False):
    source = isolated(source)
    _, sid = _post({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "node60-mechanical", "version": "1"}}})
    _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
    obj = {"script": source, **({"readOnly": True} if read_only else {})}
    d, _ = _post({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "fusion_mcp_execute", "arguments": {"featureType": "script", "object": obj}}}, sid)
    if "error" in d:
        raise FusionError(f"MCP error: {d['error']}")
    out = []
    for c in d["result"].get("content", []):
        t = c.get("text", "")
        try:
            j = json.loads(t)
        except ValueError:
            out.append(t)
            continue
        if isinstance(j, dict):
            out.append(str(j.get("message", "")))
            if j.get("success") is False or j.get("error"):
                raise FusionError("\n".join(out + [str(j.get("error", ""))]).strip())
        else:
            out.append(t)
    if d["result"].get("isError"):
        raise FusionError("\n".join(out))
    return "\n".join(out)


if __name__ == "__main__":
    try:
        print(run(open(sys.argv[1]).read(), "--ro" in sys.argv))
    except FusionError as e:
        sys.exit(f"Fusion: {e}")
