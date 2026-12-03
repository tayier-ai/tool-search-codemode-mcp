# MCP Tool Search Gateway (`tool-search-codemode-mcp`)

**An Independent MCP Tool Discovery and Orchestration Gateway** — Progressive Tool Discovery, 2-Level Skills over MCP, Self-Healing Discovery, Cross-Provider Orchestration, and AST-Validated Code Mode.

---

## Why This Exists (Native Mechanisms vs Independent Gateway)

Modern ecosystems already provide native deferred tool loading:
- **Google Antigravity** supports **Lazy Tool Loading** (`eager` / `lazy` + `call_mcp_tool`).
- **Anthropic** and **OpenAI** provide native **Tool Search / `defer_loading`** APIs.

This project does **not** claim to replace those native mechanisms when they already fit your stack. Instead, it provides an **independent, client- and provider-agnostic MCP gateway** that brings five complementary capabilities across local models (Ollama) and cloud APIs (OpenRouter, Anthropic, OpenAI):

1. **Progressive Tool Discovery (`tool_search_discover`)**: Keeps large tool catalogs out of Injection 1 and returns compact ranked hits with explicit `next_action` guidance.
2. **2-Level Skills over MCP (`tool_search_read_skill`)**: Exposes lightweight global skill manifests (`skills/list`) and loads per-tool procedural rules (`skill://<server>/tools/<tool>`) on demand.
3. **Self-Healing Discovery (`TOOL_NOT_FOUND_RECOVERY`)**: When an agent guesses an invalid server or tool name in `tool_search_invoke`, the gateway returns top-3 structured recovery suggestions instead of a dead-end error.
4. **Cross-Provider Orchestration & Native `defer_loading` SDK**: Works as an MCP stdio gateway for IDEs/local models, or converts MCP `tools/list` into native Anthropic/OpenAI `defer_loading` payloads (`BuildDeferredToolsPayloadUseCase`).
5. **AST-Validated Code Mode (`code_mode_execute`)**: Executes multi-step Python orchestration validated via AST whitelist (`core/infrastructure/ast_codemode_sandbox_adapter.py`). *Security note: AST validation restricts syntax/imports in-process; it is not an OS/container sandbox.*

---

## Verified `v1.3.0` Benchmark Snapshot (`3x` per configuration, 25-tool catalog)

| Model | Config A (25 tools) | Config C (Gateway 6) | Config D (Gateway + Skills) |
| :--- | :---: | :---: | :---: |
| `bonsai-2:4b` (local `100% CPU`) | **3/3** (`4,005` prompt tok) | **3/3** (`4,412` prompt tok) | **3/3** (`6,518` prompt tok, strict `1→2→3`) |
| `deepseek/deepseek-chat` (OpenRouter) | **3/3** (`4,666` prompt tok) | **3/3** (`4,604` prompt tok) | **1/3** (`seq_ok 2/3`, `5,442` prompt tok) |
| `openai/gpt-5.4-nano` (`T=0.0` / `T=0.7`) | **3/3** (`1,665` prompt tok) | **3/3** / **3/3** | **3/3** / **3/3** (strict `1→2→3`) |
| `anthropic/claude-haiku-5.5` (`T=0.0` / `T=0.7`) | **3/3** (`5,591` prompt tok) | **3/3** / **3/3** | **3/3** / **3/3** (strict `1→2→3`) |
| `google/gemini-3.8-flash` (`T=0.0` / `T=0.7`) | **3/3** (`2,120` prompt tok) | **3/3** / **3/3** | **3/3** / **3/3** (strict `1→2→3`) |

> **Honest Scope:** Measured on 1 reference task (`INV-2026-042`) with a 25-tool catalog (`3` repeats each). Token savings at 50–200+ tools are a scaling projection, not yet measured at that scale. See [benchmarks/README.md](./benchmarks/README.md) and [docs/reports/](./docs/reports/).

---

## Quick Start

```bash
# Run from source (Python 3.11+)
pip install -e .

# Verify catalog & tests
mcp-tool-search ping
pytest tests -q
```

Initialize `.mcp.json`, `.vscode/mcp.json`, and `.claude/settings.json` in any workspace without overwriting existing servers:

```bash
mcp-tool-search init --target . --client all --command python
```

## Documentation & Case Study

- **Engineering Reports (`01`–`06`, `08`):** [docs/reports/](./docs/reports/)
- **Raw Benchmark JSONs (`8` datasets, `78` LLM runs):** [benchmarks/raw-results/](./benchmarks/raw-results/)
- **Case Study Repository:** `https://github.com/tayier-ai/mcp-tool-search-engineering-case-study`
- **Author & Portfolio:** [www.tayier-ia.fr](https://www.tayier-ia.fr) · [GitHub (@tayier-ai)](https://github.com/tayier-ai)
