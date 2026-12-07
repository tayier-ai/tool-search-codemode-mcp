"""Facade SDK souveraine du Meta-MCP Tool Search & Code Mode (#36)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.application.discover_tools_usecase import DiscoverToolsUseCase
from core.application.execute_codemode_pipeline_usecase import ExecuteCodeModePipelineUseCase
from core.application.inspect_workflow_usecase import InspectWorkflowUseCase
from core.application.invoke_mcp_tool_usecase import InvokeMcpToolUseCase
from core.application.read_skill_resource_usecase import ReadSkillResourceUseCase
from core.domain.ports import ICodeModeSandboxPort, IFleetCatalogPort, IMcpProxyPort
from core.infrastructure.ast_codemode_sandbox_adapter import AstCodeModeSandboxAdapter
from core.infrastructure.fleet_catalog_ast_scanner import FleetCatalogAstScannerAdapter
from core.infrastructure.mcp_stdio_proxy_adapter import McpStdioProxyAdapter


class ToolSearchCodeModeSdk:
    """Point d'entree unifie pour CLI et serveur MCP passerelle."""

    def __init__(
        self,
        repo_root: Optional[Path] = None,
        catalog_port: Optional[IFleetCatalogPort] = None,
        proxy_port: Optional[IMcpProxyPort] = None,
        sandbox_port: Optional[ICodeModeSandboxPort] = None,
        enforce_skill_read: bool = False,
    ):
        self.tool_root = Path(__file__).resolve().parents[1]
        env_root = os.environ.get("MCP_WORKSPACE_ROOT", "").strip()
        if repo_root is not None:
            self.repo_root = Path(repo_root).resolve()
        elif env_root:
            self.repo_root = Path(env_root).resolve()
        elif (self.tool_root.parents[1] / "outils_internes").exists():
            self.repo_root = self.tool_root.parents[1].resolve()
        else:
            self.repo_root = Path.cwd().resolve()
        self.catalog_port = catalog_port or FleetCatalogAstScannerAdapter(self.repo_root)
        self.proxy_port = proxy_port or McpStdioProxyAdapter(self.catalog_port, self.repo_root)
        self.sandbox_port = sandbox_port or AstCodeModeSandboxAdapter()

        self._read_skills: set[str] = set()
        self._discover_uc = DiscoverToolsUseCase(self.catalog_port)
        self._inspect_uc = InspectWorkflowUseCase(self.catalog_port)
        self._invoke_uc = InvokeMcpToolUseCase(
            self.catalog_port,
            self.proxy_port,
            self._discover_uc,
            read_skills=self._read_skills if enforce_skill_read else None,
        )
        self._skills_uc = ReadSkillResourceUseCase(self.repo_root, self.catalog_port)
        self._codemode_uc = ExecuteCodeModePipelineUseCase(
            self.sandbox_port, self._discover_uc, self._inspect_uc, self._invoke_uc
        )

    def ping(self) -> Dict[str, Any]:
        from importlib.metadata import PackageNotFoundError, version as pkg_version

        try:
            pkg_ver = pkg_version("tool-search-codemode-mcp")
        except PackageNotFoundError:
            pkg_ver = "1.3.2"
        catalog = self.catalog_port.load_catalog()
        servers = self.catalog_port.list_server_ids()
        return {
            "status": "OK",
            "tool": "36_tool_search_codemode_mcp",
            "version": pkg_ver,
            "indexed_servers": len(servers),
            "indexed_tools": len(catalog),
        }

    def search_tools(
        self,
        query: str,
        limit: int = 6,
        server_filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._discover_uc.execute(
            query=query, limit=limit, server_filter=server_filter
        ).model_dump()

    def inspect_workflow(self, target: str) -> Dict[str, Any]:
        return self._inspect_uc.execute(target)

    def invoke_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        timeout_sec: float = 120,
    ) -> Dict[str, Any]:
        return self._invoke_uc.execute(
            server_id=server_id,
            tool_name=tool_name,
            arguments=arguments or {},
            timeout_sec=timeout_sec,
        )

    def execute_codemode(self, python_script: str, timeout_sec: float = 120) -> Dict[str, Any]:
        return self._codemode_uc.execute(
            python_script=python_script, timeout_sec=timeout_sec
        ).model_dump()

    def list_resources(self) -> Dict[str, Any]:
        return {"resources": self._skills_uc.list_resources()}

    def read_skill(self, uri: str) -> Dict[str, Any]:
        res = self._skills_uc.execute(uri)
        if isinstance(res, dict) and not res.get("error"):
            self._read_skills.add(uri)
        return res

    def list_skills(self) -> Dict[str, Any]:
        """`skills/list` : frontmatter + manifeste SHA-256/size (intégrité, pas confiance)."""
        return self._skills_uc.list_skills()

    def get_skill(self, uri: str) -> Optional[Dict[str, Any]]:
        """`skills/get` : entrée complète d'une Skill, None si introuvable."""
        return self._skills_uc.get_skill(uri)

    def build_native_tool_search_payload(
        self, mcp_tools: List[Dict[str, Any]], provider: str, always_loaded: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Tableau `tools` avec Tool Search NATIF (defer_loading) pour un backend qui écrit sa requête API."""
        from core.application.build_deferred_tools_payload_usecase import BuildDeferredToolsPayloadUseCase

        return BuildDeferredToolsPayloadUseCase().execute(mcp_tools, provider, always_loaded or [])

    def fleet_directory_summary(self) -> str:
        """Annuaire compact (server_id uniquement) pour garder les domaines visibles dès l'Injection 1 sans coût d'outils."""
        servers = sorted({e.server_id for e in self.catalog_port.load_catalog()})
        return "Serveurs MCP accessibles via #36: " + ", ".join(servers)

    def init_workspace(
        self, target_dir: str | Path, client: str = "all", command: str = "uvx"
    ) -> Dict[str, Any]:
        """Initialise `.mcp.json`, `.vscode/mcp.json` et `.claude/settings.json` dans un projet cible."""
        from core.application.init_workspace_config_usecase import InitWorkspaceConfigUseCase

        return InitWorkspaceConfigUseCase().execute(Path(target_dir), client=client, command=command)
