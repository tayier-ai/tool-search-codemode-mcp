"""Use Case 7 : Initialise les configurations MCP/IDE d'un projet cible pour la passerelle #36."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


class InitWorkspaceConfigUseCase:
    """Crée ou met à jour `.mcp.json`, `.vscode/mcp.json` et `.claude/settings.json` sans écraser l'existant."""

    SERVER_KEY = "tool-search-codemode-mcp"

    @staticmethod
    def _build_server_entry(command_mode: str) -> Dict[str, Any]:
        mode = (command_mode or "uvx").strip().lower()
        if mode == "uvx":
            return {
                "command": "uvx",
                "args": ["--from", "git+https://github.com/tayier-ai/tool-search-codemode-mcp", "mcp-tool-search-server"],
                "type": "stdio",
                "description": "MCP Tool Search Gateway, 2-Level Skills over MCP & AST-Restricted Code Mode.",
            }
        if mode == "python":
            return {
                "command": "python",
                "args": ["-m", "canal_mcp.mcp_server"],
                "type": "stdio",
                "env": {"PYTHONIOENCODING": "utf-8"},
                "description": "Passerelle Tool Search, Skills over MCP (2 niveaux) & Code Mode restreint par AST.",
            }
        raise ValueError(f"Mode command inconnu : {command_mode!r} (attendu : uvx | python)")

    @staticmethod
    def _load_json(path: Path) -> Dict[str, Any]:
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def execute(
        self,
        target_dir: Path,
        client: str = "all",
        command: str = "uvx",
    ) -> Dict[str, Any]:
        root = Path(target_dir).resolve()
        if not root.is_dir():
            raise FileNotFoundError(f"Répertoire cible introuvable : {root}")

        cli = (client or "all").strip().lower()
        if cli not in ("all", "mcp", "vscode", "claude"):
            raise ValueError(f"Client inconnu : {client!r} (attendu : all | mcp | vscode | claude)")

        entry = self._build_server_entry(command)
        updated: List[str] = []

        if cli in ("all", "mcp"):
            mcp_path = root / ".mcp.json"
            data = self._load_json(mcp_path)
            servers = dict(data.get("mcpServers") or {})
            servers[self.SERVER_KEY] = entry
            data["mcpServers"] = servers
            mcp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            updated.append(str(mcp_path))

        if cli in ("all", "vscode"):
            vs_dir = root / ".vscode"
            vs_dir.mkdir(parents=True, exist_ok=True)
            vs_path = vs_dir / "mcp.json"
            data = self._load_json(vs_path)
            servers = dict(data.get("servers") or {})
            servers[self.SERVER_KEY] = entry
            data["servers"] = servers
            vs_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            updated.append(str(vs_path))

        if cli in ("all", "claude"):
            cl_dir = root / ".claude"
            cl_dir.mkdir(parents=True, exist_ok=True)
            cl_path = cl_dir / "settings.json"
            data = self._load_json(cl_path)
            env = dict(data.get("env") or {})
            env.setdefault("ENABLE_TOOL_SEARCH", "true")
            data["env"] = env
            cl_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            updated.append(str(cl_path))

        return {
            "status": "OK",
            "target_dir": str(root),
            "client": cli,
            "command": command,
            "server_key": self.SERVER_KEY,
            "updated_files": updated,
        }
