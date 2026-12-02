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
