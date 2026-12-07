"""Tests Pytest — Skills over MCP (skill:// URI, resources/list, resources/read) sur MCP #36."""
from __future__ import annotations

import sys
from pathlib import Path
import pytest

TOOL_ROOT = Path(__file__).resolve().parents[1]
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))

from canal_mcp.mcp_server import ToolSearchMcpDispatcher
from canal_sdk_cli.sdk import ToolSearchCodeModeSdk


def test_initialize_exposes_resources_capability():
    disp = ToolSearchMcpDispatcher()
    res = disp.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    caps = res["result"]["capabilities"]
    assert "resources" in caps
    assert "tools" in caps


def test_skills_list_and_get_expose_sha256_manifest(tmp_path):
    import hashlib

    # Standalone fixture so this test works in both monorepo and public standalone repo
    gdir = tmp_path / ".agents" / "skills" / "00_global"
    tdir = tmp_path / ".agents" / "skills" / "demo_tool"
    gdir.mkdir(parents=True)
    tdir.mkdir(parents=True)
    (gdir / "SKILL.md").write_text("---\nname: demo-global\ndescription: Global skill\n---\n# Global", encoding="utf-8")
    (tdir / "SKILL.md").write_text("---\nname: demo_tool\n---\n# Tool\nDetails", encoding="utf-8")

    disp = ToolSearchMcpDispatcher(sdk=ToolSearchCodeModeSdk(repo_root=tmp_path))
    caps = disp.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})["result"]["capabilities"]
    assert "io.modelcontextprotocol/skills" in caps["extensions"]

    listed = disp.handle_message({"jsonrpc": "2.0", "id": 2, "method": "skills/list"})["result"]["skills"]
    assert listed, "au moins une skill physique attendue"
    assert all(s["uri"].endswith("/global") for s in listed), "skills/list ne doit exposer que les skills globaux"
    entry = listed[0]
    assert entry["resources"][0]["digest"].startswith("sha256:")

    got = disp.handle_message({"jsonrpc": "2.0", "id": 3, "method": "skills/get", "params": {"uri": entry["uri"]}})["result"]
    assert got["uri"] == entry["uri"]

    tool_uri = "skill://agents/tools/demo_tool"
    got_tool = disp.handle_message({"jsonrpc": "2.0", "id": 31, "method": "skills/get", "params": {"uri": tool_uri}})["result"]
    assert got_tool["uri"] == tool_uri
    read_tool = disp.handle_message({"jsonrpc": "2.0", "id": 32, "method": "resources/read", "params": {"uri": tool_uri}})
    assert "# Tool" in read_tool["result"]["contents"][0]["text"]

    # L'intégrité se vérifie contre le contenu lu via resources/read (SHA-256 != confiance).
    read = disp.handle_message({"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": entry["uri"]}})
    raw = read["result"]["contents"][0]["text"].encode("utf-8")
    assert entry["resources"][0]["digest"] == f"sha256:{hashlib.sha256(raw).hexdigest()}"
    assert entry["resources"][0]["size"] == len(raw)

    missing = disp.handle_message({"jsonrpc": "2.0", "id": 5, "method": "skills/get", "params": {"uri": "skill://nope/global"}})
    assert "error" in missing


def test_external_skills_dir_via_env(tmp_path, monkeypatch):
    ext = tmp_path / "my-ext" / "skills" / "demo_tool"
    ext.mkdir(parents=True)
    (ext / "SKILL.md").write_text("---\nname: demo_tool\n---\n# Demo\nOK", encoding="utf-8")
    monkeypatch.setenv("MCP_SKILLS_DIRS", str(tmp_path / "my-ext" / "skills"))
    disp = ToolSearchMcpDispatcher()
    call_res = disp.sdk.read_skill("skill://my-ext/tools/demo_tool")
    assert call_res["status"] == "OK"
    assert "# Demo" in call_res["text"]


def test_bundled_skills_discovered_in_empty_workspace(tmp_path):
    disp = ToolSearchMcpDispatcher(sdk=ToolSearchCodeModeSdk(repo_root=tmp_path))
    listed = disp.handle_message({"jsonrpc": "2.0", "id": 10, "method": "skills/list"})["result"]["skills"]
    assert any("tool_search_codemode_mcp" in s["uri"] and s["uri"].endswith("/global") for s in listed)
    target_uri = next(s["uri"] for s in listed if "tool_search_codemode_mcp" in s["uri"])
    read_res = disp.sdk.read_skill(target_uri)
    assert read_res["status"] == "OK"
    assert len(read_res["text"]) > 20
