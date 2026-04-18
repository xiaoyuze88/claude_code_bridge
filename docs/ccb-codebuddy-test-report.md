# CCB 适配 CodeBuddy CLI — 改动与验证总结

## 一、改动清单

### 1. 新增文件

| 文件 | 用途 |
|------|------|
| `lib/codebuddy_comm.py` | CodeBuddy 通信模块：`CodebuddyLogReader`（从 pane-log 读取回复）、`CodebuddyCommunicator`（加载会话、检查窗格健康） |
| `lib/baskd_protocol.py` | CodeBuddy 协议模块：`wrap_codebuddy_prompt()`（用 `CCB_REQ_ID`/`CCB_DONE` 包装提示）、`extract_reply_for_req()`（提取回复）、`is_done_text()`（判断完成） |
| `lib/baskd_session.py` | CodeBuddy 会话管理：`CodebuddyProjectSession`（窗格生命周期管理）、`load_project_session()`、`compute_session_key()` |
| `lib/askd/adapters/codebuddy.py` | Daemon 适配器：`CodebuddyAdapter`，实现 `handle_task()` 处理异步请求 |
| `test/test_codebuddy_launcher.py` | 19 个单元测试，覆盖配置注册、协议包装/提取、会话管理、日志读取、适配器注册 |
| `docs/ccb-codebuddy-cli-adaptation-plan.md` | 可行性分析与适配方案文档 |

### 2. 修改文件

#### `ccb` 主脚本（~5100 行）

| 位置 | 改动 |
|------|------|
| 顶部 import | 添加 `BASK_CLIENT_SPEC` 导入 |
| `_ALLOWED_PROVIDERS`（`ccb_start_config.py` line 22） | 集合中添加 `"codebuddy"` |
| `_parse_providers()`（~line 4151） | `allowed` 集合添加 `"codebuddy"` |
| `_parse_providers_with_cmd()`（~line 4183） | `allowed` 集合添加 `"codebuddy"` |
| `_maybe_start_provider_daemon()`（~line 812） | specs 字典添加 `"codebuddy": BASK_CLIENT_SPEC` |
| `_start_provider()` tmux 分支（~line 1241） | 添加 `elif provider == "codebuddy"` → `_start_codebuddy_tmux()` |
| `_start_provider_wezterm()` 分支（~line 1296） | 添加 `elif provider == "codebuddy"` → `_write_codebuddy_session()` |
| `_get_start_cmd()`（~line 1928） | 添加 `elif provider == "codebuddy"` → `_build_codebuddy_start_cmd()` |
| 新增 `_build_codebuddy_start_cmd()`（~line 2111） | 构建 codebuddy 启动命令，支持 `-y`（auto）、`-c`（resume）、`CODEBUDDY_START_CMD` 环境变量覆盖 |
| 新增 `_start_codebuddy_tmux()`（~line 2426） | tmux 分屏启动：创建窗格、respawn、设置标题、写入 session、配置 pipe-pane |
| `_start_provider_in_current_pane()`（~line 2773） | 添加 `if provider == "codebuddy"` → `_start_codebuddy_current_pane()` |
| 新增 `_start_codebuddy_current_pane()`（~line 2762） | 锚点模式启动：获取当前 pane、设置标题、**调用 `ensure_pane_log()`**、写入 session、运行命令 |
| 新增 `_write_codebuddy_session()`（~line 3072） | 写入 `.codebuddy-session` 文件，包含 `pane_log_path` |
| 帮助文本（~line 5078） | providers 列表中添加 codebuddy |

#### `bin/ccb-ping`

| 改动 | 说明 |
|------|------|
| `PROVIDER_COMMS` 字典 | 添加 `"codebuddy": ("codebuddy_comm", "CodebuddyCommunicator")` |
| usage 文本 | 添加 codebuddy |

#### `lib/providers.py`（已有，未修改）

已包含 `BASKD_SPEC` 和 `BASK_CLIENT_SPEC` 定义。

#### `bin/ask` / `bin/askd`（已有，未修改）

已包含 `PROVIDER_DAEMONS["codebuddy"] = "bask"` 和 `ADAPTER_CLASSES["codebuddy"] = CodebuddyAdapter`。

### 3. Bug 修复（实施过程中发现并修复）

#### 修复 1：`ensure_pane_log` 未调用（锚点模式）
- **文件**: `ccb` 的 `_start_codebuddy_current_pane()`
- **问题**: 该方法没有调用 `backend.ensure_pane_log(pane_id)`，导致 tmux `pipe-pane` 未配置
- **修复**: 添加 `pane_log_path = backend.ensure_pane_log(pane_id)`

#### 修复 2：`pane_log_path` 未写入会话文件
- **文件**: `ccb` 的 `_write_codebuddy_session()`
- **问题**: 会话文件不含 `pane_log_path`，`CodebuddyLogReader` 回退到错误路径 `runtime_dir/pane.log`
- **修复**: 方法签名添加 `pane_log_path` 参数，写入 `"pane_log_path": str(pane_log_path) if pane_log_path else None`

#### 修复 3：分屏模式 `pane_log_path` 未传递
- **文件**: `ccb` 的 `_start_codebuddy_tmux()`
- **问题**: 虽然通过 `respawn_pane()` 隐式配置了 `pipe-pane`，但未将路径传给会话文件
- **修复**: 添加 `pane_log_path = backend.pane_log_path(pane_id)` 并传给 `_write_codebuddy_session()`

---

## 二、验证结果

### 自动化测试

| 测试套件 | 结果 |
|----------|------|
| `test/test_codebuddy_launcher.py`（19 个） | ✅ 全部通过 |
| `test/test_ccb_protocol.py`（5 个） | ✅ 全部通过 |
| 完整测试套件（272 passed, 1 failed） | ✅ 唯一失败项 `test_worker_pool` 是已有 bug，与本次改动无关 |

### 功能测试

| 测试项 | 结果 | 说明 |
|--------|------|------|
| `ccb -a codebuddy`（锚点模式） | ✅ | 成功启动，`pipe=1`，`pane_log_path` 正确写入 session |
| `ccb codebuddy`（当前窗格模式） | ✅ | 成功启动 |
| `ccb codex codebuddy`（多提供商分屏） | ✅ | 两个分屏均创建，`pipe-pane` 均活跃 |
| `ccb -r codebuddy`（恢复模式） | ✅ | 通过 `.codebuddy-session` 恢复会话，重新设置 `pipe-pane` |
| `ccb-ping codebuddy` | ✅ | 返回 "CodeBuddy connection OK" |
| `.codebuddy-session` 文件 | ✅ | 包含 `pane_id`、`pane_title_marker`、`pane_log_path` 等所有必要字段 |
| `pipe-pane` 配置 | ✅ | `pane_pipe=1` 确认活跃 |
| 手动启动 codebuddy 后 ccb 无法检测 | ⚠️ | 无 session 文件时 ccb 无法发现，需通过 ccb 启动 |

### 已知限制

**`ask codebuddy` / `pend codebuddy` 无法捕获响应**

- **现象**: 提示注入成功，CodeBuddy 正确响应（`tmux capture-pane` 可见），但 `ask` 命令无法读取
- **根因**: `tmux pipe-pane` 捕获原始 PTY 字节流（含 ANSI 转义序列），`_strip_ansi()` 将所有 ANSI 序列清除时，连带 CCB 协议标记一起移除。这是 TUI 全屏应用与 `pipe-pane` 的根本架构限制。
- **临时方案**: 直接在 tmux 中查看 CodeBuddy 响应
- **可能解法**:
  - A：修改 `CodebuddyLogReader` 使用 `tmux capture-pane` API 读取屏幕内容
  - B：让 CCB 标记以非 ANSI 方式输出
  - C：探索 CodeBuddy CLI 是否有结构化输出模式

---

## 三、架构概要

```
                    ccb (launcher)
                    ├── _build_codebuddy_start_cmd()     # 构建启动命令
                    ├── _start_codebuddy_tmux()          # 分屏启动 (tmux)
                    ├── _start_codebuddy_current_pane()  # 锚点启动 (当前窗格)
                    └── _write_codebuddy_session()       # 写 .codebuddy-session

                    askd (daemon)
                    └── CodebuddyAdapter.handle_task()
                        ├── session.ensure_pane()        # 确保 pane 存活 + pipe-pane
                        ├── backend.send_text()          # 注入提示
                        └── CodebuddyLogReader            # 读取 pane-log

                    bin/ccb-ping
                    └── CodebuddyCommunicator.ping()     # 连接检查
```

### 关键路径

- Session 文件: `.ccb/.codebuddy-session`
- Pane 日志: `~/.cache/ccb/projects/<id>/pane-logs/tmux/pane-<N>.log`
- 协议标记: `CCB_REQ_ID:<id>` / `CCB_DONE:<id>`

---

## 四、相关文件索引

| 文件 | 用途 |
|------|------|
| `lib/codebuddy_comm.py` | 通信模块（LogReader + Communicator） |
| `lib/baskd_protocol.py` | 协议包装与回复提取 |
| `lib/baskd_session.py` | 会话管理 |
| `lib/askd/adapters/codebuddy.py` | Daemon 适配器 |
| `lib/providers.py` | `BASKD_SPEC` / `BASK_CLIENT_SPEC` 定义 |
| `test/test_codebuddy_launcher.py` | 19 个单元测试 |
| `docs/ccb-codebuddy-cli-adaptation-plan.md` | 可行性分析与适配方案 |
