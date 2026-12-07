# Security Policy

## Reporting a Vulnerability

If you discover a security issue in **tool-search-codemode-mcp**, please **do not** disclose it in a public GitHub issue before maintainers can review it.

- Contact the maintainer privately via [tayier-ia.fr](https://www.tayier-ia.fr) or GitHub Security Advisories on [`tayier-ai/tool-search-codemode-mcp`](https://github.com/tayier-ai/tool-search-codemode-mcp/security/advisories).
- Include reproduction steps, affected version (e.g., `v1.3.2`), and minimal proof-of-concept inputs.

## Threat Model & Boundaries (`code_mode_execute`)

- **AST-Restricted In-Process Runner, Not OS/Container Sandboxing:** `code_mode_execute` validates Python syntax via an AST whitelist (`core/infrastructure/ast_codemode_sandbox_adapter.py`) blocking imports, `eval`/`exec`/`open`/`getattr`, dunder attribute access, and `try/except*`. It runs **in-process** in the gateway host process.
- **CPU / Threading Limits:** On timeout, executor cleanup calls `shutdown(wait=False, cancel_futures=True)`, so a pure-Python CPU-bound script or rogue native extension cannot be forcibly terminated inside the same Python process.
- **Untrusted Multi-Tenant Code:** If you execute untrusted user-supplied scripts, run the gateway inside an **OS/container isolation boundary** (Docker rootless container, `seccomp`, gVisor, or Firecracker MicroVM) with minimal filesystem and network privileges.

## Server Allowlists & Child `stdio` Processes

- Child MCP servers declared in `.mcp.json` execute local commands (`python`, `node`, `npx`, `uv`, etc.). Treat `.mcp.json` configuration files as trusted code and review third-party entries before invoking `tool_search_invoke`.
- External HTTP/OpenRouter keys are **never** hardcoded in the gateway and should remain in untracked local environment variables (`.env`).
