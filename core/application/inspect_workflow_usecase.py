"""Use Case 2 : Inspection complete du GPS Workflow d'un outil ou serveur."""
from __future__ import annotations

from typing import Dict, List

from core.domain.entities import IndexedToolEntry
from core.domain.ports import IFleetCatalogPort


class InspectWorkflowUseCase:
    """Restitue l'ordre exact de la pipeline INV-07 et les signatures SDK associees."""

    def __init__(self, catalog_port: IFleetCatalogPort):
        self._catalog = catalog_port

    def execute(self, target: str) -> Dict[str, object]:
        needle = (target or "").strip().lower()
        if not needle:
            raise ValueError("Parametre 'target' (nom d'outil ou server_id) requis.")

        catalog = self._catalog.load_catalog()
        matches: List[IndexedToolEntry] = [
            e for e in catalog if e.tool_name.lower() == needle or e.server_id.lower() == needle
        ]
        if not matches:
            matches = [
                e for e in catalog if needle in e.tool_name.lower() or needle in e.server_id.lower()
            ][:5]
        if not matches:
            raise KeyError(f"Aucun outil ou serveur correspondant a '{target}'.")

        primary = matches[0]
        siblings = [e.tool_name for e in catalog if e.server_id == primary.server_id]
        return {
            "target": target,
            "server_id": primary.server_id,
            "server_tools_count": len(siblings),
            "server_tools": siblings,
            "recommended_pipeline": primary.workflow_pipeline,
            "workflow_gps_raw": primary.workflow_raw,
            "tools_details": [m.model_dump() for m in matches],
        }
