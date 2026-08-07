# AGENTS.md

## Cursor Cloud specific instructions

This repo is a standalone Python 3.12 CLI + library for technical analysis of Vietnamese
stocks (HOSE/HNX/UPCOM). There is no web server, database, queue, or other service to run —
the only entrypoint is `analyze.py`. See `README.md` for the full command reference.

- Python dependencies are installed into a virtualenv at `venv/` (git-ignored). The startup
  update script recreates/refreshes it, so it is not part of the repo. Run the app and any
  Python with `./venv/bin/python`, e.g. `./venv/bin/python analyze.py VNM --no-chart`.
- Live data is fetched from public VCI/TCBS market-data APIs via the `vnstock` library and
  requires outbound internet access. There are **no API keys or secrets** to configure.
- `vnstock` prints a promotional banner and a "DEPRECATION NOTICE" to the console on first
  data fetch. This is harmless noise, not an error — the analysis output follows below it.
- `get_company_info` / `get_financial_ratios` use `vnstock`'s deprecated `Vnstock` class and
  are wrapped in `try/except`; they may return empty results, which the CLI handles gracefully.
- There is no test suite, linter, or build step configured. The de-facto smoke test is
  running the CLI against a real symbol (e.g. `./venv/bin/python analyze.py VNM --no-chart`).
- Chart export (`--output DIR`) writes interactive Plotly `*.html` files, which are git-ignored.
