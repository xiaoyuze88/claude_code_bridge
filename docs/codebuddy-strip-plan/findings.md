# Findings · CCB → CodeBuddy-only 改造

> 持久化调研发现。任何非代码可推导的事实都放这里,避免下次对话重复调研。

**最后更新:** 2026-04-18 Session 3（live session smoke 验证，发现 pane_id 写入 bug）

---

## 新发现：pane_id 与启动方式有关（2026-04-18 Session 3）

**现象：** `tmux split-window -h "python3.10 ./ccb -a codebuddy"` 启动时，session 文件写入的 `pane_id`（`%5`/bash）与实际 CodeBuddy 进程所在 pane（`%6`/python3.10）不一致。

**根因：** 这不是 bug，是使用姿势问题。`split-window "cmd"` 会先创建一个 bash pane（`%5`），在里面执行 cmd，cmd 再 spawn 新进程（`%6`）。`ccb` 看到的"当前 pane"是 `%5`，所以写入 `%5`。

**正确启动方式：**
```bash
tmux split-window -h   # 先开新 pane，进入 bash
python3.10 ./ccb codebuddy   # 在新 pane 里直接跑（current pane 模式）
```
或者在已有的 split pane 里直接 `python3.10 ./ccb codebuddy`，这样 pane_id 就是当前 pane，没有偏差。

**不需要修代码。**

---

## B2 live session 验证结果（2026-04-18 Session 3）

## B2 live session 验证结果（2026-04-18 Session 3）

smoke 脚本 `bash test/e2e/codebuddy_smoke.sh` 在有活跃 CodeBuddy 会话下首次完整运行：
- **25 passed, 0 failed, 0 skipped**
- Section 5（ccb-ping + ask+pend）全绿
- 需手动修正 session 文件 pane_id（见上方 bug）

---

## A1 Bug 根因（2026-04-18 Session 2，实地实验确认）

### 真实根因：CodeBuddy TUI Markdown bullet 前缀

**不是** ANSI 剥离问题。

pipe-pane 日志里 marker 文字**完整存在**，ANSI 剥离后正则也能读到。但 CodeBuddy 用 Markdown 列表格式渲染 AI 回复，在 `CCB_DONE:` 行前面加了 `● `（Unicode bullet `\u25cf` U+25CF）：

```
● CCB_DONE: 20260418-191243-449-66180-1
```

原来的正则 `^\s*CCB_DONE:` 中 `\s*` 只匹配空白，不匹配 `●`，导致匹配失败。

### 修复方案（已实现）

把 `^\s*` 改为 `^[^\w\n]*`（允许行首有任意非单词、非换行字符）。

修改文件：
- `lib/codebuddy_comm.py`：`_CCB_REQ_ID_RE`、`_CCB_DONE_RE`
- `lib/baskd_protocol.py`：`ANY_DONE_LINE_RE`、`extract_reply_for_req` 内的 `target_re`

测试：57 passed ✅

---

## A0 调研结果（2026-04-18 Session 2）

### A0.1 · git 状态

- **分支**: `feature/add-codebuddy-provider`
- **改动性质**: 全部为 staged（已 `git add`），尚未 commit
- **71 个文件改动**，+2651 / -96 行
- **核心 daemon 层文件**（`lib/codebuddy_comm.py`, `lib/baskd_protocol.py`, `lib/baskd_session.py`, `lib/askd/adapters/codebuddy.py`, `bin/bask`）已在 commit `10d0750`（`feat: add Tencent CodeBuddy CLI as new provider`）中提交
- staged 改动主要是：`CODEBUDDY.md` 新增、`codebuddy_skills/` 新增、`ccb` 主脚本改动(+215行)、测试文件新增、文档新增

### A0.2 · 测试基线

- **测试命令**: `python3.10 -m pytest test/test_codebuddy_launcher.py test/test_baskd_protocol.py test/test_baskd_session_ensure_pane.py test/test_bask_cli.py -v`
- **结果**: **38 passed, 0 failed** ✅
- **Python 版本注意**: 系统 `python3` 是 3.9，不支持 `str | None` 语法，需用 `python3.10` 跑

### A0.3 · bug 机制分析

**`_strip_ansi()` 本身不会吃掉 marker 文字内容**——它只删 `\x1b[...m` 这类 escape 序列，marker 字符串本身会保留。

**真正的 bug 原因更可能是**：CodeBuddy TUI 是全屏重绘应用，`pipe-pane` 捕获的原始 log 包含大量 cursor movement 序列（`\x1b[row;colH`、`\r`、`\x1b[2J` 等）。`_strip_ansi()` 删掉这些后，剩余文字是按 **raw 字节流顺序**拼接的，而非屏幕显示顺序——marker 行可能被 TUI 的重绘分割成多个碎片，导致正则匹配失败。

**需要 A1.1 实地实验**来确认：
- marker 在 `pipe-pane` log 里的确切字节形态
- `tmux capture-pane -J -p`（无 escape）对比效果

### A0.4 · 测试覆盖审查结论

经全面审查，codebuddy 路径的测试覆盖**基本完整**，只有两个真实缺口：
1. `CodebuddyAdapter.handle_task` 正常成功路径（done_seen=True）无 mock 测试
2. ANSI 包裹 **marker 本身**的 case 不存在（现有测试只测了正文里有 ANSI）

这两个缺口已补入 task_plan.md A1.5-pre。

### 确认已知的事实 vs 仍不确定

**确信的事实：**
- 38 个 CodeBuddy 单元测试全部通过（Launcher + Protocol + Session + CLI + Adapter 层）
- Launcher 层完全可用（`ccb codebuddy`/`ccb-ping codebuddy` 正常）
- `ask codebuddy` / `pend codebuddy` 因 marker 捕获问题不可用
- `_strip_ansi()` 的正则覆盖 CSI/OSC/Fe 序列

**仍不确定：**
- marker 在真实 `pipe-pane` log 里的确切字节形态（需 A1.1 实地看）
- CodeBuddy CLI 是否支持 `NO_COLOR=1` 或 `--no-color`（方案 C 的前提）
- `tmux capture-pane -J -p` 在 CodeBuddy 场景下是否干净可用（方案 A 的前提）

---

## 项目背景与决策上下文

- **终极目标**:CCB 仓库最终只服务 CodeBuddy 这一个 provider。原因:公司内部场景下,CodeBuddy 已能同时接入国产 + 外部模型,适配它一个就能覆盖所有使用需求,其他 provider 是包袱。
- **但现在不能立刻删**:CodeBuddy 本身是半成品,有已知未修复 bug(详见下"核心 Bug")。半成品状态下剥离其他 provider 会:
  - 丢失行为基线(出问题不知道"正常的 ask/pend 应该怎样")
  - 删掉共享层交叉验证来源(基础设施现在靠 6 个 provider 交叉测试)
  - 维护性下降(上游任何对 adapter 基类/terminal.py 的修复,都变成难 cherry-pick)
- **正确顺序**:稳定 CodeBuddy → 建立验收测试 → 才能安全剥离

---

## CodeBuddy 当前完成度(据现有文档)

来源:`docs/ccb-codebuddy-cli-adaptation-plan.md` 第 1.5 节 + `docs/ccb-codebuddy-test-report.md` 第 2 节

### ✅ 已跑通
- `ccb -a codebuddy`(锚点模式)
- `ccb codebuddy`(当前窗格模式)
- `ccb codex codebuddy`(多 provider 分屏)
- `ccb -r codebuddy`(恢复模式)
- `ccb-ping codebuddy` → 返回 "CodeBuddy connection OK"
- `.codebuddy-session` 文件正确写入,包含 `pane_id` / `pane_title_marker` / `pane_log_path`
- `pipe-pane` 配置生效(`pane_pipe=1`)
- 19 个单元测试通过(`test/test_codebuddy_launcher.py`)
- 完整 pytest 272 passed / 1 failed(失败项 `test_worker_pool` 是已有 bug,与 codebuddy 无关)

### ⚠️ 不可靠
- `ask codebuddy` 提交请求会超时
- `pend codebuddy` 拿不到回复内容
- 根因:**CCB marker 被 ANSI 剥离一起吃掉(详见"核心 Bug")**

### 未覆盖
- 长会话(>10MB pipe-pane 日志)下的性能和正确性
- CodeBuddy 崩溃后 daemon 的恢复行为
- macOS / Linux / WSL / Windows 跨平台表现(只在当前开发机验证过)
- pane 被 kill 后的恢复

---

## 核心 Bug:ANSI 剥离吞并 CCB marker

**来源:** `docs/ccb-codebuddy-cli-adaptation-plan.md` 7.5 节 + `docs/ccb-codebuddy-test-report.md` 第 2.3 节

### 机制
1. CCB 用 `tmux pipe-pane` 把终端输出捕获到日志文件
2. CodeBuddy 是 TUI 应用,所有输出(包括 CCB 要求它打印的 `CCB_REQ_ID:` / `CCB_DONE:` 这些 marker)被**ANSI 转义序列包裹**渲染成彩色文本
3. `lib/codebuddy_comm.py:45` 的 `_strip_ansi()` 用统一正则剥离所有 ANSI,**marker 和它周围的 ANSI 一起被抹掉**
4. 结果:LogReader 永远看不到 marker → adapter 判定未完成 → 超时

### 影响
- `ask codebuddy` / `pend codebuddy` 双双不可用
- `ccb-ping` 仍然工作(它用的是 Communicator.ping,不走 marker 通路)

### 候选方案
详见 `task_plan.md` A1.2:
- **A**: 改用 `tmux capture-pane -J -p`
- **B**: 剥离前先抽取 marker 行
- **C**: 注入 prompt 时让 CodeBuddy 禁用 ANSI(需验证支持)

**选择原则**:先做定性实验(A1.1),不要上来就选方案。

---

## 关键文件清单(快速定位)

### CodeBuddy 自身核心(5 个文件,1243 行)
- `/Users/xyz/Sites/private/claude_code_bridge/lib/codebuddy_comm.py`(500 行)— pane-log 读取,ANSI 剥离
- `/Users/xyz/Sites/private/claude_code_bridge/lib/baskd_session.py`(186 行)— 会话管理
- `/Users/xyz/Sites/private/claude_code_bridge/lib/baskd_protocol.py`(96 行)— 协议封装
- `/Users/xyz/Sites/private/claude_code_bridge/lib/askd/adapters/codebuddy.py`(244 行)— daemon 适配器
- `/Users/xyz/Sites/private/claude_code_bridge/bin/bask`(217 行)— CLI 入口

### CodeBuddy 相关测试
- `/Users/xyz/Sites/private/claude_code_bridge/test/test_codebuddy_comm.py`
- `/Users/xyz/Sites/private/claude_code_bridge/test/test_baskd_protocol.py`
- `/Users/xyz/Sites/private/claude_code_bridge/test/test_baskd_session_ensure_pane.py`
- `/Users/xyz/Sites/private/claude_code_bridge/test/test_codebuddy_launcher.py`
- `/Users/xyz/Sites/private/claude_code_bridge/test/test_bask_cli.py`

### Launcher 层 CodeBuddy 相关代码位置(据 `docs/ccb-codebuddy-test-report.md` 1.2 节)
- `ccb:_build_codebuddy_start_cmd()`(约 line 2111)
- `ccb:_start_codebuddy_tmux()`(约 line 2426)
- `ccb:_start_codebuddy_current_pane()`(约 line 2762)
- `ccb:_write_codebuddy_session()`(约 line 3072)

### 共享基础(删除 Phase C 时要保留)
- `lib/terminal.py`(1600 行)— 所有 provider 都用,tmux/wezterm 抽象
- `lib/ccb_protocol.py`(100 行)— marker 定义
- `lib/askd_server.py` / `lib/askd_client.py` / `lib/askd_runtime.py` / `lib/askd_rpc.py` — daemon 框架
- `lib/askd/adapters/base.py` — adapter 基类
- `lib/providers.py` — 删除时只保留 BASKD_SPEC / BASK_CLIENT_SPEC
- `lib/session_utils.py` / `lib/pane_registry.py` / `lib/project_id.py` / `lib/ccb_config.py` — 通用工具

---

## 架构关键事实(防止遗忘)

1. **两层架构**:
   - Launcher 层(`ccb` 主脚本)负责启动分屏、写 session 文件、起 daemon
   - Daemon 层(`askd` + adapter)负责 ask/pend 消息收发
   - 这两层独立,Launcher 现在已完整,Daemon 层因为 A1 bug 不完整

2. **CodeBuddy 走 pane-log 方式通信**:
   - 不同于 Claude / Codex 的结构化 JSONL
   - 同 Droid / Copilot / Qwen 属于"pane-log 组"
   - 这是 7.5 节 bug 的根因——结构化组没这个问题

3. **协议 marker 格式**:
   - `CCB_REQ_ID: <id>` / `CCB_DONE: <id>`
   - 支持新旧两种 req_id 格式(32 位 hex / datetime-PID)
   - 定义在 `lib/ccb_protocol.py`,所有 provider 通用

---

## 当前分支状态

- **分支**: `feature/add-codebuddy-provider`
- **未提交改动**: 有,涉及 `ccb` / `bin/ccb-ping` / `bin/pend` / README / 多个 skills 目录 / `codebuddy_skills/` 新增
- **待办**: A0.1 具体盘点 diff,判断是否要先合并一部分稳定下来

---

## 仍不确定的事实(待 A0 阶段调查)

- [ ] 当前未提交改动中,哪些是已完成 Launcher 适配的 codebuddy 代码,哪些是其他 skills 的无关修改
- [ ] `ccb-ping codebuddy` 报 OK 但 `ask codebuddy` 超时——具体是在 handle_task 的哪个阶段卡住(wait 超时 vs 注入失败)
- [ ] CodeBuddy CLI 自身是否有办法在收到 `NO_COLOR` 或 `--no-color` 时禁用 ANSI
- [ ] `tmux capture-pane -J -p` 的输出在 CodeBuddy 场景下,marker 是否完整可见

---

## 参考资料

- `docs/ccb-codebuddy-cli-adaptation-plan.md` — 最详细的 Launcher 层适配方案(已完成)
- `docs/ccb-codebuddy-test-report.md` — 验证结果和已知限制
- `docs/caskd-wezterm-daemon-plan.md` — Codex 的 WezTerm daemon 方案(可作对照参考)
- `CODEBUDDY.md` / `CLAUDE.md` — 项目整体架构与 CodeBuddy 特定章节
- 同目录 `task_plan.md` / `progress.md`
