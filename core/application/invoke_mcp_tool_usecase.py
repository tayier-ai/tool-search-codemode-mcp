"""Use Case 3 : Routage dynamique d'un appel MCP apres decouverte Tool Search."""
from __future__ import annotations

from typing import Any, Dict

from core.domain.ports import IFleetCatalogPort, IMcpProxyPort


class InvokeMcpToolUseCase:
    """Valide l'existence du serveur/outil puis execute l'appel via le proxy stdio."""

    def __init__(self, catalog_port: IFleetCatalogPort, proxy_port: IMcpProxyPort):
        self._catalog = catalog_port
        self._proxy = proxy_port

    def execute(
        self,
        server_id: str,
        tool_name: str,
        arguments: Dict[str, Any] | None = None,
        timeout_sec: int = 120,
    ) -> Dict[str, Any]:
        if not server_id or not tool_name:
            raise ValueError("'server_id' et 'tool_name' sont obligatoires.")
        self._catalog.get_server_config(server_id)
        return self._proxy.call_tool(
            server_id=server_id,
            tool_name=tool_name,
            arguments=arguments or {},
            timeout_sec=timeout_sec,
        )
