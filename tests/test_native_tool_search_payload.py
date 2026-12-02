"""Tests : génération du payload Tool Search natif (defer_loading) — Anthropic & OpenAI."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

TOOL_ROOT = Path(__file__).resolve().parents[1]
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))

from core.application.build_deferred_tools_payload_usecase import BuildDeferredToolsPayloadUseCase

MCP_TOOLS = [
    {"name": "list_open_orders", "description": "Liste les commandes.", "inputSchema": {"type": "object", "properties": {"customer_id": {"type": "string"}}}},
    {"name": "send_invoice", "description": "Envoie une facture.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ping", "description": "Ping."},
]


def test_anthropic_defers_all_but_search_and_always_loaded():
    out = BuildDeferredToolsPayloadUseCase().execute(MCP_TOOLS, "anthropic", always_loaded=["ping"])
    tools = out["tools"]
    assert tools[0]["type"] == "tool_search_tool_bm25_20251119"
    by_name = {t["name"]: t for t in tools[1:]}
    assert by_name["list_open_orders"]["defer_loading"] is True
    assert "defer_loading" not in by_name["ping"]
    assert "input_schema" in by_name["send_invoice"]
    assert out["stats"]["deferred"] == 2 and out["stats"]["visible_at_start"] == 2


def test_openai_uses_tool_search_and_function_format():
    out = BuildDeferredToolsPayloadUseCase().execute(MCP_TOOLS, "openai")
    assert out["tools"][0] == {"type": "tool_search"}
    fn = out["tools"][1]
    assert fn["type"] == "function" and fn["defer_loading"] is True and "parameters" in fn


def test_unknown_provider_rejected_and_tokens_estimate_decreases():
    with pytest.raises(ValueError):
        BuildDeferredToolsPayloadUseCase().execute(MCP_TOOLS, "other")
    s = BuildDeferredToolsPayloadUseCase().execute(MCP_TOOLS, "anthropic")["stats"]
    assert s["est_tokens_visible_at_start"] < s["est_tokens_if_all_loaded"]
