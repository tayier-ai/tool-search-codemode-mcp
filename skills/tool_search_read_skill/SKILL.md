---
name: tool_search_read_skill
uri: skill://36_tool_search_codemode_mcp/tools/tool_search_read_skill
global_skill_uri: skill://36_tool_search_codemode_mcp/global
description: "[NATURE : DOC_PURE] ROLE : Charger a la demande le guide Markdown exact d'un serveur (Global Skill) ou d'un outil via son URI `skill://` (Skills over MCP). DECLENCHEUR : Apres tool"
---

# Tool Skill — `tool_search_read_skill`

- **Serveur :** `36_tool_search_codemode_mcp`
- **URI :** `skill://36_tool_search_codemode_mcp/tools/tool_search_read_skill`
- **Skill Global :** `skill://36_tool_search_codemode_mcp/global`

## Micro-Prompt & Pipeline (INV-07)

[NATURE : DOC_PURE] ROLE : Charger a la demande le guide Markdown exact d'un serveur (Global Skill) ou d'un outil via son URI `skill://` (Skills over MCP). DECLENCHEUR : Apres tool_search_discover lorsque l'agent a besoin du mode d'emploi complet avant d'invoquer. OPERATION : Lit la ressource `skill://<server>/global` ou `skill://<server>/tools/<tool>` sans charger tout le catalogue au Tour 1. SORTIE : Contenu Markdown complet (mimeType: text/markdown). PIPELINES SEQUENTIELLES : 1) Intention : Progressive Skill Disclosure a la demande. 2) Sequence : tool_search_discover -> [CET OUTIL : tool_search_read_skill] -> tool_search_invoke.

## Paramètres d'Entrée

- `uri` (`string`, requis) : URI MCP skill://<server>/global ou skill://<server>/tools/<tool>.
