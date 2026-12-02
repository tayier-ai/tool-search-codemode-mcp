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
        "description": "[NATURE : SCRIPT_PUR] Recherche un outil MCP dans la flotte par besoin. [CET OUTIL : tool_search_discover] (skill://36_tool_search_codemode_mcp/tools/tool_search_discover)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Besoin metier ou mots-cles (FR/EN)."},
                "limit": {"type": "integer", "default": 6},
                "server_filter": {"type": "string"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "tool_search_inspect_workflow",
        "description": "[NATURE : SCRIPT_PUR] Retourne le workflow et schéma complet d'un outil ou serveur. [CET OUTIL : tool_search_inspect_workflow] (skill://36_tool_search_codemode_mcp/tools/tool_search_inspect_workflow)",
        "inputSchema": {
            "type": "object",
            "properties": {"target": {"type": "string", "description": "Nom d'outil ou server_id."}},
            "required": ["target"],
        },
    },
    {
        "name": "tool_search_invoke",
        "description": "[NATURE : SCRIPT_PUR] Exécute un outil MCP découvert (proxy stdio). [CET OUTIL : tool_search_invoke] (skill://36_tool_search_codemode_mcp/tools/tool_search_invoke)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "server_id": {"type": "string"},
                "tool_name": {"type": "string"},
                "arguments": {"type": "object"},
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
                "python_script": {"type": "string", "description": "Script utilisant mcp.search/workflow/call et `result = ...`."},
                "timeout_sec": {"type": "integer", "default": 120},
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
