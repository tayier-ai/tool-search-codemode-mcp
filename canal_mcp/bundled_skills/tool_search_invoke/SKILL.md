---
name: tool_search_invoke
uri: skill://36_tool_search_codemode_mcp/tools/tool_search_invoke
global_skill_uri: skill://36_tool_search_codemode_mcp/global
description: "[NATURE : SCRIPT_PUR] ROLE : Invoquer dynamiquement n'importe quel outil decouvert via Tool Search (proxy stdio isole). DECLENCHEUR : Apres identification du couple (server_id, too"
---

# Tool Skill — `tool_search_invoke`

- **Serveur :** `36_tool_search_codemode_mcp`
- **URI :** `skill://36_tool_search_codemode_mcp/tools/tool_search_invoke`
- **Skill Global :** `skill://36_tool_search_codemode_mcp/global`

## Micro-Prompt & Pipeline (INV-07)

[NATURE : SCRIPT_PUR] ROLE : Invoquer dynamiquement n'importe quel outil decouvert via Tool Search (proxy stdio isole). DECLENCHEUR : Apres identification du couple (server_id, tool_name) et de son inputSchema. OPERATION : Valide le serveur contre la liste blanche .mcp.json et execute tools/call JSON-RPC 2.0. SORTIE : Resultat JSON brut retourne par le serveur cible. PIPELINES SEQUENTIELLES : 1) Intention : Executer un outil unitaire decouvert a la volee. 2) Sequence : tool_search_discover -> tool_search_inspect_workflow -> [CET OUTIL : tool_search_invoke].

## Paramètres d'Entrée

- `server_id` (`string`, requis)
- `tool_name` (`string`, requis)
- `arguments` (`object`, optionnel)
- `timeout_sec` (`integer`, optionnel)
