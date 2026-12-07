"""Proxy JSON-RPC 2.0 stdio isole vers les serveurs MCP autorises."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List

from core.domain.ports import IFleetCatalogPort
from core.infrastructure.external_mcp_stdio_probe import _kill_process_tree

ALLOWED_STDIO_RUNNERS = frozenset({"python", "python3", "uv", "uvx", "node", "npx"})


class McpStdioProxyAdapter:
    """Execute un appel tools/call contre un serveur enregistre (.mcp.json / outils_internes)."""

    def __init__(self, catalog_port: IFleetCatalogPort, repo_root: Path):
        self._catalog = catalog_port
        self._repo_root = Path(repo_root).resolve()

    def _build_command(self, server_id: str) -> List[str]:
        cfg = self._catalog.get_server_config(server_id)
        cmd = str(cfg.get("command", "python")).strip()
        cmd_stem = Path(cmd).stem.lower()
        is_python_runner = cmd == sys.executable or cmd_stem in ("python", "python3")
        if not is_python_runner and cmd_stem not in ALLOWED_STDIO_RUNNERS:
            raise PermissionError(
                f"Execution proxy limitee aux serveurs Python/Node/uv autorises (recu command={cmd!r})."
            )
        args = [str(a) for a in (cfg.get("args") or [])]
        if not args:
            raise ValueError(f"Aucun argument configure pour '{server_id}'.")

        runner = sys.executable if is_python_runner else (shutil.which(cmd) or cmd)
        if is_python_runner and not args[0].startswith("-") and args[0].endswith(".py"):
            raw_arg0 = Path(args[0])
            entry = raw_arg0.resolve() if raw_arg0.is_absolute() else (self._repo_root / raw_arg0).resolve()
            if "outils_internes" in entry.parts and not entry.is_relative_to(self._repo_root):
                raise FileNotFoundError(f"Point d'entree interne hors depot: {entry}")
            if not entry.is_file():
                raise FileNotFoundError(f"Point d'entree introuvable: {entry}")
            return [runner, str(entry), *args[1:]]
        return [runner, *args]

    def call_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
        timeout_sec: float = 120,
    ) -> Dict[str, Any]:
        cmd = self._build_command(server_id)
        cfg = self._catalog.get_server_config(server_id)
        env = dict(os.environ)
        for k, v in (cfg.get("env") or {}).items():
            env[str(k)] = str(v)
        env["PYTHONIOENCODING"] = "utf-8"

        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments or {}},
            },
        ]
        stdin_payload = "\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n"
        eff_timeout = max(0.2, min(600.0, float(timeout_sec)))

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="ignore",
            cwd=str(self._repo_root),
            env=env,
        )
        timed_out = threading.Event()
        timer = threading.Timer(eff_timeout, lambda: (timed_out.set(), _kill_process_tree(proc)))
        timer.start()
        try:
            if proc.stdin:
                proc.stdin.write(stdin_payload)
                proc.stdin.flush()
                proc.stdin.close()
            if proc.stdout:
                for line in proc.stdout:
                    s = line.strip()
                    if not s.startswith("{"):
                        continue
                    try:
                        obj = json.loads(s)
                    except json.JSONDecodeError:
                        continue
                    if obj.get("id") != 2:
                        continue
                    if "error" in obj:
                        raise RuntimeError(f"Erreur JSON-RPC {server_id}/{tool_name}: {obj['error']}")
                    result = obj.get("result") or {}
                    texts = [c.get("text", "") for c in (result.get("content") or []) if isinstance(c, dict)]
                    raw_text = "\n".join(texts).strip()
                    try:
                        parsed = json.loads(raw_text) if raw_text else result
                    except json.JSONDecodeError:
                        parsed = {"raw_text": raw_text}
                    if result.get("isError"):
                        raise RuntimeError(f"Outil en erreur ({server_id}/{tool_name}): {parsed}")
                    return parsed if isinstance(parsed, dict) else {"value": parsed}
            if timed_out.is_set():
                raise TimeoutError(f"Timeout {eff_timeout}s depasse pour {server_id}/{tool_name}.")
            stderr_tail = proc.stderr.read()[-300:] if proc.stderr else ""
            raise RuntimeError(f"Aucune reponse id=2 de {server_id}/{tool_name} (code={proc.poll()}, stderr={stderr_tail!r}).")
        finally:
            timer.cancel()
            if proc.poll() is None:
                _kill_process_tree(proc)
