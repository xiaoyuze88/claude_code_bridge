# CCB 适配 CodeBuddy CLI 方案 — 可行性分析与实施计划

> **文档状态**: ✅ **实施完成** — 以下文档保留作为历史参考和技术细节记录
>
> **最后更新**: 2026-04-11
>
> **实施结果摘要**:
> - Launcher 层全部实现（约 250 行代码）
> - `ccb -a codebuddy`, `ccb codebuddy`, `ccb -r codebuddy` 全部正常工作
> - `ccb-ping codebuddy` 返回 "CodeBuddy connection OK"
> - **已知限制**: `ask codebuddy` / `pend codebuddy` 无法可靠捕获响应（见 7.5 节）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 CodeBuddy CLI (`codebuddy` / `cbc`) 完整适配为 CCB 的一级 provider，支持通过 `ccb codebuddy` 启动分屏、通过 `ask codebuddy` 发送消息、通过 `pend codebuddy` 获取回复。

**Architecture:** CCB 采用 provider 插件化架构，每个 provider 需实现 4 层模块（comm / protocol / session / adapter）+ 在入口脚本注册。CodeBuddy CLI 已有部分实现（daemon 层完成），需补全 launcher 层。

**Tech Stack:** Python 3.10+, tmux/WezTerm terminal backends, pane-log 通信方式

---

## 目录

- [一、现状分析](#一现状分析)
- [二、CodeBuddy CLI 特性分析](#二codebuddy-cli-特性分析)
- [三、可行性评估](#三可行性评估)
- [四、适配方案设计](#四适配方案设计)
- [五、需要修改/创建的文件清单](#五需要修改创建的文件清单)
- [六、实施任务分解](#六实施任务分解)
- [七、风险与应对](#七风险与应对)

---

## 一、现状分析

### 1.1 CCB Provider 架构总览

CCB 的 provider 集成分为 **两个独立层面**：

| 层面 | 职责 | 关键文件 |
|------|------|----------|
| **Launcher 层** | `ccb <provider>` 启动分屏、创建 session 文件、启动 daemon | `ccb` 主脚本, `lib/ccb_start_config.py` |
| **Daemon 层** | `ask/pend` 消息收发、reply 提取、completion hook | `bin/ask`, `bin/askd`, `lib/askd/adapters/*.py`, `lib/*_comm.py`, `lib/*_protocol.py`, `lib/*_session.py` |

### 1.2 已有 Provider 完整度对照

| Provider | 前缀 | Launcher 层 | Daemon 层 | 状态 |
|----------|------|------------|-----------|------|
| Claude | l | ✅ 完整 | ✅ 完整 | 完全可用 |
| Codex | c | ✅ 完整 | ✅ 完整 | 完全可用 |
| Gemini | g | ✅ 完整 | ✅ 完整 | 完全可用 |
| OpenCode | o | ✅ 完整 | ✅ 完整 | 完全可用 |
| Droid | d | ✅ 完整 | ✅ 完整 | 完全可用 |
| Copilot | h | ❌ 缺失 | ✅ 完整 | 仅 daemon |
| **CodeBuddy** | **b** | **✅ 完整** | **✅ 完整** | **✅ 可用** (有 response capture 限制) |
| Qwen | q | ❌ 缺失 | ✅ 完整 | 仅 daemon |

### 1.3 CodeBuddy 已完成的部分

以下文件 **已经存在且功能完整**，无需修改：

| 文件 | 职责 |
|------|------|
| `lib/providers.py` → `BASKD_SPEC` + `BASK_CLIENT_SPEC` | Provider 规格注册 |
| `lib/codebuddy_comm.py` → `CodebuddyLogReader` + `CodebuddyCommunicator` | Pane-log 通信模块 |
| `lib/baskd_protocol.py` → `wrap_codebuddy_prompt()` + `extract_reply_for_req()` | CCB 协议封装 |
| `lib/baskd_session.py` → `CodebuddyProjectSession` + `load_project_session()` | 会话管理 |
| `lib/askd/adapters/codebuddy.py` → `CodebuddyAdapter` | 统一 daemon 适配器 |
| `bin/ask` → `PROVIDER_DAEMONS["codebuddy"]` | 消息路由 |
| `bin/askd` → `ADAPTER_CLASSES["codebuddy"]` | Adapter 注册 |

### 1.4 CodeBuddy 已完成的部分（更新）

> ⚠️ 以下记录已过时 — Launcher 层已于 2026-04-11 全部实现完成

~~| 缺失点 | 所在文件 | 对标参考 |~~
~~|--------|----------|----------|~~
~~| 不在 `_ALLOWED_PROVIDERS` 中 | `lib/ccb_start_config.py:22` | 添加 `"codebuddy"` |~~
~~| `_get_start_cmd()` 无 codebuddy 分支 | `ccb:1912` | 添加 `elif provider == "codebuddy"` |~~
~~| 无 `_build_codebuddy_start_cmd()` 方法 | `ccb` | 参考 `_build_droid_start_cmd()` |~~
~~| `_start_provider()` tmux 分支无 codebuddy | `ccb:1232-1242` | 添加 `elif provider == "codebuddy"` |~~
~~| 无 `_start_codebuddy_tmux()` 方法 | `ccb` | 参考 `_start_droid_tmux()` |~~
~~| `_start_provider_wezterm()` 无 codebuddy session 写入 | `ccb:1274-1295` | 添加 `elif provider == "codebuddy"` |~~
~~| 无 `_write_codebuddy_session()` 方法 | `ccb` | 参考 `_write_droid_session()` |~~
~~| `_maybe_start_provider_daemon()` 无 codebuddy | `ccb:806-812` | 添加 `"codebuddy": BASK_CLIENT_SPEC` |~~
~~| `BASK_CLIENT_SPEC` 未在 ccb 中导入 | `ccb` 顶部导入区 | 添加 import |~~

**✅ 全部完成 (2026-04-11)**：Launcher 层代码已全部实现并通过测试。

### 1.5 测试结果摘要

| 测试项 | 结果 |
|--------|------|
| `ccb -a codebuddy` | ✅ 正常启动 |
| `ccb codebuddy` | ✅ 正常启动 |
| `ccb -r codebuddy` | ✅ 正常恢复 |
| `ccb codex codebuddy` | ✅ Split pane 正常 |
| `ccb-ping codebuddy` | ✅ 返回 "CodeBuddy connection OK" |
| Session file 写入 | ✅ 包含 `pane_log_path` |
| `ask codebuddy` 提交 | ⚠️ 成功但 response capture 受限 |
| `pend codebuddy` 获取回复 | ⚠️ 无法提取回复内容 |

**19 个单元测试**: 7 个在 Python 3.9 通过，12 个因 `str \| None` 语法需要 Python 3.10+

---

## 二、CodeBuddy CLI 特性分析

### 2.1 CLI 命令与参数

基于 `CodeBuddy-CLI-使用指南.md`，CodeBuddy CLI 的关键特性：

| 特性 | CodeBuddy CLI | CCB 适配影响 |
|------|--------------|-------------|
| **主命令** | `codebuddy` (简写 `cbc`) | 需在 `_build_codebuddy_start_cmd()` 中使用 |
| **交互模式** | `codebuddy` (REPL) | CCB 分屏需要交互模式 |
| **非交互模式** | `codebuddy -p "查询"` | 不直接用于 CCB 分屏，但可用于 headless 场景 |
| **自动权限** | `-y` / `--dangerously-skip-permissions` | 对应 CCB `-a` 模式 |
| **会话恢复** | `-c` (继续最近) / `-r <id>` (指定 ID) | 对应 CCB `-r` 恢复模式 |
| **输出格式** | `--output-format json/stream-json` | headless 集成可选用 |
| **允许工具** | `--allowedTools "Bash,Read"` | 可选安全限制 |
| **工作目录** | `--add-dir` | 不影响 CCB 适配 |
| **模型选择** | `--model gpt-5` | 可选透传 |

### 2.2 会话数据存储

CodeBuddy CLI 的日志存储在 `~/.codebuddy/` 目录下。CCB 现有实现使用 **pane-log 方式**通信（与 Droid、Copilot 一致），不依赖 CodeBuddy 原生 session 文件。

**通信方式：** pane-log（tmux `pipe-pane` 捕获终端输出）
- 这是最简单可靠的方式，适用于任何没有结构化 JSONL 输出的 CLI
- 已在 `codebuddy_comm.py` 中实现

### 2.3 CodeBuddy CLI 与其他 CLI 的关键差异

| 维度 | CodeBuddy CLI | Claude Code | Codex CLI |
|------|--------------|-------------|-----------|
| 会话文件 | `~/.codebuddy/` 目录 | `~/.claude/projects/<key>/*.jsonl` | `~/.codex/sessions/*.jsonl` |
| 结构化日志 | 无公开 JSONL | JSONL 格式 | JSONL 格式 |
| 输入方式 | stdin / 参数 / pipe | stdin / 参数 | stdin / FIFO |
| 恢复会话 | `-c` / `-r <id>` | `/resume` | 自动恢复 |
| 自动权限 | `-y` | `--dangerously-skip-permissions` | config 配置 |

**结论：** CodeBuddy CLI 的特性与 Droid CLI 最为相似（无公开 JSONL、pane-log 通信），**`_start_droid_tmux()` 是最佳参考模板**。

---

## 三、可行性评估

### 3.1 技术可行性：✅ 高

| 维度 | 评估 | 说明 |
|------|------|------|
| **通信层** | ✅ 已完成 | `codebuddy_comm.py` 完整实现了 pane-log 读取 |
| **协议层** | ✅ 已完成 | `baskd_protocol.py` 已实现 CCB 协议封装 |
| **会话层** | ✅ 已完成 | `baskd_session.py` 已实现会话管理 |
| **Daemon 层** | ✅ 已完成 | `askd/adapters/codebuddy.py` 已注册 |
| **Launcher 层** | ❌ 需实现 | 约 200 行代码，模式固定，参考 Droid 即可 |
| **CLI 兼容性** | ✅ 良好 | CodeBuddy CLI 支持标准 REPL 交互，与 CCB 终端注入完全兼容 |

### 3.2 工作量评估

| 任务类别 | 预估代码行数 | 复杂度 |
|----------|-------------|--------|
| `ccb_start_config.py` 修改 | ~1 行 | 极低 |
| `_build_codebuddy_start_cmd()` | ~20 行 | 低 |
| `_start_codebuddy_tmux()` | ~50 行 | 低（模板化） |
| `_write_codebuddy_session()` | ~60 行 | 低（模板化） |
| `ccb` 分支/导入修改 | ~15 行 | 极低 |
| 测试 | ~100 行 | 中 |
| **总计** | **~250 行** | **低** |

### 3.3 风险评估

| 风险 | 等级 | 应对 |
|------|------|------|
| CodeBuddy CLI 不支持 stdin 注入 | 低 | 已验证支持标准终端输入 |
| 会话恢复机制差异 | 低 | 使用 `-c` 继续最近会话 |
| pane-log 中 ANSI 序列干扰 | 极低 | `_strip_ansi()` 已处理 |
| CCB 协议标记被 CodeBuddy 误解 | 低 | CodeBuddy 会视为普通文本指令 |

---

## 四、适配方案设计

### 4.1 通信架构

```
┌──────────────────────────────────────────────────────────────────┐
│                     tmux / WezTerm                                │
│  ┌───────────────────────────┐                                   │
│  │   CodeBuddy CLI (Pane)    │←── pipe-pane ──→ pane.log        │
│  │   交互式 REPL             │                                   │
│  └────────┬──────────────────┘                                   │
│           │ send_text (注入 prompt)                               │
│  ┌────────▼──────────────────┐                                   │
│  │   baskd (Daemon Adapter)  │                                   │
│  │   wrap_codebuddy_prompt() │──→ 注入 CCB_REQ_ID + 消息        │
│  │   CodebuddyLogReader      │←── 读取 pane.log 寻找 CCB_DONE   │
│  │   extract_reply_for_req() │──→ 提取回复                       │
│  └───────────────────────────┘                                   │
└──────────────────────────────────────────────────────────────────┘
```

### 4.2 启动命令设计

```python
def _build_codebuddy_start_cmd(self) -> str:
    """构建 CodeBuddy CLI 启动命令。"""
    # 检测 codebuddy 或 cbc 命令
    cmd_name = "codebuddy"
    if not shutil.which("codebuddy") and shutil.which("cbc"):
        cmd_name = "cbc"
    
    cmd = cmd_name
    
    # 自动权限模式 (对应 ccb -a)
    if self.auto:
        cmd = f"{cmd} -y"
    
    # 会话恢复 (对应 ccb -r)
    if self.resume:
        cmd = f"{cmd} -c"  # -c 继续最近的对话
    
    return cmd
```

### 4.3 Session 文件格式

```json
{
    "session_id": "ccb-20260411-120000",
    "ccb_session_id": "ccb-20260411-120000",
    "ccb_project_id": "sha256-of-work-dir",
    "runtime_dir": "/path/to/runtime/codebuddy",
    "terminal": "tmux",
    "tmux_session": null,
    "pane_id": "%5",
    "pane_title_marker": "CCB-Codebuddy-abcdef12",
    "work_dir": "/path/to/project",
    "work_dir_norm": "/path/to/project",
    "start_dir": "/path/to/project",
    "active": true,
    "started_at": "2026-04-11 12:00:00",
    "start_cmd": "codebuddy -y -c"
}
```

---

## 五、需要修改/创建的文件清单

### 需要修改的文件

| 文件 | 修改内容 | 行数估计 |
|------|----------|----------|
| `lib/ccb_start_config.py:22` | `_ALLOWED_PROVIDERS` 添加 `"codebuddy"` | 1 行 |
| `ccb:imports` | 导入 `BASK_CLIENT_SPEC` | 1 行 |
| `ccb:_get_start_cmd()` (约 L1912) | 添加 `elif provider == "codebuddy"` 分支 | 3 行 |
| `ccb:_start_provider()` tmux 分支 (约 L1232) | 添加 `elif provider == "codebuddy"` 分支 | 2 行 |
| `ccb:_start_provider_wezterm()` (约 L1274) | 添加 `elif provider == "codebuddy"` session 写入 | 3 行 |
| `ccb:_maybe_start_provider_daemon()` (约 L806) | specs dict 添加 `"codebuddy": BASK_CLIENT_SPEC` | 1 行 |

### 需要新增的方法（在 `ccb` 中）

| 方法 | 职责 | 行数估计 |
|------|------|----------|
| `_build_codebuddy_start_cmd()` | 构建 CodeBuddy CLI 启动命令 | ~20 行 |
| `_start_codebuddy_tmux()` | tmux 模式下启动 CodeBuddy 分屏 | ~50 行 |
| `_write_codebuddy_session()` | 写入 `.codebuddy-session` 文件 | ~60 行 |

### 无需修改的文件（已完成）

- `lib/codebuddy_comm.py` — 通信模块 ✅
- `lib/baskd_protocol.py` — 协议封装 ✅
- `lib/baskd_session.py` — 会话管理 ✅
- `lib/askd/adapters/codebuddy.py` — Daemon 适配器 ✅
- `lib/providers.py` — Provider 规格 ✅
- `bin/ask` — 消息路由 ✅
- `bin/askd` — Adapter 注册 ✅

---

## 六、实施任务分解

### Task 1: 注册 CodeBuddy 为允许的 Provider

**Files:**
- Modify: `lib/ccb_start_config.py:22`

- [ ] **Step 1: 修改 _ALLOWED_PROVIDERS**

```python
# 改前:
_ALLOWED_PROVIDERS = {"codex", "gemini", "opencode", "claude", "droid"}

# 改后:
_ALLOWED_PROVIDERS = {"codex", "gemini", "opencode", "claude", "droid", "codebuddy"}
```

- [ ] **Step 2: 验证修改**

```bash
python -c "
import sys; sys.path.insert(0, 'lib')
from ccb_start_config import _ALLOWED_PROVIDERS
assert 'codebuddy' in _ALLOWED_PROVIDERS, 'codebuddy not in _ALLOWED_PROVIDERS'
print('OK: codebuddy is in _ALLOWED_PROVIDERS')
"
```

- [ ] **Step 3: Commit**

```bash
git add lib/ccb_start_config.py
git commit -m "feat: add codebuddy to allowed providers list"
```

---

### Task 2: 在 ccb 主脚本中导入 CodeBuddy Client Spec

**Files:**
- Modify: `ccb` (顶部 providers import 区域)

- [ ] **Step 1: 找到现有 import 并添加 BASK_CLIENT_SPEC**

在 `ccb` 文件中找到 providers 的 import 行（搜索 `from providers import`），添加 `BASK_CLIENT_SPEC`。

```python
# 在现有 import 中添加:
from providers import (
    CASK_CLIENT_SPEC, GASK_CLIENT_SPEC, OASK_CLIENT_SPEC,
    LASK_CLIENT_SPEC, DASK_CLIENT_SPEC,
    BASK_CLIENT_SPEC,  # CodeBuddy
)
```

- [ ] **Step 2: Commit**

```bash
git add ccb
git commit -m "feat: import BASK_CLIENT_SPEC in ccb launcher"
```

---

### Task 3: 实现 `_build_codebuddy_start_cmd()` 方法

**Files:**
- Modify: `ccb` (在 `_get_start_cmd()` 附近添加)

- [ ] **Step 1: 在 `_get_start_cmd()` 中添加 codebuddy 分支**

```python
# ccb:_get_start_cmd() 中添加:
def _get_start_cmd(self, provider: str) -> str:
    if provider == "codex":
        cmd = self._build_codex_start_cmd()
    elif provider == "gemini":
        cmd = self._build_gemini_start_cmd()
    elif provider == "opencode":
        cmd = self._build_opencode_start_cmd()
    elif provider == "droid":
        cmd = self._build_droid_start_cmd()
    elif provider == "codebuddy":          # 新增
        cmd = self._build_codebuddy_start_cmd()  # 新增
    else:
        cmd = ""
    # ... existing extra args logic
```

- [ ] **Step 2: 实现 `_build_codebuddy_start_cmd()` 方法**

```python
def _build_codebuddy_start_cmd(self) -> str:
    """Build the CodeBuddy CLI startup command."""
    # Prefer 'codebuddy'; fall back to 'cbc' alias
    cmd_name = "codebuddy"
    if not shutil.which("codebuddy") and shutil.which("cbc"):
        cmd_name = "cbc"

    cmd = cmd_name

    # Auto-approve mode (maps to ccb -a flag)
    if self.auto:
        cmd = f"{cmd} -y"

    # Resume mode (maps to ccb -r flag)
    if self.resume:
        cmd = f"{cmd} -c"

    return cmd
```

- [ ] **Step 3: Commit**

```bash
git add ccb
git commit -m "feat: implement _build_codebuddy_start_cmd()"
```

---

### Task 4: 实现 `_start_codebuddy_tmux()` 方法

**Files:**
- Modify: `ccb` (在 `_start_droid_tmux()` 之后添加)

- [ ] **Step 1: 在 tmux 分支中添加 codebuddy case**

```python
# ccb:_start_provider() 中:
if provider == "codex":
    return self._start_codex_tmux(parent_pane=parent_pane, direction=direction)
elif provider == "gemini":
    return self._start_gemini_tmux(parent_pane=parent_pane, direction=direction)
elif provider == "opencode":
    return self._start_opencode_tmux(parent_pane=parent_pane, direction=direction)
elif provider == "droid":
    return self._start_droid_tmux(parent_pane=parent_pane, direction=direction)
elif provider == "codebuddy":  # 新增
    return self._start_codebuddy_tmux(parent_pane=parent_pane, direction=direction)  # 新增
else:
    print(f"❌ {t('unknown_provider', provider=provider)}")
    return None
```

- [ ] **Step 2: 实现 `_start_codebuddy_tmux()` 方法**

参照 `_start_droid_tmux()` (ccb:2346-2396)：

```python
def _start_codebuddy_tmux(
    self,
    *,
    parent_pane: str | None = None,
    direction: str | None = None,
) -> str | None:
    runtime = self.runtime_dir / "codebuddy"
    runtime.mkdir(parents=True, exist_ok=True)

    env_overrides = self._provider_env_overrides("codebuddy")
    start_cmd = (
        self._build_env_prefix(env_overrides)
        + _build_export_path_cmd(self.script_dir / "bin")
        + self._build_codebuddy_start_cmd()
    )
    pane_title_marker = f"CCB-Codebuddy-{self.project_id[:8]}"

    backend = TmuxBackend()

    use_direction = (direction or ("right" if not self.tmux_panes else "bottom")).strip() or "right"
    use_parent = parent_pane
    if not use_parent:
        try:
            use_parent = backend.get_current_pane_id()
        except Exception:
            use_parent = None
    if not use_parent and use_direction == "bottom":
        try:
            use_parent = next(reversed(self.tmux_panes.values()))
        except StopIteration:
            use_parent = None

    try:
        if use_parent and str(use_parent).startswith("%") and not backend.pane_exists(str(use_parent)):
            use_parent = backend.get_current_pane_id()
    except Exception:
        use_parent = None

    pane_id = backend.create_pane("", str(Path.cwd()), direction=use_direction, percent=50, parent_pane=use_parent)
    backend.respawn_pane(pane_id, cmd=start_cmd, cwd=str(Path.cwd()), remain_on_exit=True)
    backend.set_pane_title(pane_id, pane_title_marker)
    backend.set_pane_user_option(pane_id, "@ccb_agent", "Codebuddy")

    self.tmux_panes["codebuddy"] = pane_id

    self._write_codebuddy_session(
        runtime,
        None,
        pane_id=pane_id,
        pane_title_marker=pane_title_marker,
        start_cmd=start_cmd,
    )

    print(f"✅ {t('started_backend', provider='Codebuddy', terminal='tmux pane', pane_id=pane_id)}")
    return pane_id
```

- [ ] **Step 3: Commit**

```bash
git add ccb
git commit -m "feat: implement _start_codebuddy_tmux()"
```

---

### Task 5: 实现 `_write_codebuddy_session()` 方法

**Files:**
- Modify: `ccb` (在 `_write_droid_session()` 之后添加)

- [ ] **Step 1: 实现 `_write_codebuddy_session()` 方法**

参照 `_write_droid_session()` (ccb:2884-2950)，但简化掉 Droid 特有的 session 路径逻辑：

```python
def _write_codebuddy_session(self, runtime, tmux_session, pane_id=None, pane_title_marker=None, start_cmd=None):
    session_file = self._project_session_file(".codebuddy-session")

    writable, reason, fix = check_session_writable(session_file)
    if not writable:
        print(f"❌ Cannot write {session_file.name}: {reason}", file=sys.stderr)
        print(f"💡 Fix: {fix}", file=sys.stderr)
        return False

    data = {
        "session_id": self.session_id,
        "ccb_session_id": self.session_id,
        "ccb_project_id": compute_ccb_project_id(self.project_root),
        "runtime_dir": str(runtime),
        "terminal": self.terminal_type,
        "tmux_session": tmux_session,
        "pane_id": pane_id,
        "pane_title_marker": pane_title_marker,
        "work_dir": str(self.project_root),
        "work_dir_norm": _normalize_path_for_match(str(self.project_root)),
        "start_dir": str(self.invocation_dir),
        "active": True,
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "start_cmd": str(start_cmd) if start_cmd else None,
    }

    ok, err = safe_write_session(session_file, json.dumps(data, ensure_ascii=False, indent=2))
    if not ok:
        print(err, file=sys.stderr)
        return False
    try:
        upsert_registry({
            "ccb_session_id": self.session_id,
            "ccb_project_id": compute_ccb_project_id(self.project_root),
            "work_dir": str(self.project_root),
            "terminal": self.terminal_type,
            "providers": {
                "codebuddy": {
                    "pane_id": pane_id,
                    "pane_title_marker": pane_title_marker,
                    "session_file": str(session_file),
                }
            },
        })
    except Exception:
        pass
    self._maybe_start_provider_daemon("codebuddy")
    return True
```

- [ ] **Step 2: Commit**

```bash
git add ccb
git commit -m "feat: implement _write_codebuddy_session()"
```

---

### Task 6: 在 WezTerm 分支中添加 CodeBuddy 支持

**Files:**
- Modify: `ccb:_start_provider_wezterm()` (约 L1274-1295)

- [ ] **Step 1: 在 wezterm session 写入分支中添加 codebuddy**

```python
# 在 _start_provider_wezterm() 中，找到 elif provider == "droid" 之后:
elif provider == "droid":
    self._write_droid_session(runtime, None, pane_id=pane_id, pane_title_marker=pane_title_marker, start_cmd=start_cmd)
elif provider == "codebuddy":  # 新增
    self._write_codebuddy_session(runtime, None, pane_id=pane_id, pane_title_marker=pane_title_marker, start_cmd=start_cmd)
else:
    print(f"❌ {t('unknown_provider', provider=provider)}")
    return None
```

- [ ] **Step 2: Commit**

```bash
git add ccb
git commit -m "feat: add codebuddy support in WezTerm launcher"
```

---

### Task 7: 在 daemon 自启动中添加 CodeBuddy

**Files:**
- Modify: `ccb:_maybe_start_provider_daemon()` (约 L806-812)

- [ ] **Step 1: 在 specs dict 中添加 codebuddy**

```python
# 改前:
specs = {
    "codex": CASK_CLIENT_SPEC,
    "gemini": GASK_CLIENT_SPEC,
    "opencode": OASK_CLIENT_SPEC,
    "claude": LASK_CLIENT_SPEC,
    "droid": DASK_CLIENT_SPEC,
}

# 改后:
specs = {
    "codex": CASK_CLIENT_SPEC,
    "gemini": GASK_CLIENT_SPEC,
    "opencode": OASK_CLIENT_SPEC,
    "claude": LASK_CLIENT_SPEC,
    "droid": DASK_CLIENT_SPEC,
    "codebuddy": BASK_CLIENT_SPEC,
}
```

- [ ] **Step 2: Commit**

```bash
git add ccb
git commit -m "feat: enable codebuddy daemon autostart"
```

---

### Task 8: 编写测试

**Files:**
- Create: `test/test_codebuddy_integration.py`

- [ ] **Step 1: 编写 provider 注册测试**

```python
"""Tests for CodeBuddy provider integration."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))


def test_codebuddy_in_allowed_providers():
    from ccb_start_config import _ALLOWED_PROVIDERS
    assert "codebuddy" in _ALLOWED_PROVIDERS


def test_bask_specs_exist():
    from providers import BASKD_SPEC, BASK_CLIENT_SPEC
    assert BASKD_SPEC.daemon_key == "baskd"
    assert BASKD_SPEC.protocol_prefix == "bask"
    assert BASK_CLIENT_SPEC.session_filename == ".codebuddy-session"


def test_wrap_codebuddy_prompt():
    from baskd_protocol import wrap_codebuddy_prompt
    result = wrap_codebuddy_prompt("hello world", "test-req-123")
    assert "CCB_REQ_ID: test-req-123" in result
    assert "hello world" in result
    assert "CCB_DONE: test-req-123" in result


def test_extract_reply_for_req():
    from baskd_protocol import extract_reply_for_req
    text = "CCB_REQ_ID: req-1\n\nThis is the reply.\n\nCCB_DONE: req-1"
    reply = extract_reply_for_req(text, "req-1")
    assert "This is the reply." in reply


def test_codebuddy_log_reader_init():
    from codebuddy_comm import CodebuddyLogReader
    reader = CodebuddyLogReader(work_dir=Path.cwd())
    state = reader.capture_state()
    assert "offset" in state


def test_codebuddy_session_module():
    from baskd_session import find_project_session_file, compute_session_key
    # find_project_session_file should return None for non-existent session
    result = find_project_session_file(Path("/tmp/nonexistent"))
    assert result is None
```

- [ ] **Step 2: 运行测试**

```bash
pytest test/test_codebuddy_integration.py -v
```

- [ ] **Step 3: Commit**

```bash
git add test/test_codebuddy_integration.py
git commit -m "test: add codebuddy provider integration tests"
```

---

### Task 9: 端到端验证

- [ ] **Step 1: 语法检查**

```bash
python -m compileall -q lib bin ccb
```

- [ ] **Step 2: 运行全部测试**

```bash
pytest test/ -v --tb=short
```

- [ ] **Step 3: 手动验证（需要 codebuddy CLI 已安装）**

```bash
# 在 tmux 中测试:
ccb codebuddy

# 测试 ask 命令:
ask codebuddy "hello, please respond with CCB_DONE marker"

# 测试 ping:
ccb-ping codebuddy

# 测试 pend:
pend codebuddy
```

---

## 七、风险与应对

### 7.1 CCB 协议标记兼容性

**风险：** CodeBuddy CLI 可能不理解 `CCB_REQ_ID` / `CCB_DONE` 标记，导致回复中缺少 `CCB_DONE`。

**应对：** 
- `wrap_codebuddy_prompt()` 已在消息尾部明确要求 CodeBuddy 以 `CCB_DONE: <req_id>` 结尾
- CodeBuddy CLI 是一个通用 AI 编程助手，能理解并遵循指令中的格式要求
- 如果 CodeBuddy 偶尔遗漏 `CCB_DONE`，现有 adapter 的 timeout 机制会处理（返回 `COMPLETION_STATUS_INCOMPLETE`）
- 可选优化：在 `CODEBUDDY.md` 或 system prompt 中添加 CCB 协议说明

### 7.2 会话恢复的差异

**风险：** `ccb -r` 恢复模式下，CodeBuddy CLI 的 `-c` 参数可能无法准确恢复上次的 CCB 会话。

**应对：**
- `-c` 恢复的是 CodeBuddy 最近的会话，通常就是 CCB 创建的那个
- 如果需要精确恢复，可以读取 `~/.codebuddy/` 中的 session ID，使用 `-r <session-id>` 参数
- 这可以作为后续优化点

### 7.3 pane-log 延迟

**风险：** tmux `pipe-pane` 的日志写入可能存在延迟。

**应对：**
- 这是所有 pane-log provider（Droid、Copilot）的共性问题
- `CodebuddyAdapter` 已实现 anchor grace 机制和 rebound 扫描（参见 `handle_task()` 中的 `anchor_grace_deadline` 和 `rebounded` 逻辑）
- 现有实现已充分处理此问题

### 7.4 CodeBuddy CLI 未安装

**风险：** 用户系统中没有安装 CodeBuddy CLI。

**应对：**
- `_build_codebuddy_start_cmd()` 应检测 `codebuddy` / `cbc` 命令是否存在
- 如果不存在，在 `_start_codebuddy_tmux()` 中给出安装提示
- 这与其他 provider（codex/gemini 等）的处理方式一致

### 7.5 ⚠️ Response Capture Limitation (已知限制)

**问题：** `ask codebuddy` / `pend codebuddy` 无法可靠捕获 CodeBuddy 的回复。

**根本原因：**
1. CCB 使用 `tmux pipe-pane` 捕获终端输出到日志文件
2. CCB 协议标记 (`CCB_REQ_ID`, `CCB_DONE`) 在 CodeBuddy 的 TUI 内部渲染为 ANSI 彩色文本
3. `CodebuddyLogReader._strip_ansi()` 会移除所有 ANSI 序列，包括 CCB 标记

**影响：**
- `ask codebuddy` 提交请求后会超时（因为无法从 pane log 中检测到 `CCB_DONE` 标记）
- `pend codebuddy` 无法提取回复内容
- `ccb-ping codebuddy` 仍然正常工作

**Workaround (临时解决方案):**
- 使用 `tmux capture-pane -t <pane_id> -p` 直接查看 CodeBuddy 窗格的输出
- CodeBuddy 本身运行完全正常，只是程序化的回复捕获受限

**可能的解决方向：**
1. **修改 `CodebuddyLogReader`** 使用 `tmux capture-pane` API 替代 pane-log
2. **CodeBuddy 输出模式** 探索 CodeBuddy CLI 是否有非 TUI/JSON 输出模式
3. **标记位置调整** 尝试在 CodeBuddy TUI 外部（而非内部渲染）输出 CCB 标记

---

## 附录：完整数据流

```
用户执行: ccb codebuddy
    │
    ▼
ccb 主脚本
    ├── ccb_start_config 解析 ccb.config → providers 列表包含 "codebuddy"
    ├── _start_provider("codebuddy")
    │   ├── tmux: _start_codebuddy_tmux()
    │   │   ├── 创建 runtime 目录
    │   │   ├── _build_codebuddy_start_cmd() → "codebuddy -y -c"
    │   │   ├── TmuxBackend.create_pane() → 创建新终端窗格
    │   │   ├── respawn_pane() → 在窗格中执行 codebuddy 命令
    │   │   ├── set_pane_title() → "CCB-Codebuddy-abcdef12"
    │   │   └── _write_codebuddy_session() → .ccb/.codebuddy-session
    │   │
    │   └── wezterm: _start_provider_wezterm()
    │       ├── WeztermBackend.create_pane()
    │       └── _write_codebuddy_session()
    │
    └── _maybe_start_provider_daemon("codebuddy")
        └── 启动统一 askd daemon (如未运行)

用户执行: ask codebuddy "请帮我 review 这段代码"
    │
    ▼
bin/ask → PROVIDER_DAEMONS["codebuddy"] = "bask"
    │
    ▼
bin/askd → CodebuddyAdapter.handle_task()
    ├── load_project_session() → 读取 .codebuddy-session
    ├── ensure_pane() → 验证窗格存活
    ├── CodebuddyLogReader.capture_state() → 记录日志偏移
    ├── wrap_codebuddy_prompt() → CCB_REQ_ID + 消息 + CCB_DONE 要求
    ├── backend.send_text() → 注入到 CodeBuddy 窗格
    ├── [等待] log_reader.wait_for_events() → 监控 pane.log
    ├── extract_reply_for_req() → 提取回复
    └── notify_completion() → 通知调用者

用户执行: pend codebuddy
    │
    ▼
获取 CodeBuddy 的回复内容
```
