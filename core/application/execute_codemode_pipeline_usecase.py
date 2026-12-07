"""Use Case 4 : Orchestration Code Mode auditee et sandboxee."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from core.application.discover_tools_usecase import DiscoverToolsUseCase
from core.application.inspect_workflow_usecase import InspectWorkflowUseCase
from core.application.invoke_mcp_tool_usecase import InvokeMcpToolUseCase
from core.domain.entities import CodeModeExecutionResult, CodeModeTraceStep
from core.domain.ports import ICodeModeSandboxPort


class McpCodeBridge:
    """Objet mcp expose a l'interieur du script Python Code Mode."""

    def __init__(
        self,
        discover_uc: DiscoverToolsUseCase,
        inspect_uc: InspectWorkflowUseCase,
        invoke_uc: InvokeMcpToolUseCase,
        max_calls: int = 10,
        default_timeout_sec: float = 120,
    ):
        self._discover = discover_uc
        self._inspect = inspect_uc
        self._invoke = invoke_uc
        self._max_calls = max_calls
        self._default_timeout_sec = default_timeout_sec
        self.trace: List[CodeModeTraceStep] = []

    def search(self, query: str, limit: int = 6) -> List[Dict[str, Any]]:
        res = self._discover.execute(query=query, limit=limit)
        return [h.model_dump() for h in res.hits]

    def workflow(self, target: str) -> Dict[str, Any]:
        return self._inspect.execute(target)

    def call(
        self,
        server_id: str,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        timeout_sec: Optional[float] = None,
    ) -> Dict[str, Any]:
        if len(self.trace) >= self._max_calls:
            raise RuntimeError(f"Limite de {self._max_calls} appels MCP atteinte dans Code Mode.")
        t0 = time.perf_counter()
        eff_timeout = float(timeout_sec if timeout_sec is not None else self._default_timeout_sec)
        try:
            out = self._invoke.execute(
                server_id=server_id,
                tool_name=tool_name,
                arguments=arguments or {},
                timeout_sec=eff_timeout,
            )
            self.trace.append(
                CodeModeTraceStep(
                    server_id=server_id,
                    tool_name=tool_name,
                    status="OK",
                    elapsed_ms=round((time.perf_counter() - t0) * 1000, 2),
                )
            )
            return out
        except Exception:
            self.trace.append(
                CodeModeTraceStep(
                    server_id=server_id,
                    tool_name=tool_name,
                    status="ERROR",
                    elapsed_ms=round((time.perf_counter() - t0) * 1000, 2),
                )
            )
            raise


class ExecuteCodeModePipelineUseCase:
    """Execute un pipeline Python multi-outils dans la sandbox AST avec trace."""

    def __init__(
        self,
        sandbox_port: ICodeModeSandboxPort,
        discover_uc: DiscoverToolsUseCase,
        inspect_uc: InspectWorkflowUseCase,
        invoke_uc: InvokeMcpToolUseCase,
    ):
        self._sandbox = sandbox_port
        self._discover = discover_uc
        self._inspect = inspect_uc
        self._invoke = invoke_uc

    def execute(
        self,
        python_script: str,
        timeout_sec: float = 120,
    ) -> CodeModeExecutionResult:
        bridge = McpCodeBridge(
            self._discover,
            self._inspect,
            self._invoke,
            default_timeout_sec=timeout_sec,
        )
        return self._sandbox.execute_script(
            python_script=python_script,
            mcp_bridge=bridge,
            timeout_sec=timeout_sec,
        )
