"""Scanner AST du catalogue MCP et des workflows INV-07 (zero import lourd)."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.domain.entities import IndexedToolEntry

NATURE_RE = re.compile(r"\[NATURE\s*:\s*([A-Z0-9_]+)\]")
ROLE_RE = re.compile(r"R[OÔ]LE\s*:\s*(.+?)(?=\s*(?:D[EÉ]CLENCHEUR|OP[EÉ]RATION|SORTIE|PIPELINES|$))", re.IGNORECASE | re.DOTALL)
PIPELINE_SEC_RE = re.compile(r"PIPELINES\s+S[EÉ]QUENTIELLES\s*:\s*(.+)$", re.IGNORECASE | re.DOTALL)
STEP_TOOL_RE = re.compile(r"\[(?:CET OUTIL|THIS TOOL)\s*:\s*([a-zA-Z0-9_.-]+)\]")
IDENT_RE = re.compile(r"\b[a-z][a-z0-9_]{3,}\b")
AUTH_TAG_RE = re.compile(r"\[AUTH\s*:\s*(REQUIRED|PROTECTED|ADMIN)\]", re.IGNORECASE)
OPERATION_RE = re.compile(r"OP[EÉ]RATION\s*:\s*(.+?)(?=\s*(?:SORTIE|PIPELINES|$))", re.IGNORECASE | re.DOTALL)
SORTIE_RE = re.compile(r"SORTIE\s*:\s*(.+?)(?=\s*(?:PIPELINES|PARTIE|$))", re.IGNORECASE | re.DOTALL)


def _extract_inv20_metadata(item: Dict[str, Any], desc: str) -> Tuple[bool, List[str], bool, str, str]:
    requires_auth = bool(item.get("requires_auth", False) or AUTH_TAG_RE.search(desc))
    required_roles = [str(r) for r in (item.get("required_roles") or [])]
    always_load = bool(item.get("always_load", False))
    planner_mp = str(item.get("planner_micro_prompt") or "").strip()
    responder_mp = str(item.get("responder_micro_prompt") or "").strip()
    if not planner_mp:
        op_m = OPERATION_RE.search(desc)
        if op_m:
            planner_mp = " ".join(op_m.group(1).split())[:220]
    if not responder_mp:
        out_m = SORTIE_RE.search(desc)
        if out_m:
            responder_mp = " ".join(out_m.group(1).split())[:220]
    return requires_auth, required_roles, always_load, planner_mp, responder_mp


def _resolve_skill_uris(server_dir: Path, tool_name: str, item: Dict[str, Any]) -> Tuple[str, str]:
    global_uri = str(item.get("global_skill_uri") or f"skill://{server_dir.name}/global")
    tool_uri = str(item.get("skill_uri") or f"skill://{server_dir.name}/tools/{tool_name}")
    return global_uri, tool_uri


def _extract_workflow(description: str) -> Tuple[str, str, List[str], str]:
    nature_m = NATURE_RE.search(description)
    nature = nature_m.group(1) if nature_m else "SCRIPT_PUR"
    role_m = ROLE_RE.search(description)
    role_summary = " ".join(role_m.group(1).split())[:220] if role_m else " ".join(description.split())[:180]
    pipe_m = PIPELINE_SEC_RE.search(description)
    workflow_raw = " ".join(pipe_m.group(1).split()) if pipe_m else ""

    steps: List[str] = []
    search_zone = workflow_raw or description
    for arrow_part in re.split(r"->|➔|→", search_zone):
        bracket_m = STEP_TOOL_RE.search(arrow_part)
        if bracket_m:
            steps.append(bracket_m.group(1))
            continue
        tokens = [t for t in IDENT_RE.findall(arrow_part) if "_" in t]
        if tokens:
            steps.append(tokens[-1])
    deduped = list(dict.fromkeys(steps))
    return nature, role_summary, deduped, workflow_raw


def _extract_dict_list_from_ast(py_file: Path) -> List[Dict[str, Any]]:
    try:
        src = py_file.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(py_file))
    except Exception:
        return []

    found: List[Dict[str, Any]] = []
    # 1. Inspection des littéraux List[Dict]
    for node in ast.walk(tree):
        if isinstance(node, ast.List) and node.elts:
            try:
                val = ast.literal_eval(node)
            except Exception:
                continue
            if isinstance(val, list) and all(isinstance(x, dict) and "name" in x and "description" in x for x in val):
                found.extend(val)
        # 2. Inspection des fonctions constructrices de tools (_tool / tool_builder / build_tool)
        elif isinstance(node, ast.Call):
            fname = getattr(node.func, "id", "")
            if fname in ("_tool", "tool_builder", "create_tool", "_make_tool") and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    tname = arg0.value
                    strs = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                    role = strs[1] if len(strs) > 1 else ""
                    desc = f"[{role}]\n" + "\n".join(strs[2:]) if len(strs) > 2 else (strs[1] if len(strs) > 1 else "")
                    props: Dict[str, Any] = {}
                    required: List[str] = []
                    for kw in node.keywords:
                        if kw.arg in ("props", "properties"):
                            try:
                                props = ast.literal_eval(kw.value)
                            except Exception:
                                pass
                        elif kw.arg == "required":
                            try:
                                required = ast.literal_eval(kw.value)
                            except Exception:
                                pass
                    schema: Dict[str, Any] = {"type": "object", "properties": props}
                    if required:
                        schema["required"] = required
                    found.append({"name": tname, "description": desc, "inputSchema": schema})
    return found


def _extract_sdk_signatures(sdk_file: Path) -> Tuple[str, List[str]]:
    if not sdk_file.exists():
        return "", []
    try:
        tree = ast.parse(sdk_file.read_text(encoding="utf-8"))
    except Exception:
        return "", []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods: List[str] = []
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and not item.name.startswith("_"):
                    args = [a.arg for a in item.args.args if a.arg != "self"]
                    methods.append(f"{item.name}({', '.join(args)})")
            return node.name, methods
    return "", []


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
        # Base : registre central de la flotte (garantit l'accès à tous les MCP même si .mcp.json est allégé en profil Gateway).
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
        sdk_class, sdk_methods = _extract_sdk_signatures(server_dir / "canal_sdk_cli" / "sdk.py")
        candidate_files: List[Path] = []
        canal_mcp = server_dir / "canal_mcp"
        if canal_mcp.exists():
            for pat in ("*.py", "mcp_classic_stdio/*.py"):
                for f in canal_mcp.glob(pat):
                    if f.name.startswith("test_"):
                        continue
                    candidate_files.append(f)

        raw_tools: List[Dict[str, Any]] = []
        seen_names = set()
        for pyf in candidate_files:
            for item in _extract_dict_list_from_ast(pyf):
                tname = str(item.get("name", "")).strip()
                if tname and tname not in seen_names:
                    seen_names.add(tname)
                    raw_tools.append(item)

        entries: List[IndexedToolEntry] = []
        for item in raw_tools:
            desc = str(item.get("description", ""))
            nature, role, pipe_steps, pipe_raw = _extract_workflow(desc)
            req_auth, req_roles, always_load, planner_mp, responder_mp = _extract_inv20_metadata(item, desc)
            global_skill_uri, skill_uri = _resolve_skill_uris(server_dir, str(item["name"]), item)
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

            if not server_entries:
                desc = str(cfg.get("description") or f"MCP server {server_id} (configured in .mcp.json)").strip()
                nature, role, pipe_steps, pipe_raw = _extract_workflow(desc)
                tool_names = pipe_steps or [server_id.replace("-", "_")]
                for tname in tool_names:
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
                rel_entry = str(mcp_entry.relative_to(self.repo_root)).replace("\\", "/")
                self._servers.setdefault(
                    sid,
                    {"command": "python", "args": [rel_entry], "type": "stdio", "env": {"PYTHONIOENCODING": "utf-8"}},
                )
                entries.extend(self._scan_server_tools(sid, d, rel_entry))

        self._catalog = entries
        return list(self._catalog)

    def get_server_config(self, server_id: str) -> Dict[str, Any]:
        if not self._servers:
            self.load_catalog()
        if server_id not in self._servers:
            raise KeyError(f"Serveur MCP inconnu ou non autorise: '{server_id}'.")
        return dict(self._servers[server_id])

    def list_server_ids(self) -> List[str]:
        if not self._servers:
            self.load_catalog()
        return sorted(self._servers.keys())
