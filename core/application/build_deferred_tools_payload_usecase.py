"""Use Case 6 : Génère le tableau `tools` NATIF (defer_loading) pour une API LLM.

Contrairement à la passerelle #36 (routeur d'outils maison, utile dans un IDE dont on ne
contrôle pas la requête), ce use case sert un backend qui ÉCRIT lui-même la requête API :
il transforme des définitions MCP (`tools/list`) en tableau `tools` avec Tool Search natif.

Formats (simplifiés — à confirmer dans la doc officielle de chaque fournisseur) :
  * anthropic : outil `tool_search_tool_bm25_20251119` (ou `_regex_`) + outils `defer_loading: true`
  * openai    : outil `{"type": "tool_search"}` + fonctions `defer_loading: true` (Responses API)
"""
from __future__ import annotations

import json
from typing import Any, Dict, Iterable, List, Sequence

ANTHROPIC_SEARCH_VARIANTS = {
    "bm25": {"type": "tool_search_tool_bm25_20251119", "name": "tool_search_tool_bm25"},
    "regex": {"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"},
}


class BuildDeferredToolsPayloadUseCase:
    """Pur et sans I/O : reçoit des définitions MCP, renvoie un payload `tools` prêt à envoyer."""

    def execute(
        self,
        mcp_tools: Sequence[Dict[str, Any]],
        provider: str,
        always_loaded: Iterable[str] = (),
        anthropic_variant: str = "bm25",
    ) -> Dict[str, Any]:
        keep = set(always_loaded)
        if provider == "anthropic":
            if anthropic_variant not in ANTHROPIC_SEARCH_VARIANTS:
                raise ValueError(f"anthropic_variant inconnu : {anthropic_variant}")
            tools: List[Dict[str, Any]] = [dict(ANTHROPIC_SEARCH_VARIANTS[anthropic_variant])]
            for t in mcp_tools:
                entry = {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "input_schema": t.get("inputSchema") or {"type": "object", "properties": {}},
                }
                if t["name"] not in keep:
                    entry["defer_loading"] = True
                tools.append(entry)
        elif provider == "openai":
            tools = [{"type": "tool_search"}]
            for t in mcp_tools:
                entry = {
                    "type": "function",
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t.get("inputSchema") or {"type": "object", "properties": {}},
                }
                if t["name"] not in keep:
                    entry["defer_loading"] = True
                tools.append(entry)
        else:
            raise ValueError(f"provider inconnu : {provider} (attendu : anthropic | openai)")

        deferred = [t for t in tools if t.get("defer_loading")]
        visible = [t for t in tools if not t.get("defer_loading")]
        # Estimation grossière chars/4 : à REMPLACER par une mesure réelle du tokenizer du fournisseur.
        est = lambda items: len(json.dumps(items, ensure_ascii=False)) // 4
        return {
            "provider": provider,
            "tools": tools,
            "stats": {
                "total": len(mcp_tools),
                "deferred": len(deferred),
                "visible_at_start": len(visible),
                "est_tokens_visible_at_start": est(visible),
                "est_tokens_if_all_loaded": est(
                    [{k: v for k, v in t.items() if k != "defer_loading"} for t in tools]
                ),
            },
        }
