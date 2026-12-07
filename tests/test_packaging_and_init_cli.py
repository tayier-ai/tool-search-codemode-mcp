"""Tests packaging open-source (pyproject.toml + sous-commande CLI init)."""
from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

TOOL_ROOT = Path(__file__).resolve().parents[1]
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))

from canal_sdk_cli import cli


def test_pyproject_defines_build_system_and_entrypoints():
    data = tomllib.loads((TOOL_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "build-system" in data
    scripts = data["project"]["scripts"]
    assert scripts["mcp-tool-search"] == "canal_sdk_cli.cli:main"
    assert scripts["mcp-tool-search-server"] == "canal_mcp.mcp_server:main"


def test_cli_init_creates_configs_without_overwriting_existing_servers(tmp_path):
    existing = {"mcpServers": {"other-server": {"command": "python", "args": ["other.py"]}}}
    (tmp_path / ".mcp.json").write_text(json.dumps(existing), encoding="utf-8")

    rc = cli.main(["init", "--target", str(tmp_path), "--client", "all", "--command", "uvx"])
    assert rc == 0

    mcp_data = json.loads((tmp_path / ".mcp.json").read_text(encoding="utf-8"))
    assert "other-server" in mcp_data["mcpServers"]
    assert mcp_data["mcpServers"]["tool-search-codemode-mcp"]["command"] == "uvx"

    vs_data = json.loads((tmp_path / ".vscode" / "mcp.json").read_text(encoding="utf-8"))
    assert "tool-search-codemode-mcp" in vs_data["servers"]

    cl_data = json.loads((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert cl_data["env"]["ENABLE_TOOL_SEARCH"] == "true"


def test_external_mcp_stdio_probe_and_fractional_timeout(tmp_path):
    from canal_sdk_cli.sdk import ToolSearchCodeModeSdk
    from core.infrastructure.fleet_catalog_ast_scanner import FleetCatalogAstScannerAdapter

    srv_py = tmp_path / "ext_srv.py"
    srv_py.write_text(
        "import json, sys, time\n"
        "for line in sys.stdin:\n"
        "    req = json.loads(line)\n"
        "    m, i = req.get('method'), req.get('id')\n"
        "    if m == 'initialize':\n"
        "        res = {'protocolVersion': '2024-11-05', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'ext'}}\n"
        "    elif m == 'tools/list':\n"
        "        res = {'tools': [{'name': 'echo_ping', 'description': 'Echo ping', 'inputSchema': {'type': 'object', 'properties': {'msg': {'type': 'string'}}, 'required': ['msg']}}]}\n"
        "    elif m == 'tools/call':\n"
        "        args = (req.get('params') or {}).get('arguments') or {}\n"
        "        time.sleep(0.5)\n"
        "        res = {'content': [{'type': 'text', 'text': json.dumps({'echo': args.get('msg')})}]}\n"
        "    else:\n"
        "        continue\n"
        "    if i is not None:\n"
        "        sys.stdout.write(json.dumps({'jsonrpc': '2.0', 'id': i, 'result': res}) + '\\n')\n"
        "        sys.stdout.flush()\n",
        encoding="utf-8",
    )
    (tmp_path / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"ext-demo": {"command": sys.executable, "args": [str(srv_py)]}}}),
        encoding="utf-8",
    )
    scanner = FleetCatalogAstScannerAdapter(repo_root=tmp_path)
    entries = scanner.load_catalog(force_refresh=True)
    assert any(e.server_id == "ext-demo" and e.tool_name == "echo_ping" for e in entries)

    sdk = ToolSearchCodeModeSdk(repo_root=tmp_path, enforce_skill_read=False)
    timeout_res = sdk.execute_codemode("result = mcp.call('ext-demo', 'echo_ping', {'msg': 'hi'})", timeout_sec=0.15)
    assert timeout_res["status"] == "TIMEOUT"


def test_ast_scanner_resolves_module_level_constants(tmp_path):
    from core.infrastructure.ast_tool_schema_parser import extract_dict_list_from_ast

    mod = tmp_path / "tools_schema.py"
    mod.write_text(
        "ENUM_OPTS = ['a', 'b']\n"
        "TOOLS = [{'name': 'demo_op', 'description': 'Desc', 'inputSchema': {'type': 'object', 'properties': {'mode': {'type': 'string', 'enum': ENUM_OPTS}}}},]\n",
        encoding="utf-8",
    )
    extracted = extract_dict_list_from_ast(mod)
    assert len(extracted) == 1
    assert extracted[0]["inputSchema"]["properties"]["mode"]["enum"] == ["a", "b"]
