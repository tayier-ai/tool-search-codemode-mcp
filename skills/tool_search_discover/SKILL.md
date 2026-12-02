---
name: tool_search_discover
uri: skill://36_tool_search_codemode_mcp/tools/tool_search_discover
global_skill_uri: skill://36_tool_search_codemode_mcp/global
description: "[NATURE : SCRIPT_PUR] ROLE : Rechercher dynamiquement dans l'index des serveurs MCP (38+ outils) par besoin metier. DECLENCHEUR : Quand l'agent cherche quel outil MCP appeler pour "
---

# Tool Skill — `tool_search_discover`

- **Serveur :** `36_tool_search_codemode_mcp`
- **URI :** `skill://36_tool_search_codemode_mcp/tools/tool_search_discover`
- **Skill Global :** `skill://36_tool_search_codemode_mcp/global`

## Micro-Prompt & Pipeline (INV-07)

[NATURE : SCRIPT_PUR] ROLE : Rechercher dynamiquement dans l'index des serveurs MCP (38+ outils) par besoin metier. DECLENCHEUR : Quand l'agent cherche quel outil MCP appeler pour une tache precise. OPERATION : Scanne l'index AST de la flotte, score les correspondances et renvoie top K + GPS workflow. SORTIE : Liste ordonnee (server_id, tool_name, role, workflow_pipeline, inputSchema, reduction_pct). PIPELINES SEQUENTIELLES : 1) Intention : Identifier les outils pertinents avec reduction >80% du contexte initial. 2) Sequence : [CET OUTIL : tool_search_discover] -> tool_search_inspect_workflow -> tool_search_invoke.

## Paramètres d'Entrée

- `query` (`string`, requis) : Besoin metier ou mots-cles (FR/EN).
- `limit` (`integer`, optionnel)
- `server_filter` (`string`, optionnel)
