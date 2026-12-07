# Tool Search Gateway Guide — `tool-search-codemode-mcp`

> **Gateway Server:** `36-tool-search-codemode-mcp` (`tool-search-codemode-mcp`)  
> **Manifest:** `canal_mcp/tool_search_manifest.json`  
> **Exposed Meta-Tools (`6`):** `tool_search_get_pipelines`, `tool_search_discover`, `tool_search_read_skill`, `tool_search_inspect_workflow`, `tool_search_invoke`, `code_mode_execute`

---

## 1. Exposed Meta-Tools

| Tool (`tool_name`) | Loading | Role |
| :--- | :---: | :--- |
| `tool_search_get_pipelines` | `deferred` | Returns recommended multi-step gateway orchestration workflows. |
| `tool_search_discover` | `deferred` | Scans the AST / `.mcp.json` tool index and returns compact ranked hits with `next_action`. |
| `tool_search_read_skill` | `deferred` | Reads on-demand global or per-tool `SKILL.md` instructions (`skill://...`). |
| `tool_search_inspect_workflow` | `deferred` | Returns full parameter schema, sibling tools, and recommended workflow sequence. |
| `tool_search_invoke` | `deferred` | Validates server target and invokes the downstream MCP tool over `stdio` JSON-RPC 2.0. |
| `code_mode_execute` | `deferred` | Executes AST-validated multi-step Python orchestration in-process (not an OS sandbox). |

---

## 2. Usage in IDE / Agent Clients (`.mcp.json`)

1. Run `mcp-tool-search init --target . --client all --command python`.
2. Call `tool_search_discover(query="...", limit=5)` instead of preloading hundreds of schemas.
3. Read the tool's skill with `tool_search_read_skill(uri="...")` if `skill_uri` is returned.
4. Execute cleanly via `tool_search_invoke(server_id="...", tool_name="...", arguments={})`.
