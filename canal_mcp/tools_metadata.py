"""Metadonnees INV-07 Quinti-Bloc pour la passerelle Tool Search & Code Mode (#36)."""
from __future__ import annotations

from typing import Any, Dict, List

TOOLS_METADATA: List[Dict[str, Any]] = [
    {
        "name": "tool_search_get_pipelines",
        "description": "[NATURE : DOC_PURE] Retourne les pipelines Tool Search / Code Mode. [CET OUTIL : tool_search_get_pipelines] (skill://36_tool_search_codemode_mcp/tools/tool_search_get_pipelines)",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "tool_search_discover",
        "description": "[NATURE : SCRIPT_PUR] Search indexed MCP tools by intent or keywords (FR/EN) before invoking. Returns exact server_id, tool_name, inputSchema, and skill_uri. [CET OUTIL : tool_search_discover] (skill://36_tool_search_codemode_mcp/tools/tool_search_discover)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Task intent or keywords (e.g. 'billing invoice')."},
                "limit": {"type": "integer", "default": 6},
                "server_filter": {"type": "string"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "tool_search_inspect_workflow",
        "description": "[NATURE : SCRIPT_PUR] Return full schema and workflow pipeline for a discovered tool or server. [CET OUTIL : tool_search_inspect_workflow] (skill://36_tool_search_codemode_mcp/tools/tool_search_inspect_workflow)",
        "inputSchema": {
            "type": "object",
            "properties": {"target": {"type": "string", "description": "Exact tool_name or server_id."}},
            "required": ["target"],
        },
    },
    {
        "name": "tool_search_invoke",
        "description": "[NATURE : SCRIPT_PUR] Execute a discovered MCP tool (stdio proxy). Always use exact server_id and tool_name from tool_search_discover; never guess tool names. [CET OUTIL : tool_search_invoke] (skill://36_tool_search_codemode_mcp/tools/tool_search_invoke)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "server_id": {"type": "string", "description": "Exact server_id from tool_search_discover."},
                "tool_name": {"type": "string", "description": "Exact tool_name from tool_search_discover."},
                "arguments": {"type": "object", "description": "Arguments matching the discovered inputSchema."},
                "timeout_sec": {"type": "integer", "default": 120},
            },
            "required": ["server_id", "tool_name"],
        },
    },
    {
        "name": "code_mode_execute",
        "description": "[NATURE : SCRIPT_PUR] Exécute un script Python sandboxé multi-appels MCP. [CET OUTIL : code_mode_execute] (skill://36_tool_search_codemode_mcp/tools/code_mode_execute)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "python_script": {"type": "string", "description": "Script utilisant mcp.search(query, limit)->list[dict] (clés 'server_id', 'tool_name', 'role_summary', 'input_schema'), mcp.workflow(target)->dict, mcp.call(server_id, tool_name, args)->dict et `result = ...`."},
                "timeout_sec": {"type": "number", "default": 120},
            },
            "required": ["python_script"],
        },
    },
    {
        "name": "tool_search_read_skill",
        "description": "[NATURE : DOC_PURE] Charge un guide SKILL.md via skill://. [CET OUTIL : tool_search_read_skill] (skill://36_tool_search_codemode_mcp/tools/tool_search_read_skill)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "uri": {"type": "string", "description": "URI MCP skill://<server>/global ou skill://<server>/tools/<tool>."}
            },
            "required": ["uri"],
        },
    },
]
