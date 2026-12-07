"""Use Case 3 : Routage dynamique d'un appel MCP apres decouverte Tool Search (avec auto-reparation)."""
from __future__ import annotations

from typing import Any, Dict, Optional, Set

from core.application.discover_tools_usecase import DiscoverToolsUseCase
from core.domain.ports import IFleetCatalogPort, IMcpProxyPort


class InvokeMcpToolUseCase:
    """Valide l'existence du serveur/outil puis execute l'appel via le proxy stdio."""

    def __init__(
        self,
        catalog_port: IFleetCatalogPort,
        proxy_port: IMcpProxyPort,
        discover_uc: Optional[DiscoverToolsUseCase] = None,
        read_skills: Optional[Set[str]] = None,
    ):
        self._catalog = catalog_port
        self._proxy = proxy_port
        self._discover = discover_uc or DiscoverToolsUseCase(catalog_port)
        self._read_skills = read_skills

    def _suggest_recovery(self, server_id: str, tool_name: str) -> Dict[str, Any]:
        hits = self._discover.execute(query=f"{server_id} {tool_name}", limit=3).hits
        suggestions = [
            {
                "server_id": h.server_id,
                "tool_name": h.tool_name,
                "description": h.role_summary,
                "required_args": list((h.input_schema or {}).get("required") or []),
                "inputSchema": h.input_schema,
                "skill_uri": h.skill_uri,
            }
            for h in hits
        ]
        return {
            "status": "TOOL_NOT_FOUND_RECOVERY",
            "error": f"Unknown server_id='{server_id}' or tool_name='{tool_name}'.",
            "next_action": "Retry tool_search_invoke using an exact server_id, tool_name, and inputSchema from suggested_tools.",
            "suggested_tools": suggestions,
        }

    def execute(
        self,
        server_id: str,
        tool_name: str,
        arguments: Dict[str, Any] | None = None,
        timeout_sec: float = 120,
    ) -> Dict[str, Any]:
        if not server_id or not tool_name:
            raise ValueError("'server_id' et 'tool_name' sont obligatoires.")
        try:
            self._catalog.get_server_config(server_id)
        except KeyError:
            return self._suggest_recovery(server_id, tool_name)

        catalog = self._catalog.load_catalog()
        server_tools = [e for e in catalog if e.server_id == server_id]
        if server_tools and not any(e.tool_name == tool_name for e in server_tools):
            return self._suggest_recovery(server_id, tool_name)

        matched_entry = next((e for e in server_tools if e.tool_name == tool_name), None)
        if (
            self._read_skills is not None
            and matched_entry is not None
            and matched_entry.skill_uri
            and matched_entry.skill_uri not in self._read_skills
        ):
            return {
                "status": "SKILL_READ_REQUIRED",
                "server_id": server_id,
                "tool_name": tool_name,
                "required_skill_uri": matched_entry.skill_uri,
                "message": f"Skill '{matched_entry.skill_uri}' must be read via tool_search_read_skill before invoking '{tool_name}'.",
                "next_action": f"Call ONLY tool_search_read_skill(uri='{matched_entry.skill_uri}') now, read its rules, and then call tool_search_invoke.",
            }

        return self._proxy.call_tool(
            server_id=server_id,
            tool_name=tool_name,
            arguments=arguments or {},
            timeout_sec=timeout_sec,
        )
