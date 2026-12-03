"""Use Case 1 : Decouverte dynamique Tool Search avec scoring bilingue et workflow."""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional

from core.domain.entities import IndexedToolEntry, ToolSearchResult
from core.domain.ports import IFleetCatalogPort

SYNONYM_GROUPS = [
    {"voice", "voix", "cloner", "cloning", "clone", "tts", "audio", "wav", "f5_tts", "qwen3"},
    {"video", "short", "mp4", "montage", "cinema", "spot"},
    {"devis", "quote", "estimate", "pricing", "chiffrage"},
    {"audit", "codefocus", "quality", "splitter", "preflight"},
    {"deploy", "docker", "production", "rollback"},
    {"ui", "frontend", "react", "browser", "playwright"},
]


def _normalize_tokens(text: str) -> List[str]:
    decomposed = unicodedata.normalize("NFKD", (text or "").lower())
    ascii_str = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9_]{2,}", ascii_str)


def _expand_query_tokens(tokens: List[str]) -> List[str]:
    expanded = list(tokens)
    for tok in tokens:
        for group in SYNONYM_GROUPS:
            if tok in group:
                expanded.extend(group)
    return list(dict.fromkeys(expanded))


class DiscoverToolsUseCase:
    """Recherche les outils les plus pertinents et mesure l'economie de contexte."""

    def __init__(self, catalog_port: IFleetCatalogPort):
        self._catalog = catalog_port

    def execute(
        self,
        query: str,
        limit: int = 6,
        server_filter: Optional[str] = None,
        auth_filter: Optional[str] = None,
    ) -> ToolSearchResult:
        catalog = self._catalog.load_catalog()
        raw_tokens = _normalize_tokens(query)
        q_tokens = _expand_query_tokens(raw_tokens)

        scored: List[IndexedToolEntry] = []
        for entry in catalog:
            if server_filter and server_filter.lower() not in entry.server_id.lower():
                continue
            if auth_filter == "public" and entry.requires_auth:
                continue
            if auth_filter == "auth_required" and not entry.requires_auth:
                continue
            name_text = f"{entry.tool_name} {entry.server_id}".lower().replace("-", "_")
            role_text = f"{entry.role_summary} {' '.join(entry.workflow_pipeline)}".lower().replace("-", "_")
            full_text = entry.full_description.lower().replace("-", "_")

            score = 0.0
            for tok in raw_tokens:
                if tok in name_text:
                    score += 6.0
                if tok in role_text:
                    score += 3.5
                if tok in full_text:
                    score += 1.5
            for tok in q_tokens:
                if tok not in raw_tokens:
                    if tok in name_text:
                        score += 2.2
                    elif tok in role_text:
                        score += 1.2

            if not raw_tokens or score > 0:
                scored.append(entry.model_copy(update={"score": round(score, 2)}))

        scored.sort(key=lambda item: (-item.score, item.server_id, item.tool_name))
        top_hits = scored[: max(1, min(20, int(limit)))]

        total_tools = len(catalog)
        total_servers = len(self._catalog.list_server_ids())
        reduction = 0.0
        if total_tools > 0:
            reduction = round((1.0 - (len(top_hits) / total_tools)) * 100.0, 1)

        public_count = sum(1 for item in top_hits if not item.requires_auth)
        auth_required_count = sum(1 for item in top_hits if item.requires_auth)

        if any(h.skill_uri or h.global_skill_uri for h in top_hits):
            next_action = (
                "MANDATORY NEXT STEP: Call ONLY tool_search_read_skill(uri) first using the hit's skill_uri to load the required rules. "
                "Do NOT call tool_search_invoke in the same turn; wait for the skill content first."
            )
        elif top_hits:
            next_action = (
                "Immediately call tool_search_invoke(server_id, tool_name, arguments) for the best matching hit "
                "using values from the user request. Do NOT ask the user for parameters already provided in their message."
            )
        else:
            next_action = "No matching tools found; try broader keywords with tool_search_discover."

        return ToolSearchResult(
            query=query,
            total_indexed_tools=total_tools,
            total_indexed_servers=total_servers,
            matched_count=len(top_hits),
            context_reduction_pct=max(0.0, reduction),
            public_count=public_count,
            auth_required_count=auth_required_count,
            hits=top_hits,
            next_action=next_action,
        )
