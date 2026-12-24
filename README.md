# gb-core

Project-agnostic core helpers shared by Gemini Bridge plugins. Zero external runtime dependencies.

## Modules

- `gb_core.win_proc`: Windows-safe hidden subprocess helpers (`win_creationflags`, `hidden_startupinfo`, `build_env`, `run_process`).
- `gb_core.project_profile`: Lightweight project detection (`git`, `svn`, `unity`, `node`, `python`, `rust`, `go`) and default ripgrep ignore globs.
- `gb_core.outline_langs`: Zero-dependency symbol extractors for `.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.go`, `.rs`.
- `gb_core.mcp_client`: Reusable stdio JSON-RPC `StdioMcpSession` with a 4 KB `stderr` ring buffer and 1x reconnect/retry on transport errors.

## Install

```powershell
uv pip install --python <venv>\Scripts\python.exe -e .
```
