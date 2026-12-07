# MCP Tool Search Gateway (`tool-search-codemode-mcp`)

**An Independent MCP Tool Discovery and Orchestration Gateway** — Progressive Tool Discovery, 2-Level Skills over MCP, Self-Healing Discovery, Cross-Provider Orchestration, and AST-Validated Code Mode.

> **Quick Links:** [Release `v1.3.2` (`.whl`)](https://github.com/tayier-ai/tool-search-codemode-mcp/releases/tag/v1.3.2) · [Engineering Case Study Repo](https://github.com/tayier-ai/mcp-tool-search-engineering-case-study) · [Full Comparison Tables (A–G)](https://github.com/tayier-ai/mcp-tool-search-engineering-case-study/blob/main/benchmarks/comparison-tables.md) · [Raw JSON Logs (`90` runs)](./benchmarks/raw-results/) · [Technical Reports (`01`–`06`, `08`–`09`)](./docs/reports/) · [Portfolio (`tayier-ia.fr`)](https://www.tayier-ia.fr)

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

> **Measured Scale & Scope:** The first `78` runs benchmark a `25`-tool catalog (`3` repeats each). At **`44` real servers / `411` tools** with live `stdio` execution (`target-server-alpha.service_health_ping`, zero stubs), Gateway `#36` shrinks schema JSON bytes by **`-98.2%`** (`174,981` → `3,092` bytes), cuts cumulative prompt tokens by **`-90.2%`** on `gpt-5.4-nano` (`66,435` → `6,513.0`) and **`-91.8%`** on `claude-haiku-5.5` (`153,250` → `12,587.7`), and bypasses a Google AI Studio **`HTTP 400`** rejection caused by digit-prefixed tool names (`0/1` → `3/3 PASS` on `gemini-3.8-flash`). See [benchmarks/README.md](./benchmarks/README.md) and [docs/reports/](./docs/reports/).

---

## Quick Start

```bash
# Install directly from GitHub Release v1.3.2 (Python 3.11+):
pip install https://github.com/tayier-ai/tool-search-codemode-mcp/releases/download/v1.3.2/tool_search_codemode_mcp-1.3.2-py3-none-any.whl

# Or clone & install from source:
git clone https://github.com/tayier-ai/tool-search-codemode-mcp
cd tool-search-codemode-mcp
pip install -e .

# Verify catalog & tests (`20 passed` standalone):
mcp-tool-search ping
pytest tests -q
```

Initialize `.mcp.json`, `.vscode/mcp.json`, and `.claude/settings.json` in any workspace without overwriting existing servers:

```bash
mcp-tool-search init --target . --client all --command python
```

## Documentation, Reports & Full Evaluation Data (`90` Runs)

- **Benchmark Overview & Harness Scripts:** [benchmarks/README.md](./benchmarks/README.md) · [benchmarks/harness/](./benchmarks/harness/)
- **Raw Benchmark JSONs (`9` datasets, `90` LLM runs):** [benchmarks/raw-results/](./benchmarks/raw-results/)
- **All 8 Chronological Technical Reports (`docs/reports/`):**
  1. [01 — Project Genesis & Raw Context (2026-11-30)](./docs/reports/01_raw_context_v1_2026-11-30.md)
  2. [02 — External Ecosystem Sources (2026-11-30)](./docs/reports/02_web_sources_v1_2026-11-30.md)
  3. [03 — Baseline V1 Report on Qwen 1.5B (2026-12-02)](./docs/reports/03_baseline_report_v1_2026-12-02.md)
  4. [04 — Multi-Model Comparison V1 (2026-12-02)](./docs/reports/04_model_comparison_report_v1_2026-12-02.md)
  5. [05 — Injection-by-Injection Observation & v1.3.0 Fixes (2026-12-02)](./docs/reports/05_rapport_observation_faiblesses_et_ameliorations_v1_2026-12-02.md)
  6. [06 — Final 3x Validation on Bonsai 4B & DeepSeek Chat (2026-12-02)](./docs/reports/06_rapport_validation_finale_3x_v1_2026-12-02.md)
  7. [08 — Cross-Provider Small Cloud Models & Temperature `0.0` vs `0.7` (2026-12-03)](./docs/reports/08_rapport_openrouter_petits_modeles_et_temperature_v1_2026-12-03.md)
  8. [09 — Real `44`-Server / `411`-Tool Workspace Fleet & Live `stdio` Execution (2026-12-04)](./docs/reports/09_rapport_flotte_reelle_411_outils_stdio_v1_2026-12-04.md)
- **Companion Case Study Repository (Articles EN/FR `v7.6`, Tables A–G, Diagrams):** [tayier-ai/mcp-tool-search-engineering-case-study](https://github.com/tayier-ai/mcp-tool-search-engineering-case-study)
- **Security Policy & Governance:** [SECURITY.md](./SECURITY.md) · [CONTRIBUTING.md](./CONTRIBUTING.md)
- **Author & Portfolio:** [www.tayier-ia.fr](https://www.tayier-ia.fr) · [GitHub (@tayier-ai)](https://github.com/tayier-ai)
