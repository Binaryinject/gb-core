# gb-core

供 Gemini Bridge 系列插件共用的**项目无关底层核心库**，零第三方运行时依赖（仅依赖 Python 标准库）。

## 模块说明

- `gb_core.win_proc`：Windows 无控制台隐藏子进程封装，包含 `win_creationflags()`、`hidden_startupinfo()`、`build_env()`、`run_process()`。
- `gb_core.project_profile`：轻量级项目类型识别（`git`、`svn`、`unity`、`node`、`python`、`rust`、`go`）以及对应的默认 `ripgrep` 忽略规则（覆盖 `dist/`、`build/`、`.next/`、`.turbo/`、`target/`、`.venv/`、`__pycache__/`、`coverage/`、`vendor/` 等）。
- `gb_core.outline_langs`：零依赖的多语言符号提取器，支持 `.py`、`.js`、`.jsx`、`.ts`、`.tsx`、`.go`、`.rs`。
- `gb_core.mcp_client`：可复用的 stdio JSON-RPC `StdioMcpSession`，内置 4 KB `stderr` 环形缓冲与断管/EOF 1 次自动重启重试（`is_transport_error()`）。
- `gb_core.autoprefill`：已绑定对话空输入框自动预填 `@Gemini Bridge ` 状态机（`AutoPrefillPolicy`、`PrefillDecision`、`format_initial_binding()`）——仅对已绑定对话续填、不覆盖已有输入、手动清空后不抢填，发送后自动复位。

## 安装

### 从 GitHub 安装到 Gemini Bridge 环境

```powershell
uv pip install --python "$env:LOCALAPPDATA\GeminiBridge\install\venv\Scripts\python.exe" "git+https://github.com/Binaryinject/gb-core.git"
```

### 本地开发（可编辑安装）

```powershell
uv pip install --python "$env:LOCALAPPDATA\GeminiBridge\install\venv\Scripts\python.exe" -e .
```

## 测试

```powershell
& "$env:LOCALAPPDATA\GeminiBridge\install\venv\Scripts\python.exe" -I tests\test_gb_core.py -v
```

> 说明：`gb-core` 是纯底层共享库，不注册 `gemini_bridge.plugins` 入口，因此不会作为单独的可选插件卡片出现在 Gemini Bridge 设置界面中。
