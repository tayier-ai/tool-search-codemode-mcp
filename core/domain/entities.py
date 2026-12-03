"""Entites de domaine pour la decouverte d'outils (Tool Search) et Code Mode."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IndexedToolEntry(BaseModel):
    """Fiche indexee d'un outil MCP avec son GPS workflow et contrat complet."""

    server_id: str
    server_dir: str
    tool_name: str
    nature: str = "SCRIPT_PUR"
    role_summary: str = ""
    full_description: str = ""
    workflow_pipeline: List[str] = Field(default_factory=list)
    workflow_raw: str = ""
    input_schema: Dict[str, Any] = Field(default_factory=dict)
    sdk_class: str = ""
    sdk_methods: List[str] = Field(default_factory=list)
    entrypoint_path: str = ""
    requires_auth: bool = False
    required_roles: List[str] = Field(default_factory=list)
    always_load: bool = False
    planner_micro_prompt: str = ""
    responder_micro_prompt: str = ""
    global_skill_uri: str = ""
    skill_uri: str = ""
    score: float = 0.0


class ToolSearchResult(BaseModel):
    """Resultat d'une recherche dynamique Tool Search avec economie de contexte."""

    query: str
    total_indexed_tools: int
    total_indexed_servers: int
    matched_count: int
    context_reduction_pct: float
    public_count: int = 0
    auth_required_count: int = 0
    hits: List[IndexedToolEntry] = Field(default_factory=list)
    next_action: str = ""


class CodeModeTraceStep(BaseModel):
    """Trace auditee d'un appel MCP execute depuis le bac a sable Code Mode."""

    server_id: str
    tool_name: str
    status: str
    elapsed_ms: float


class CodeModeExecutionResult(BaseModel):
    """Resultat structure et audite d'une execution Python en bac a sable AST."""

    status: str
    result: Any = None
    stdout_logs: List[str] = Field(default_factory=list)
    trace: List[CodeModeTraceStep] = Field(default_factory=list)
    elapsed_ms: float = 0.0
    error: Optional[str] = None
