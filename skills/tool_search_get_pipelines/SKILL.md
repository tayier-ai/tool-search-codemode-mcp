---
name: tool_search_get_pipelines
uri: skill://36_tool_search_codemode_mcp/tools/tool_search_get_pipelines
global_skill_uri: skill://36_tool_search_codemode_mcp/global
description: "[NATURE : DOC_PURE] ROLE : Retourner les pipelines conseillees de Tool Search et du Code Mode sandboxe (#36). DECLENCHEUR : Avant d'explorer la flotte MCP ou de composer un script "
---

# Tool Skill — `tool_search_get_pipelines`

- **Serveur :** `36_tool_search_codemode_mcp`
- **URI :** `skill://36_tool_search_codemode_mcp/tools/tool_search_get_pipelines`
- **Skill Global :** `skill://36_tool_search_codemode_mcp/global`

## Micro-Prompt & Pipeline (INV-07)

[NATURE : DOC_PURE] ROLE : Retourner les pipelines conseillees de Tool Search et du Code Mode sandboxe (#36). DECLENCHEUR : Avant d'explorer la flotte MCP ou de composer un script multi-outils. OPERATION : Explique l'usage GPS workflow + execution sandboxee sans charger tous les schemas. SORTIE : Guide des pipelines et regles de securite AST. PIPELINES SEQUENTIELLES : 1) Intention : Trouver le bon outil, lire son workflow complet puis l'executer sans fuite de tokens. 2) Sequence : [CET OUTIL : tool_search_get_pipelines] -> tool_search_discover -> tool_search_inspect_workflow -> tool_search_invoke / code_mode_execute.

## Paramètres d'Entrée

- Aucun paramètre requis.
