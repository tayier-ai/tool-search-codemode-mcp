"""Bac a sable Python Code Mode avec pare-feu AST strict."""
from __future__ import annotations

import ast
import json
import math
import re
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from typing import Any, Dict, List

from core.domain.entities import CodeModeExecutionResult

BLOCKED_CALLS = frozenset(
    {
        "eval",
        "exec",
        "compile",
        "open",
        "input",
        "__import__",
        "getattr",
        "setattr",
        "delattr",
        "globals",
        "locals",
        "vars",
        "dir",
        "breakpoint",
    }
)

BLOCKED_ATTRS = frozenset(
    {
        "__subclasses__",
        "__globals__",
        "__builtins__",
        "__import__",
        "__class__",
        "__bases__",
        "__mro__",
        "__code__",
        "__closure__",
        "__dict__",
    }
)


def _validate_ast_security(source: str) -> None:
    tree = ast.parse(source, mode="exec")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise PermissionError("Imports dynamiques interdits en Code Mode (utiliser json, math, re, mcp).")
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            raise PermissionError("Instructions global/nonlocal interdites en Code Mode.")
        if hasattr(ast, "TryStar") and isinstance(node, ast.TryStar):
            raise PermissionError("Syntaxe try/except* interdite en Code Mode.")
        if isinstance(node, ast.Attribute) and (
            node.attr in BLOCKED_ATTRS or (node.attr.startswith("__") and node.attr.endswith("__"))
        ):
            raise PermissionError(f"Acces attribut sensible interdit: {node.attr}")
        if isinstance(node, ast.Name) and node.id in BLOCKED_CALLS:
            raise PermissionError(f"Symbole bloque par le bac a sable: {node.id}")


class AstCodeModeSandboxAdapter:
    """Valide l'AST puis execute un pipeline Python dans un namespace minimal confine."""

    def execute_script(
        self,
        python_script: str,
        mcp_bridge: Any,
        timeout_sec: float = 120,
    ) -> CodeModeExecutionResult:
        t0 = time.perf_counter()
        try:
            _validate_ast_security(python_script)
        except (SyntaxError, PermissionError) as exc:
            return CodeModeExecutionResult(
                status="REJECTED_BY_SANDBOX",
                elapsed_ms=round((time.perf_counter() - t0) * 1000, 2),
                error=str(exc),
            )

        logs: List[str] = []

        def _safe_print(*args: Any, **kwargs: Any) -> None:
            del kwargs
            logs.append(" ".join(str(a) for a in args))

        safe_builtins: Dict[str, Any] = {
            "len": len,
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "list": list,
            "dict": dict,
            "tuple": tuple,
            "set": set,
            "range": range,
            "enumerate": enumerate,
            "zip": zip,
            "min": min,
            "max": max,
            "sum": sum,
            "sorted": sorted,
            "any": any,
            "all": all,
            "round": round,
            "abs": abs,
            "isinstance": isinstance,
            "print": _safe_print,
        }
        sandbox_globals: Dict[str, Any] = {
            "__builtins__": safe_builtins,
            "mcp": mcp_bridge,
            "json": json,
            "math": math,
            "re": re,
            "result": None,
        }

        def _run_compiled() -> Any:
            compiled = compile(python_script, "<codemode_pipeline>", "exec")
            exec(compiled, sandbox_globals, sandbox_globals)
            return sandbox_globals.get("result")

        pool = ThreadPoolExecutor(max_workers=1)
        try:
            future = pool.submit(_run_compiled)
            final_result = future.result(timeout=max(0.05, min(600.0, float(timeout_sec))))
            pool.shutdown(wait=False, cancel_futures=True)
            return CodeModeExecutionResult(
                status="COMPLETED",
                result=final_result,
                stdout_logs=logs,
                trace=list(getattr(mcp_bridge, "trace", [])),
                elapsed_ms=round((time.perf_counter() - t0) * 1000, 2),
            )
        except FutureTimeout:
            pool.shutdown(wait=False, cancel_futures=True)
            return CodeModeExecutionResult(
                status="TIMEOUT",
                stdout_logs=logs,
                trace=list(getattr(mcp_bridge, "trace", [])),
                elapsed_ms=round((time.perf_counter() - t0) * 1000, 2),
                error=f"Timeout bac a sable depasse ({timeout_sec}s).",
            )
        except Exception as exc:
            pool.shutdown(wait=False, cancel_futures=True)
            return CodeModeExecutionResult(
                status="ERROR",
                stdout_logs=logs,
                trace=list(getattr(mcp_bridge, "trace", [])),
                elapsed_ms=round((time.perf_counter() - t0) * 1000, 2),
                error=str(exc),
            )
