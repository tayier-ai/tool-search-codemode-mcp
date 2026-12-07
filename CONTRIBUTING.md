# Contributing to `tool-search-codemode-mcp`

Thank you for helping improve **tool-search-codemode-mcp**!

## Development Setup

```bash
git clone https://github.com/tayier-ai/tool-search-codemode-mcp
cd tool-search-codemode-mcp
python -m venv .venv
# Activate your virtual environment, then install in editable mode with pytest:
pip install -e . pytest build
pytest tests -q
```

## Architecture Guidelines

- Source code follows Clean Architecture across three layers (`core/domain`, `core/application`, `core/infrastructure`) and two delivery channels (`canal_mcp`, `canal_sdk_cli`).
- Keep modules focused and under 350 lines (`test_ast_zero_bare_script_and_line_budget` enforces module hygiene and AST safety across `core/`, `canal_sdk_cli/`, and `canal_mcp/`).
- Avoid adding hardcoded local paths, credentials, API keys, or environment-specific server directories to public tests or benchmark fixtures.

## Pull Request Checklist

1. Run `pytest tests -q` and ensure all standalone tests pass.
2. Build and inspect wheel/sdist if packaging metadata changed (`python -m build --no-isolation`).
3. Update relevant documentation or benchmarks without modifying previously recorded experimental numbers.
4. Keep security caveats accurate: never describe AST filtering in `code_mode_execute` as OS-level sandboxing.
