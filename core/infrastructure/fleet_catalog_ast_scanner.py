"""Scanner AST du catalogue MCP et des workflows INV-07 (zero import lourd)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.domain.entities import IndexedToolEntry
from core.infrastructure.ast_tool_schema_parser import (
    extract_dict_list_from_ast,
    extract_inv20_metadata,
    extract_sdk_signatures,
    extract_workflow,
    resolve_skill_uris,
)
from core.infrastructure.external_mcp_stdio_probe import probe_external_stdio_tools


class FleetCatalogAstScannerAdapter:
    """Construit l'index complet des serveurs MCP (.mcp.json + outils_internes)."""

    def __init__(self, repo_root: Optional[Path] = None):
        self.repo_root = (repo_root or Path(__file__).resolve().parents[4]).resolve()
        self.mcp_json_path = self.repo_root / ".mcp.json"
        self.outils_dir = self.repo_root / "outils_internes"
        self._servers: Dict[str, Dict[str, Any]] = {}
        self._catalog: List[IndexedToolEntry] = []

    def _read_mcp_servers_config(self) -> Dict[str, Dict[str, Any]]:
        merged: Dict[str, Dict[str, Any]] = {}
        registry_file = self.outils_dir / "mcp_shared" / "fleet_registry.py"
        if registry_file.exists():
            try:
                import importlib.util

                spec = importlib.util.spec_from_file_location("_fleet_registry_module", registry_file)
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    for sid, meta in (getattr(mod, "FLEET_REGISTRY", {}) or {}).items():
                        script = Path(meta["script"])
                        try:
                            arg0 = script.relative_to(self.repo_root).as_posix()
                        except ValueError:
                            arg0 = str(script)
                        entry: Dict[str, Any] = {
                            "command": meta.get("command", "python"),
                            "args": [arg0],
                            "description": meta.get("description", ""),
                            "type": "stdio",
                        }
                        if meta.get("env"):
                            entry["env"] = dict(meta["env"])
                        merged[sid] = entry
            except Exception:
                pass
        if self.mcp_json_path.exists():
            try:
                raw = json.loads(self.mcp_json_path.read_text(encoding="utf-8-sig"))
                merged.update(dict(raw.get("mcpServers") or {}))
            except Exception:
                pass
        return merged

    def _infer_server_dir(self, server_id: str, cfg: Dict[str, Any]) -> Optional[Path]:
        for arg in cfg.get("args") or []:
            p = (self.repo_root / str(arg)).resolve()
            if "outils_internes" in p.parts:
                idx = p.parts.index("outils_internes")
                if idx + 1 < len(p.parts):
                    candidate = Path(*p.parts[: idx + 2])
                    if candidate.exists():
                        return candidate
        slug = server_id.replace("-", "_")
        if self.outils_dir.exists():
            for d in self.outils_dir.iterdir():
                if d.is_dir() and d.name == slug:
                    return d
        return None

    def _scan_server_tools(self, server_id: str, server_dir: Path, entrypoint: str) -> List[IndexedToolEntry]:
        sdk_class, sdk_methods = extract_sdk_signatures(server_dir / "canal_sdk_cli" / "sdk.py")
        candidate_files: List[Path] = []
        canal_mcp = server_dir / "canal_mcp"
        if canal_mcp.exists():
            for pat in ("*.py", "mcp_classic_stdio/*.py"):
                for f in canal_mcp.glob(pat):
                    if not f.name.startswith("test_"):
                        candidate_files.append(f)

        raw_tools: List[Dict[str, Any]] = []
        seen_names = set()
        for pyf in candidate_files:
            for item in extract_dict_list_from_ast(pyf):
                tname = str(item.get("name", "")).strip()
                if tname and tname not in seen_names:
                    seen_names.add(tname)
                    raw_tools.append(item)

        entries: List[IndexedToolEntry] = []
        for item in raw_tools:
            desc = str(item.get("description", ""))
            nature, role, pipe_steps, pipe_raw = extract_workflow(desc)
            req_auth, req_roles, always_load, planner_mp, responder_mp = extract_inv20_metadata(item, desc)
            global_skill_uri, skill_uri = resolve_skill_uris(server_dir, str(item["name"]), item)
            entries.append(
                IndexedToolEntry(
                    server_id=server_id,
                    server_dir=server_dir.name,
                    tool_name=str(item["name"]),
                    nature=nature,
                    role_summary=role,
                    full_description=desc,
                    workflow_pipeline=pipe_steps,
                    workflow_raw=pipe_raw,
                    input_schema=dict(item.get("inputSchema") or {}),
                    sdk_class=sdk_class,
                    sdk_methods=sdk_methods,
                    entrypoint_path=entrypoint,
                    requires_auth=req_auth,
                    required_roles=req_roles,
                    always_load=always_load,
                    planner_micro_prompt=planner_mp,
                    responder_micro_prompt=responder_mp,
                    global_skill_uri=global_skill_uri,
                    skill_uri=skill_uri,
                )
            )
        return entries

    def load_catalog(self, force_refresh: bool = False) -> List[IndexedToolEntry]:
        if self._catalog and not force_refresh:
            return list(self._catalog)

        servers_cfg = self._read_mcp_servers_config()
        self._servers = servers_cfg
        entries: List[IndexedToolEntry] = []
        scanned_dirs = set()

        for server_id, cfg in servers_cfg.items():
            args = cfg.get("args") or []
            entrypoint = str(args[0]) if args else ""
            sdir = self._infer_server_dir(server_id, cfg)
            server_entries: List[IndexedToolEntry] = []
            if sdir is not None:
                scanned_dirs.add(sdir.resolve())
                server_entries = self._scan_server_tools(server_id, sdir, entrypoint)

            if not server_entries and sdir is None:
                server_entries = probe_external_stdio_tools(server_id, cfg, self.repo_root)

            if not server_entries:
                desc = str(cfg.get("description") or f"MCP server {server_id} (configured in .mcp.json)").strip()
                nature, role, pipe_steps, pipe_raw = extract_workflow(desc)
                for tname in (pipe_steps or [server_id.replace("-", "_")]):
                    server_entries.append(
                        IndexedToolEntry(
                            server_id=server_id,
                            server_dir=sdir.name if sdir else server_id,
                            tool_name=tname,
                            nature=nature,
                            role_summary=role,
                            full_description=desc,
                            workflow_pipeline=pipe_steps,
                            workflow_raw=pipe_raw,
                            entrypoint_path=entrypoint,
                        )
                    )
            entries.extend(server_entries)

        if self.outils_dir.exists():
            for d in sorted(self.outils_dir.iterdir()):
                if not d.is_dir() or not d.name[:2].isdigit() or d.resolve() in scanned_dirs:
                    continue
                mcp_entry = d / "canal_mcp" / "mcp_server.py"
                if not mcp_entry.exists():
                    continue
                sid = d.name.replace("_", "-")
                ep = f"outils_internes/{d.name}/canal_mcp/mcp_server.py"
                self._servers.setdefault(sid, {"command": "python", "args": [ep], "type": "stdio"})
                entries.extend(self._scan_server_tools(sid, d, ep))

        self._catalog = entries
        return list(self._catalog)

    def get_server_config(self, server_id: str) -> Dict[str, Any]:
        if not self._servers:
            self.load_catalog()
        if server_id not in self._servers:
            raise KeyError(f"Serveur MCP inconnu: '{server_id}'")
        return self._servers[server_id]

    def list_server_ids(self) -> List[str]:
        if not self._servers:
            self.load_catalog()
        return sorted(self._servers.keys())
