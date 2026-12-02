# Guide Tool Search & Micro-Prompts (`INV-20`) — `36_tool_search_codemode_mcp`

> **Serveur MCP :** `36-tool-search-codemode-mcp` (`outils_internes/36_tool_search_codemode_mcp/`)  
> **Passerelle de Découverte :** `MCP #36` (`36_tool_search_codemode_mcp`)  
> **Manifeste Machine :** `canal_mcp/tool_search_manifest.json`  
> **Inventaire :** `5` outil(s) (`5` publics, `0` protégés auth)

---

## 1. Index Tool Search & Micro-Prompts Bi-Phases

| Outil (`tool_name`) | Sécurité | Chargement | Micro-Prompt Appel (Agent 1 Planner) | Micro-Prompt Restitution (Agent 2 Responder) |
| :--- | :---: | :---: | :--- | :--- |
| `tool_search_get_pipelines` | `PUBLIC` | `deferred` | Explique l'usage GPS workflow + execution sandboxee sans charger tous les schemas. | Guide des |
| `tool_search_discover` | `PUBLIC` | `deferred` | Scanne l'index AST de la flotte, score les correspondances et renvoie top K + GPS workflow | Liste ordonnee (server_id, tool_name, role, workflow_pipeline, inputSchema, reduction_pct) |
| `tool_search_inspect_workflow` | `PUBLIC` | `deferred` | Extrait la description complete, les outils freres du meme serveur et les methodes SDK. | Fiche workflow complete et exploitable directement. |
| `tool_search_invoke` | `PUBLIC` | `deferred` | Valide le serveur contre la liste blanche .mcp.json et execute tools/call JSON-RPC 2.0. | Resultat JSON brut retourne par le serveur cible. |
| `code_mode_execute` | `PUBLIC` | `deferred` | Valide l'AST (zero import systeme, zero eval/open), execute avec timeout et trace chaque a | Variable `result`, logs print et trace horodatee de tous les appels MCP. |

---

## 2. Consommation dans les 2 Environnements (`INV-20`)

1. **Mode Desktop (Claude Desktop, Cursor, Antigravity) :**  
   Au lieu de charger tous les schémas de la flotte, l'agent interroge la passerelle **`MCP #36`** :
   - `tool_search_discover(query="36_tool_search_codemode_mcp", server_filter="36-tool-search-codemode-mcp")`
   - `tool_search_inspect_workflow(tool_name="...")`
   - `tool_search_invoke_mcp_tool(server_id="36-tool-search-codemode-mcp", tool_name="...", arguments={})`
2. **Mode Serveur de Production (Architecture V11) :**  
   - **Avant Contexte 1 :** Vérification cryptographique du passeport (`MCP #33` / Cookie `HttpOnly`).
   - **Agent 1 (Planificateur) :** Ne reçoit que cet index compact + `planner_micro_prompt` (économie > 85 % de tokens).
   - **Exécuteur Parallèle (0 token) :** Vérifie `requires_auth` de façon déterministe (Zero-Trust OWASP), exécute les outils en parallèle (`asyncio.gather`) et injecte `responder_micro_prompt` dans le **Pré-Contexte 2**.
   - **Agent 2 (Répondeur) :** Tourne avec `tools=[]` et un contrat `output_schema` JSON strict.
