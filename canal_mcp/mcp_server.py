"""Serveur MCP JSON-RPC 2.0 stdio passerelle Tool Search & Code Mode (#36)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

TOOL_ROOT = Path(__file__).resolve().parents[1]
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))

from canal_mcp.tools_metadata import TOOLS_METADATA
from canal_sdk_cli.sdk import ToolSearchCodeModeSdk


class ToolSearchMcpDispatcher:
    """Routeur JSON-RPC 2.0 conforme INV-00 (preserve req_id, zero stub silencieux)."""

    def __init__(self, sdk: Optional[ToolSearchCodeModeSdk] = None):
        self.sdk = sdk or ToolSearchCodeModeSdk()

    def _run_tool(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if name == "tool_search_get_pipelines":
            return {
                "status": "OK",
                "server": "36_tool_search_codemode_mcp",
                "pipelines": {
                    "discover_and_invoke": [
                        "tool_search_discover",
                        "tool_search_inspect_workflow",
                        "tool_search_invoke",
                    ],
                    "codemode_orchestration": [
                        "tool_search_discover",
                        "tool_search_inspect_workflow",
                        "code_mode_execute",
                    ],
                },
                "fleet_summary": self.sdk.ping(),
            }
        if name == "tool_search_discover":
            return self.sdk.search_tools(
                query=str(args["query"]),
                limit=int(args.get("limit", 6)),
                server_filter=args.get("server_filter"),
            )
        if name == "tool_search_inspect_workflow":
            return self.sdk.inspect_workflow(str(args["target"]))
        if name in ("tool_search_invoke", "tool_search_invoke_mcp_tool"):
            return self.sdk.invoke_tool(
                server_id=str(args["server_id"]),
                tool_name=str(args["tool_name"]),
                arguments=dict(args.get("arguments") or {}),
                timeout_sec=int(args.get("timeout_sec", 120)),
            )
        if name == "code_mode_execute":
            return self.sdk.execute_codemode(
                python_script=str(args["python_script"]),
                timeout_sec=float(args.get("timeout_sec", 120)),
            )
        if name == "tool_search_read_skill":
            return self.sdk.read_skill(str(args["uri"]))
        return {"status": "UNSUPPORTED_ACTION", "error": f"Outil inconnu: {name}"}

    def handle_message(self, msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        method = msg.get("method")
        req_id = msg.get("id")
        if method == "notifications/initialized" or req_id is None:
            return None
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {},
                        "resources": {"subscribe": False, "listChanged": False},
                        # Extension Skills over MCP (partielle : skills/list + skills/get,
                        # pas de resources/directory/read, négociation via initialize et non server/discover).
                        "extensions": {"io.modelcontextprotocol/skills": {"directoryRead": False}},
                    },
                    "serverInfo": {"name": "36-tool-search-codemode", "version": "1.3.1"},
                    "instructions": self.sdk.fleet_directory_summary(),
                },
            }
        if method == "skills/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": self.sdk.list_skills()}
        if method == "skills/get":
            uri = str((msg.get("params") or {}).get("uri", ""))
            entry = self.sdk.get_skill(uri)
            if entry is None:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": f"Skill not found: {uri}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": entry}
        if method == "resources/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": self.sdk.list_resources()}
        if method == "resources/read":
            params = msg.get("params") or {}
            uri = str(params.get("uri", ""))
            skill_res = self.sdk.read_skill(uri)
            if skill_res.get("status") != "OK":
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": skill_res.get("error", "Resource not found")}}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [{"uri": uri, "mimeType": "text/markdown", "text": skill_res.get("text", "")}]
                },
            }
        if method == "tools/list":
            directory = self.sdk.fleet_directory_summary()
            tools = []
            for t in TOOLS_METADATA:
                item = dict(t)
                if item.get("name") == "tool_search_discover":
                    item["description"] = f"{item['description']} | {directory}"
                tools.append(item)
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}
        if method == "tools/call":
            params = msg.get("params") or {}
            name = str(params.get("name", ""))
            args = params.get("arguments") or {}
            try:
                result = self._run_tool(name, args)
                is_err = result.get("status") == "UNSUPPORTED_ACTION"
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                        "isError": is_err,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps({"status": "ERROR", "error": str(exc)})}],
                        "isError": True,
                    },
                }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Methode non supportee: {method}"},
        }


def run_stdio_server() -> None:
    dispatcher = ToolSearchMcpDispatcher()
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = dispatcher.handle_message(payload)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main() -> None:
    run_stdio_server()


if __name__ == "__main__":
    main()
