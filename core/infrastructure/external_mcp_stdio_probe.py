"""Sonde stdio legere pour decouvrir les outils reels des serveurs externes de .mcp.json."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Dict, List

from core.domain.entities import IndexedToolEntry


def _kill_process_tree(proc: subprocess.Popen[str]) -> None:
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=3,
                check=False,
            )
        else:
            proc.kill()
    except Exception:
        pass


def probe_external_stdio_tools(
    server_id: str,
    cfg: Dict[str, Any],
    cwd: Path,
    timeout_sec: float = 3.0,
) -> List[IndexedToolEntry]:
    """Interroge initialize + tools/list en stdio pour tout serveur tiers hors monorepo."""
    low_id = (server_id or "").lower()
    if "tool-search-codemode" in low_id or "36-tool-search" in low_id or "36_tool_search" in low_id:
        return []
    cmd = str(cfg.get("command") or "").strip()
    args = [str(a) for a in (cfg.get("args") or [])]
    if not cmd:
        return []
    resolved_cmd = shutil.which(cmd) or cmd

    env = os.environ.copy()
    env.update({k: str(v) for k, v in (cfg.get("env") or {}).items()})
    env.setdefault("PYTHONIOENCODING", "utf-8")

    payload = "\n".join(
        [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "tool-search-probe", "version": "1.0.0"}}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
        ]
    ) + "\n"

    raw_tools: List[Dict[str, Any]] = []
    proc: subprocess.Popen[str] | None = None
    timer: threading.Timer | None = None
    try:
        proc = subprocess.Popen(
            [resolved_cmd, *args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="ignore",
            cwd=str(cwd),
            env=env,
        )
        timer = threading.Timer(timeout_sec, _kill_process_tree, args=[proc])
        timer.start()
        if proc.stdin:
            proc.stdin.write(payload)
            proc.stdin.flush()
            proc.stdin.close()
        if proc.stdout:
            for line in proc.stdout:
                s = line.strip()
                if not s.startswith("{"):
                    continue
                try:
                    msg = json.loads(s)
                except json.JSONDecodeError:
                    continue
                if msg.get("id") == 2 and isinstance(msg.get("result"), dict):
                    raw_tools = list(msg["result"].get("tools") or [])
                    break
    except Exception:
        return []
    finally:
        if timer is not None:
            timer.cancel()
        if proc is not None and proc.poll() is None:
            _kill_process_tree(proc)

    entries: List[IndexedToolEntry] = []
    for item in raw_tools:
        tname = str(item.get("name") or "").strip()
        if not tname:
            continue
        desc = str(item.get("description") or tname).strip()
        entries.append(
            IndexedToolEntry(
                server_id=server_id,
                server_dir=server_id,
                tool_name=tname,
                role_summary=" ".join(desc.split())[:220],
                full_description=desc,
                input_schema=dict(item.get("inputSchema") or {}),
                entrypoint_path=args[0] if args else cmd,
            )
        )
    return entries
