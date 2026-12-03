"""Tests : #36 reste une passerelle complète même si .mcp.json utilise un profil léger."""
from __future__ import annotations

import json
import sys
from pathlib import Path
import pytest

TOOL_ROOT = Path(__file__).resolve().parents[1]
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))

from core.infrastructure.fleet_catalog_ast_scanner import FleetCatalogAstScannerAdapter
from canal_mcp.mcp_server import ToolSearchMcpDispatcher

pytestmark = pytest.mark.skipif(not (TOOL_ROOT.parents[1] / "outils_internes").exists(), reason="Monorepo fleet test only")


def test_scanner_keeps_full_fleet_when_mcp_json_is_gateway_only(tmp_path):
    # Même si .mcp.json n'expose que #36, la passerelle doit retrouver toute FLEET_REGISTRY.
    fake_mcp = tmp_path / ".mcp.json"
    fake_mcp.write_text(
        json.dumps({"mcpServers": {"36-tool-search-codemode-mcp": {"command": "python", "args": ["outils_internes/36_tool_search_codemode_mcp/canal_mcp/mcp_server.py"]}}}),
        encoding="utf-8",
    )
    scanner = FleetCatalogAstScannerAdapter()
    scanner.mcp_json_path = fake_mcp
    scanner.load_catalog(force_refresh=True)
    ids = set(scanner.list_server_ids())
    assert "02-decoupeur-catalogue-pdf" in ids
    assert "19-text-to-video-factory" in ids
    assert "m09-historien-semantic-vault" in ids
    assert "31-synthetic-client-ui-agent-validator-mcp" in ids


def test_gateway_can_discover_and_invoke_server_absent_from_slim_mcp_json():
    disp = ToolSearchMcpDispatcher()
    found = disp.sdk.search_tools("video_studio_get_pipelines", limit=3, server_filter="19")
    assert found["matched_count"] >= 1
    res = disp.sdk.invoke_tool("19-text-to-video-factory", "video_studio_get_pipelines", {})
    payload = res.get("result", res)
    assert payload.get("status") in ("OK", "SUCCESS")


def test_fleet_profiles_include_gateway_and_drop_duplicate():
    mcp_shared_parent = TOOL_ROOT.parent
    if str(mcp_shared_parent) not in sys.path:
        sys.path.insert(0, str(mcp_shared_parent))
    from mcp_shared.fleet_registry import FLEET_REGISTRY
    from mcp_shared.fleet_profiles import select_fleet_profile

    gw = select_fleet_profile(FLEET_REGISTRY, "gateway")
    core = select_fleet_profile(FLEET_REGISTRY, "project-core")
    full = select_fleet_profile(FLEET_REGISTRY, "full", dedup=True)
    assert "36-tool-search-codemode-mcp" in gw
    assert set(gw).issubset(set(core))
    assert "07-codefocus-precicd-auditor" not in full  # doublon de codefocus
    assert "23-hotel-concierge-agent-mcp" not in full  # cassé hors 05_AGENT_STORE
    assert FLEET_REGISTRY["19-text-to-video-factory"]["env"]["MCP19_TOOLS_PROFILE"] == "entrypoints"


def test_injection_1_exposes_compact_fleet_directory_in_initialize_and_tools_list():
    disp = ToolSearchMcpDispatcher()
    init_res = disp.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})["result"]
    assert "19-text-to-video-factory" in init_res["instructions"]
    tools = disp.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
    discover = next(t for t in tools if t["name"] == "tool_search_discover")
    assert "19-text-to-video-factory" in discover["description"]
    assert "18-youtube-decoder-knowledge-engine" in discover["description"]
