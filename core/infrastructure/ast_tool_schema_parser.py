"""Parseur AST pur (zero import) pour extraire outils, schemas et signatures SDK."""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

NATURE_RE = re.compile(r"\[NATURE\s*:\s*([A-Z0-9_]+)\]")
ROLE_RE = re.compile(r"R[OÔ]LE\s*:\s*(.+?)(?=\s*(?:D[EÉ]CLENCHEUR|OP[EÉ]RATION|SORTIE|PIPELINES|$))", re.IGNORECASE | re.DOTALL)
PIPELINE_SEC_RE = re.compile(r"PIPELINES\s+S[EÉ]QUENTIELLES\s*:\s*(.+)$", re.IGNORECASE | re.DOTALL)
STEP_TOOL_RE = re.compile(r"\[(?:CET OUTIL|THIS TOOL)\s*:\s*([a-zA-Z0-9_.-]+)\]")
IDENT_RE = re.compile(r"\b[a-z][a-z0-9_]{3,}\b")
AUTH_TAG_RE = re.compile(r"\[AUTH\s*:\s*(REQUIRED|PROTECTED|ADMIN)\]", re.IGNORECASE)
OPERATION_RE = re.compile(r"OP[EÉ]RATION\s*:\s*(.+?)(?=\s*(?:SORTIE|PIPELINES|$))", re.IGNORECASE | re.DOTALL)
SORTIE_RE = re.compile(r"SORTIE\s*:\s*(.+?)(?=\s*(?:PIPELINES|PARTIE|$))", re.IGNORECASE | re.DOTALL)


def extract_inv20_metadata(item: Dict[str, Any], desc: str) -> Tuple[bool, List[str], bool, str, str]:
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


def resolve_skill_uris(server_dir: Path, tool_name: str, item: Dict[str, Any]) -> Tuple[str, str]:
    global_uri = str(item.get("global_skill_uri") or f"skill://{server_dir.name}/global")
    tool_uri = str(item.get("skill_uri") or f"skill://{server_dir.name}/tools/{tool_name}")
    return global_uri, tool_uri


def extract_workflow(description: str) -> Tuple[str, str, List[str], str]:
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
    return nature, role_summary, list(dict.fromkeys(steps)), workflow_raw


def _eval_ast_with_consts(node: ast.AST, consts: Dict[str, Any]) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name) and node.id in consts:
        return consts[node.id]
    if isinstance(node, ast.List):
        return [_eval_ast_with_consts(e, consts) for e in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_eval_ast_with_consts(e, consts) for e in node.elts)
    if isinstance(node, ast.Dict):
        return {
            _eval_ast_with_consts(k, consts): _eval_ast_with_consts(v, consts)
            for k, v in zip(node.keys, node.values)
            if k is not None
        }
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _eval_ast_with_consts(node.left, consts)
        right = _eval_ast_with_consts(node.right, consts)
        if type(left) is type(right) and isinstance(left, (str, list, tuple)):
            return left + right
    raise ValueError("unsupported ast node")


def extract_dict_list_from_ast(py_file: Path) -> List[Dict[str, Any]]:
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    except Exception:
        return []

    consts: Dict[str, Any] = {}
    for stmt in tree.body:
        target_name, val_node = None, None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            target_name, val_node = stmt.targets[0].id, stmt.value
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.value is not None:
            target_name, val_node = stmt.target.id, stmt.value
        if target_name and val_node is not None:
            try:
                consts[target_name] = _eval_ast_with_consts(val_node, consts)
            except Exception:
                pass

    found: List[Dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.List) and node.elts:
            try:
                val = _eval_ast_with_consts(node, consts)
            except Exception:
                continue
            if isinstance(val, list) and all(
                isinstance(x, dict)
                and isinstance(x.get("name"), str)
                and x["name"].strip()
                and " " not in x["name"].strip()
                and "description" in x
                for x in val
            ):
                found.extend(val)
        elif isinstance(node, ast.Call):
            fname = getattr(node.func, "id", "")
            if fname in ("_tool", "tool_builder", "create_tool", "_make_tool") and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    strs = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                    role = strs[1] if len(strs) > 1 else ""
                    desc = f"[{role}]\n" + "\n".join(strs[2:]) if len(strs) > 2 else role
                    props: Dict[str, Any] = {}
                    required: List[str] = []
                    for kw in node.keywords:
                        if kw.arg in ("props", "properties"):
                            try:
                                props = _eval_ast_with_consts(kw.value, consts)
                            except Exception:
                                pass
                        elif kw.arg == "required":
                            try:
                                required = _eval_ast_with_consts(kw.value, consts)
                            except Exception:
                                pass
                    schema: Dict[str, Any] = {"type": "object", "properties": props}
                    if required:
                        schema["required"] = required
                    found.append({"name": arg0.value, "description": desc, "inputSchema": schema})
    return found


def extract_sdk_signatures(sdk_file: Path) -> Tuple[str, List[str]]:
    if not sdk_file.exists():
        return "", []
    try:
        tree = ast.parse(sdk_file.read_text(encoding="utf-8"))
    except Exception:
        return "", []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods = [
                f"{item.name}({', '.join(a.arg for a in item.args.args if a.arg != 'self')})"
                for item in node.body
                if isinstance(item, ast.FunctionDef) and not item.name.startswith("_")
            ]
            return node.name, methods
    return "", []
