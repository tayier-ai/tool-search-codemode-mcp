---
name: tool_search_inspect_workflow
uri: skill://36_tool_search_codemode_mcp/tools/tool_search_inspect_workflow
global_skill_uri: skill://36_tool_search_codemode_mcp/global
description: "[NATURE : SCRIPT_PUR] ROLE : Recuperer le GPS Workflow complet (pipeline ordonnee + schema JSON + SDK) d'un outil ou serveur. DECLENCHEUR : Apres tool_search_discover pour lire l'i"
---

# Tool Skill — `tool_search_inspect_workflow`

- **Serveur :** `36_tool_search_codemode_mcp`
- **URI :** `skill://36_tool_search_codemode_mcp/tools/tool_search_inspect_workflow`
- **Skill Global :** `skill://36_tool_search_codemode_mcp/global`

## Micro-Prompt & Pipeline (INV-07)

[NATURE : SCRIPT_PUR] ROLE : Recuperer le GPS Workflow complet (pipeline ordonnee + schema JSON + SDK) d'un outil ou serveur. DECLENCHEUR : Apres tool_search_discover pour lire l'integralite des etapes amont/aval sans troncature. OPERATION : Extrait la description complete, les outils freres du meme serveur et les methodes SDK. SORTIE : Fiche workflow complete et exploitable directement. PIPELINES SEQUENTIELLES : 1) Intention : Eviter les erreurs d'appel en lisant le workflow INV-07 complet avant invocation. 2) Sequence : tool_search_discover -> [CET OUTIL : tool_search_inspect_workflow] -> tool_search_invoke / code_mode_execute.

## Paramètres d'Entrée

- `target` (`string`, requis) : Nom d'outil ou server_id.
