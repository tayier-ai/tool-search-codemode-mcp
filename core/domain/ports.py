"""Ports d'abstraction du Meta-MCP Tool Search & Code Mode (#36)."""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Protocol

from core.domain.entities import (
    CodeModeExecutionResult,
    IndexedToolEntry,
)


class IFleetCatalogPort(Protocol):
    """Fournit l'index unifie des serveurs, workflows INV-07 et schemas MCP."""

    def load_catalog(self, force_refresh: bool = False) -> List[IndexedToolEntry]: ...
    def get_server_config(self, server_id: str) -> Dict[str, Any]: ...
    def list_server_ids(self) -> List[str]: ...


class IMcpProxyPort(Protocol):
    """Execute un appel tools/call ou tools/list isole contre un serveur autorise."""

    def call_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
        timeout_sec: int = 120,
    ) -> Dict[str, Any]: ...


class ICodeModeSandboxPort(Protocol):
    """Valide par AST et execute un pipeline Python dans un perimetre confine."""

    def execute_script(
        self,
        python_script: str,
        mcp_bridge: Any,
        timeout_sec: int = 120,
    ) -> CodeModeExecutionResult: ...
