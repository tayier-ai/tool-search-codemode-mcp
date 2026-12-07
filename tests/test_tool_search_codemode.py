"""Tests de qualite Tool Search, GPS Workflow INV-07, Sandbox AST et Bridge reel (#36)."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

TOOL_ROOT = Path(__file__).resolve().parents[1]
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))

from canal_mcp.mcp_server import ToolSearchMcpDispatcher
from canal_sdk_cli.sdk import ToolSearchCodeModeSdk

IN_MONOREPO = (TOOL_ROOT.parents[1] / "outils_internes").exists()


def test_ast_zero_bare_script_and_line_budget():
    checked = 0
    for folder in ("core", "canal_sdk_cli", "canal_mcp"):
        for py_file in (TOOL_ROOT / folder).rglob("*.py"):
            checked += 1
            src = py_file.read_text(encoding="utf-8")
            assert len(src.splitlines()) <= 350, f"Fichier trop lourd: {py_file}"
            tree = ast.parse(src, filename=str(py_file))
            for node in tree.body:
                assert not isinstance(node, (ast.For, ast.While, ast.With, ast.Try))
                if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                    pytest.fail(f"Appel nu interdit au niveau module dans {py_file}")
    assert checked >= 12


@pytest.mark.skipif(not IN_MONOREPO, reason="Monorepo fleet test only")
def test_tool_search_real_fleet_quality_and_workflow_gps():
    sdk = ToolSearchCodeModeSdk()
    ping = sdk.ping()
    assert ping["indexed_servers"] >= 35
    assert ping["indexed_tools"] >= 90

    voice_hits = sdk.search_tools("cloner voix audio f5_tts", limit=5)
    assert voice_hits["matched_count"] == 5
    assert voice_hits["context_reduction_pct"] >= 85.0
    hit_names = [h["tool_name"] for h in voice_hits["hits"]]
    assert "voice_clone_synthesize" in hit_names

    wf = sdk.inspect_workflow("voice_clone_synthesize")
    assert wf["server_id"] == "35-voice-cloning-studio-mcp"
    assert "voice_clone_synthesize" in wf["recommended_pipeline"]
    assert "input_schema" in wf["tools_details"][0]


def test_codemode_sandbox_blocks_dangerous_ast():
    sdk = ToolSearchCodeModeSdk()
    payloads = [
        "import os\nresult = os.listdir('.')",
        "import subprocess\nresult = subprocess.run(['whoami'])",
        "result = eval('1+1')",
        "result = open('secret.txt').read()",
        "result = ().__class__.__bases__[0].__subclasses__()",
    ]
    for bad_code in payloads:
        res = sdk.execute_codemode(bad_code)
        assert res["status"] == "REJECTED_BY_SANDBOX", f"Payload non bloque: {bad_code}"


@pytest.mark.skipif(not IN_MONOREPO, reason="Monorepo fleet test only")
def test_codemode_live_bridge_chains_search_workflow_invoke():
    sdk = ToolSearchCodeModeSdk()
    script = """
hits = mcp.search("lister profils vocaux", limit=3)
wf = mcp.workflow("voice_profile_list")
srv = wf["server_id"]
res = mcp.call(srv, "voice_profile_list", {})
result = {
    "server_id": srv,
    "pipeline": wf["recommended_pipeline"],
    "profiles": [p["profile_id"] for p in res.get("profiles", [])],
}
"""
    exec_res = sdk.execute_codemode(script, timeout_sec=30)
    assert exec_res["status"] == "COMPLETED", exec_res
    assert "auteur_principal" in exec_res["result"]["profiles"]
    assert len(exec_res["trace"]) == 1
    assert exec_res["trace"][0]["tool_name"] == "voice_profile_list"


def test_mcp_stdio_inv00_and_inv07_contract():
    dispatcher = ToolSearchMcpDispatcher()
    init_res = dispatcher.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_res["id"] == 1
    assert dispatcher.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    tools_res = dispatcher.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = tools_res["result"]["tools"]
    assert len(tools) == 6
    for tool in tools:
        assert f"[CET OUTIL : {tool['name']}]" in tool["description"]
        assert "[NATURE :" in tool["description"]

    bad_call = dispatcher.handle_message(
        {"jsonrpc": "2.0", "id": 99, "method": "tools/call", "params": {"name": "invalid", "arguments": {}}}
    )
    assert bad_call["id"] == 99
    assert bad_call["result"]["isError"] is True
    assert json.loads(bad_call["result"]["content"][0]["text"])["status"] == "UNSUPPORTED_ACTION"


def test_inv20_auth_markers_and_dual_micro_prompts():
    from core.application.discover_tools_usecase import DiscoverToolsUseCase
    from core.domain.entities import IndexedToolEntry

    class _StubCatalog:
        def load_catalog(self, force_refresh: bool = False):
            return [
                IndexedToolEntry(
                    server_id="rdv",
                    server_dir="rdv",
                    tool_name="rdv_list_slots",
                    role_summary="Lister creneaux libres",
                    requires_auth=False,
                    always_load=True,
                    planner_micro_prompt="Passer slot_date au format YYYY-MM-DD.",
                    responder_micro_prompt="Presenter 3 creneaux max par liste a puces.",
                ),
                IndexedToolEntry(
                    server_id="rdv",
                    server_dir="rdv",
                    tool_name="rdv_delete_appointment",
                    role_summary="Supprimer un rendez-vous admin",
                    requires_auth=True,
                    required_roles=["secretary", "practitioner"],
                    planner_micro_prompt="Requiert booking_ref et practitioner_id.",
                    responder_micro_prompt="Confirmer la suppression et proposer un nouveau creneau.",
                ),
            ]

        def list_server_ids(self):
            return ["rdv"]

    uc = DiscoverToolsUseCase(_StubCatalog())
    res_all = uc.execute("rdv", limit=5)
    assert res_all.public_count == 1
    assert res_all.auth_required_count == 1
    assert any(h.planner_micro_prompt and h.responder_micro_prompt for h in res_all.hits)

    res_pub = uc.execute("rdv", limit=5, auth_filter="public")
    assert res_pub.matched_count == 1
    assert res_pub.hits[0].tool_name == "rdv_list_slots"

    res_auth = uc.execute("rdv", limit=5, auth_filter="auth_required")
    assert res_auth.matched_count == 1
    assert res_auth.hits[0].tool_name == "rdv_delete_appointment"
    assert "secretary" in res_auth.hits[0].required_roles


def test_v130_discover_next_action_guidance():
    from core.application.discover_tools_usecase import DiscoverToolsUseCase
    from core.domain.entities import IndexedToolEntry

    class _StubCatalog:
        def load_catalog(self, force_refresh: bool = False):
            return [
                IndexedToolEntry(
                    server_id="billing",
                    server_dir="billing",
                    tool_name="billing_get_invoice_status",
                    role_summary="Check invoice payment status",
                    input_schema={"type": "object", "properties": {"invoice_id": {"type": "string"}}, "required": ["invoice_id"]},
                ),
                IndexedToolEntry(
                    server_id="crm",
                    server_dir="crm",
                    tool_name="crm_get_customer",
                    role_summary="Get customer profile",
                    skill_uri="mcp://skills/crm",
                ),
            ]

        def list_server_ids(self):
            return ["billing", "crm"]

    uc = DiscoverToolsUseCase(_StubCatalog())
    res_plain = uc.execute("invoice status", limit=3)
    assert res_plain.matched_count >= 1
    assert "tool_search_invoke" in res_plain.next_action
    assert "Do NOT ask the user" in res_plain.next_action

    res_skill = uc.execute("crm customer", limit=3)
    assert "tool_search_read_skill" in res_skill.next_action

    res_empty = uc.execute("xyznonexistent999", limit=3)
    assert res_empty.matched_count == 0
    assert "No matching tools found" in res_empty.next_action


def test_v130_invoke_self_healing_recovery():
    from core.application.discover_tools_usecase import DiscoverToolsUseCase
    from core.application.invoke_mcp_tool_usecase import InvokeMcpToolUseCase
    from core.domain.entities import IndexedToolEntry

    class _StubCatalog:
        def load_catalog(self, force_refresh: bool = False):
            return [
                IndexedToolEntry(
                    server_id="billing",
                    server_dir="billing",
                    tool_name="billing_get_invoice_status",
                    role_summary="Check invoice payment status",
                    input_schema={"type": "object", "properties": {"invoice_id": {"type": "string"}}, "required": ["invoice_id"]},
                    skill_uri="mcp://skills/billing",
                )
            ]

        def list_server_ids(self):
            return ["billing"]

        def get_server_config(self, server_id: str):
            if server_id != "billing":
                raise KeyError(server_id)
            return {"command": "python", "args": ["-m", "billing"]}

    class _FailInvoker:
        def call_tool(self, server_id: str, tool_name: str, arguments: dict, timeout_sec: int = 120):
            raise RuntimeError("Should not reach proxy on unknown tool/server")

    catalog = _StubCatalog()
    discover_uc = DiscoverToolsUseCase(catalog)
    invoke_uc = InvokeMcpToolUseCase(catalog, _FailInvoker(), discover_uc=discover_uc)
    res_unknown_tool = invoke_uc.execute("billing", "invoice_status", {"invoice_number": "INV-2026-042"})
    assert res_unknown_tool["status"] == "TOOL_NOT_FOUND_RECOVERY"
    assert res_unknown_tool["suggested_tools"]
    assert res_unknown_tool["suggested_tools"][0]["tool_name"] == "billing_get_invoice_status"
    assert res_unknown_tool["suggested_tools"][0]["required_args"] == ["invoice_id"]
    assert "tool_search_invoke" in res_unknown_tool["next_action"]

    res_unknown_server = invoke_uc.execute("unknown_srv", "invoice_status", {})
    assert res_unknown_server["status"] == "TOOL_NOT_FOUND_RECOVERY"
    assert res_unknown_server["suggested_tools"]


def test_v130_skill_read_gate_enforces_sequence():
    from core.application.discover_tools_usecase import DiscoverToolsUseCase
    from core.application.invoke_mcp_tool_usecase import InvokeMcpToolUseCase
    from core.domain.entities import IndexedToolEntry

    class _StubCatalog:
        def load_catalog(self, force_refresh: bool = False):
            return [
                IndexedToolEntry(
                    server_id="billing",
                    server_dir="billing",
                    tool_name="billing_get_invoice_status",
                    role_summary="Check invoice payment status",
                    input_schema={"type": "object", "properties": {"invoice_id": {"type": "string"}}, "required": ["invoice_id"]},
                    skill_uri="mcp://skills/billing",
                )
            ]

        def list_server_ids(self):
            return ["billing"]

        def get_server_config(self, server_id: str):
            return {"command": "python", "args": ["-m", "billing"]}

    class _OkProxy:
        def call_tool(self, server_id: str, tool_name: str, arguments: dict, timeout_sec: int = 120):
            return {"status": "PAID", "invoice_id": arguments.get("invoice_id")}

    catalog = _StubCatalog()
    discover_uc = DiscoverToolsUseCase(catalog)
    disc_res = discover_uc.execute("invoice", limit=3)
    assert "Do NOT call tool_search_invoke in the same turn" in disc_res.next_action

    read_skills: set[str] = set()
    invoke_uc = InvokeMcpToolUseCase(catalog, _OkProxy(), discover_uc=discover_uc, read_skills=read_skills)

    blocked = invoke_uc.execute("billing", "billing_get_invoice_status", {"invoice_id": "INV-2026-042"})
    assert blocked["status"] == "SKILL_READ_REQUIRED"
    assert blocked["required_skill_uri"] == "mcp://skills/billing"

    read_skills.add("mcp://skills/billing")
    allowed = invoke_uc.execute("billing", "billing_get_invoice_status", {"invoice_id": "INV-2026-042"})
    assert allowed["status"] == "PAID"


def test_codemode_blocks_trystar_dunders_and_returns_nonblocking_on_timeout():
    import time
    from core.infrastructure.ast_codemode_sandbox_adapter import AstCodeModeSandboxAdapter

    adapter = AstCodeModeSandboxAdapter()

    dunder_res = adapter.execute_script("result = ().__doc__", mcp_bridge=None)
    assert dunder_res.status == "REJECTED_BY_SANDBOX"

    trystar_res = adapter.execute_script("try:\n    x = 1\nexcept* ValueError:\n    x = 2\nresult = x", mcp_bridge=None)
    assert trystar_res.status == "REJECTED_BY_SANDBOX"

    class _SlowBridge:
        trace = []

        def call(self, *_args, **_kwargs):
            time.sleep(0.7)
            return {"status": "OK"}

    res = adapter.execute_script("result = mcp.call('s', 't', {})", mcp_bridge=_SlowBridge(), timeout_sec=0.1)
    assert res.status == "TIMEOUT"
    assert res.elapsed_ms < 500.0
