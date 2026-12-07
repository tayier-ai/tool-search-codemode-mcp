---
name: code_mode_execute
uri: skill://36_tool_search_codemode_mcp/tools/code_mode_execute
global_skill_uri: skill://36_tool_search_codemode_mcp/global
description: "[NATURE : SCRIPT_PUR] ROLE : Executer en bac a sable AST un script Python orchestrant plusieurs outils via mcp.call(). DECLENCHEUR : Pour enchainer plusieurs etapes MCP en un seul "
---

# Tool Skill — `code_mode_execute`

- **Serveur :** `36_tool_search_codemode_mcp`
- **URI :** `skill://36_tool_search_codemode_mcp/tools/code_mode_execute`
- **Skill Global :** `skill://36_tool_search_codemode_mcp/global`

## Micro-Prompt & Pipeline (INV-07)

[NATURE : SCRIPT_PUR] ROLE : Executer en bac a sable AST un script Python orchestrant plusieurs outils via mcp.call(). DECLENCHEUR : Pour enchainer plusieurs etapes MCP en un seul tour avec logique conditionnelle Python. OPERATION : Valide l'AST (zero import systeme, zero eval/open), execute avec timeout et trace chaque appel. SORTIE : Variable `result`, logs print et trace horodatee de tous les appels MCP. PIPELINES SEQUENTIELLES : 1) Intention : Remplacer N allers-retours LLM par un pipeline Python audite. 2) Sequence : tool_search_discover -> tool_search_inspect_workflow -> [CET OUTIL : code_mode_execute].

## Paramètres d'Entrée

- `python_script` (`string`, requis) : Script utilisant mcp.search/workflow/call et `result = ...`.
- `timeout_sec` (`integer`, optionnel)
