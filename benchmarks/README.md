# Benchmarks — `tool-search-codemode-mcp` (`v1.3.0`)

This folder contains the raw JSON execution logs (`raw-results/`) from our experimental campaigns comparing:

- **Config A (`A_classic_25`)**: 25 MCP tools loaded directly in the prompt.
- **Config C (`C_gateway_6`)**: 6 Gateway meta-tools (`tool_search_discover` → `tool_search_invoke`).
- **Config D (`D_gateway_skills`)**: 6 Gateway meta-tools + 2-Level Skills (`discover` → `read_skill` → `invoke`, with `SKILL_READ_REQUIRED` gate).

## Final `3x` Validation Summary (`final_validation_3x_2026-12-02.json`)

Task: `"Check the payment status of invoice INV-2026-042 and tell me the exact status."` (3 repeats per configuration).

| Model | Config | Pass (`valid`) | Sequence (`seq_ok`) | Avg Injections | Avg Prompt Tokens | Avg Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `bonsai-2:4b` (local `100% CPU`) | A (25 tools) | 3 / 3 | 3 / 3 | 2.0 | 4,005.3 | 32,783 ms |
| `bonsai-2:4b` (local `100% CPU`) | C (Gateway 6) | 3 / 3 | 3 / 3 | 3.0 | 4,411.7 | 48,043 ms |
| `bonsai-2:4b` (local `100% CPU`) | D (Gateway + Skills) | 3 / 3 | 3 / 3 | 4.0 | 6,518.0 | 50,539.7 ms |
| `deepseek/deepseek-chat` (OpenRouter) | A (25 tools) | 3 / 3 | 3 / 3 | 2.0 | 4,665.7 | 2,555.7 ms |
| `deepseek/deepseek-chat` (OpenRouter) | C (Gateway 6) | 3 / 3 | 3 / 3 | 3.0 | 4,604.3 | 3,430.3 ms |
| `deepseek/deepseek-chat` (OpenRouter) | D (Gateway + Skills) | 1 / 3 | 2 / 3 | 3.67 | 5,442.0 | 5,177.7 ms |

See [docs/reports/06_rapport_validation_finale_3x_v1_2026-12-02.md](../docs/reports/06_rapport_validation_finale_3x_v1_2026-12-02.md) for full methodology, DeepSeek D parallel-call observations, and limits.

## Cross-Provider Latest Small Models & Temperature (`openrouter_small_models_temp_2026-12-03.json`, `45` runs)

Tested across `T=0.0` (A, C, D) and `T=0.7` (C, D), `3` repeats per cell:

| Model | Inj-1 A → C | Pass A (`T=0.0`) | Pass C (`T=0.0` / `T=0.7`) | Pass D (`T=0.0` / `T=0.7`, strict `1→2→3`) |
| :--- | :---: | :---: | :---: | :---: |
| `openai/gpt-5.4-nano` | `798` → `631` (`-20.9%`) | **3/3** | **3/3** / **3/3** | **3/3** / **3/3** |
| `anthropic/claude-haiku-5.5` | `2,742` → `1,667` (`-39.2%`) | **3/3** | **3/3** / **3/3** | **3/3** / **3/3** |
| `google/gemini-3.8-flash` | `986` → `715` (`-27.5%`) | **3/3** | **3/3** / **3/3** | **3/3** / **3/3** |

See [docs/reports/08_rapport_openrouter_petits_modeles_et_temperature_v1_2026-12-03.md](../docs/reports/08_rapport_openrouter_petits_modeles_et_temperature_v1_2026-12-03.md) for tokenizer comparisons and FinOps analysis.

## Real `44`-Server / `411`-Tool Monorepo Fleet & Live `stdio` (`real_411_fleet_benchmark_2026-12-04.json`, `12` runs)

Real workspace fleet (`174,981` bytes across `411` schemas vs `3,092` bytes for Gateway `#36`, **`-98.2%`**), executing real `10-code-splitter-auditor.code_splitter_ping` over `stdio` JSON-RPC 2.0 (zero stubs, `T=0.0`):

| Model | `A_classic_411` (`1` run) | `C_gateway_6` (`3` runs avg) | Impact (`A → C`) |
| :--- | :--- | :--- | :--- |
| `openai/gpt-5.4-nano` | **1/1** (`33,181` Inj-1 · `66,435` total · `2,702 ms`) | **3/3** (`1,072` Inj-1 · `6,513.0` total · `3,070.3 ms`) | **`-96.8%` Inj-1 · `-90.2%` total tokens** |
| `anthropic/claude-haiku-5.5` | **1/1** (`76,575` Inj-1 · `153,250` total · `3,174 ms`) | **3/3** (`2,386` Inj-1 · `12,587.7` total · `4,443.0 ms`) | **`-96.9%` Inj-1 · `-91.8%` total tokens** |
| `google/gemini-3.8-flash` | **0/1** (`HTTP 400 INVALID_ARGUMENT` on digit-prefixed names) | **3/3** (`1,271` Inj-1 · `10,017.3` total · `15,688.3 ms`) | **API block bypassed (`0/1 → 3/3`)** |

See [docs/reports/09_rapport_flotte_reelle_411_outils_stdio_v1_2026-12-04.md](../docs/reports/09_rapport_flotte_reelle_411_outils_stdio_v1_2026-12-04.md) for full details.
