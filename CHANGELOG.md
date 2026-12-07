# Changelog

All notable changes to `tool-search-codemode-mcp` are documented in this file.

## [1.3.2] - 2026-12-07

### Security & Governance
- **Open-Core Redaction**: Redacted internal server names and non-public benchmark labels from public reports, harness scripts, and raw JSON logs while keeping all measured metrics intact.
- **Repository Policies & Standalone Test Alignment**: Added `SECURITY.md` and `CONTRIBUTING.md`, clarified AST execution wording (`AST-Restricted Code Mode`, not OS/container sandboxing) in package metadata and `init` config, and kept all `20` standalone tests green without monorepo-only skips.

## [1.3.1] - 2026-12-07

### Fixed
- **External `.mcp.json` Stdio Tool Discovery**: Added `probe_external_stdio_tools` (`initialize` + `tools/list` over `stdio`) so installed `.whl` / `uvx` instances index real external MCP server tools and schemas instead of 1-tool placeholders.
- **Bundled `SKILL.md` in Wheel Package**: Packaged built-in `canal_mcp/bundled_skills/` via `setuptools` `package-data` so `skills/list` and `tool_search_read_skill` work out of the box from `pip` / `uvx` installs outside the source repo.
- **AST Module Constants & Sub-Second Timeout**: `ast_tool_schema_parser` now resolves module-level constants (e.g. `enum=USE_CASES`) in `TOOLS_SCHEMA`, and `code_mode_execute` accepts fractional `float` `timeout_sec` consistently.
- **Version Reporting**: `sdk.ping()` reads installed package metadata (`1.3.1`) and `mcp_server` `initialize` reports `1.3.1`.

## [1.3.0] - 2026-12-02

### Added
- **Self-Healing Discovery (`TOOL_NOT_FOUND_RECOVERY`)**: `InvokeMcpToolUseCase` now returns top-3 `suggested_tools` (including `server_id`, `tool_name`, `required_args`, `inputSchema`, and `skill_uri`) instead of a raw error when an agent guesses an invalid server or tool name.
- **Explicit `next_action` Guidance**: `ToolSearchResult.next_action` in `DiscoverToolsUseCase` guides lightweight and cloud models on the exact next call (`tool_search_read_skill(uri)` or `tool_search_invoke`) without re-asking the user for parameters already present in their request.
- **Skill Read Gate (`SKILL_READ_REQUIRED`)**: `InvokeMcpToolUseCase` supports an opt-in `read_skills` tracker (`enforce_skill_read=True` in `ToolSearchCodeModeSdk`) that blocks `tool_search_invoke` until the associated `skill_uri` has been read.
- **Reproducible Benchmarks & Reports**: Added 7 technical reports in `docs/reports/` (`01`–`06`, `08`) and 8 raw JSON datasets (`78` scored LLM runs) in `benchmarks/raw-results/`, including the `3x` validation on `bonsai-2:4b` and `deepseek-chat` plus the 45-run cross-provider campaign (`gpt-5.4-nano`, `claude-haiku-5.5`, `gemini-3.8-flash` at `T=0.0` and `T=0.7`).

### Changed
- **Directive `TOOLS_METADATA` Descriptions**: Rewrote `tool_search_discover`, `tool_search_inspect_workflow`, and `tool_search_invoke` descriptions in clear action-oriented English while preserving internal contract tags.

## [1.2.1] - 2026-11-30

### Added
- Initial public release under `tayier-ai/tool-search-codemode-mcp` with Progressive Tool Discovery, 2-Level Skills over MCP, AST-validated Code Mode, and native `defer_loading` payload builder.
