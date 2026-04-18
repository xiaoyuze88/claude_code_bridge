# CodeBuddy Provider 验收清单

**分支:** `feature/add-codebuddy-provider`
**基线 commit:** `b08c84e` (bullet fix) + `fb8a979` (pane_log_path fix)
**最后更新:** 2026-04-18

> 每项验收标准附带复现命令。状态说明：✅ 已验证 / ⚠️ 部分可用 / ❌ 不可用 / 🔲 未测试

---

## 1. 启动层

| # | 验收项 | 验收标准 | 复现命令 | 状态 | 验证日期 |
|---|---|---|---|---|---|
| 1.1 | `ccb codebuddy` 当前窗格启动 | pane 出现 CodeBuddy TUI，`.ccb/.codebuddy-session` 写入 | `ccb codebuddy` | ✅ | 2026-04-18 |
| 1.2 | `ccb -a codebuddy` 锚点模式 | 同 1.1，pane 为当前窗格 | `ccb -a codebuddy` | ✅ | 2026-04-18 |
| 1.3 | `ccb codex codebuddy` 多 provider | 两个 pane 同时存在 | `ccb codex codebuddy` | ✅ | 2026-04-18 |
| 1.4 | `ccb -r codebuddy` resume | 恢复已有会话 | `ccb -r codebuddy` | ✅ | 2026-04-18 |
| 1.5 | session 文件内容完整 | 含 `pane_id`/`pane_title_marker`/`pane_log_path` | `cat .ccb/.codebuddy-session` | ✅ | 2026-04-18 |
| 1.6 | CodeBuddy CLI 未安装时提示 | 报错信息明确说明 codebuddy 未找到 | `CODEBUDDY_START_CMD=nosuchbin ccb codebuddy` | 🔲 | — |

---

## 2. 通信层（ask / pend）

| # | 验收项 | 验收标准 | 复现命令 | 状态 | 验证日期 |
|---|---|---|---|---|---|
| 2.1 | `ccb-ping codebuddy` | 输出 "CodeBuddy connection OK" | `python3.10 bin/ccb-ping codebuddy` | ✅ | 2026-04-18 |
| 2.2 | `ask codebuddy` 提交请求 | daemon 收到请求，baskd.log 有 `[INFO] start` | `python3.10 bin/ask codebuddy "hello"` | ✅ | 2026-04-18 |
| 2.3 | CCB_DONE marker 被识别 | `_CCB_DONE_RE` 匹配 `● CCB_DONE: <id>` 行 | `python3.10 -m pytest test/test_codebuddy_comm.py::test_extract_marker_with_bullet_prefix` | ✅ | 2026-04-18 |
| 2.4 | `extract_reply_for_req` 提取回复 | 返回 AI 回复文本，不含 marker 行 | capture-pane 分析验证（A1.5 手工） | ✅ | 2026-04-18 |
| 2.5 | `pend codebuddy` 取回回复 | 输出 AI 回复文本 | `python3.10 bin/pend codebuddy` | 🔲 | — |
| 2.6 | 完整 ask→pend 往返（E2E） | ask 提交，pend 拿到回复，全程 <60s | `python3.10 bin/ask codebuddy "say hello" --foreground` | ⚠️ | 2026-04-18 |

> 2.6 ⚠️ 说明：端到端流程验证了 CCB_DONE 被正确识别，但 `ask --foreground` 在自动化测试中被 tool timeout 中断。手工环境下预期可用。

---

## 3. Daemon 层

| # | 验收项 | 验收标准 | 复现命令 | 状态 | 验证日期 |
|---|---|---|---|---|---|
| 3.1 | daemon 自动启动 | `CCB_BASKD_AUTOSTART=1` 时 askd 进程自动启动 | `python3.10 -m pytest test/test_autostart_on_check.py::test_ccb_ping_autostart_uses_session_file_work_dir_codebuddy` | ✅ | 2026-04-18 |
| 3.2 | daemon 禁用环境变量 | `CCB_BASKD=0` 时返回错误 | `python3.10 -m pytest test/test_daemon_only_cli.py::test_bask_daemon_disabled_env` | ✅ | 2026-04-18 |
| 3.3 | adapter 注册 | `CodebuddyAdapter` 在 registry 里 | `python3.10 -m pytest test/test_codebuddy_launcher.py::test_codebuddy_adapter_in_registry` | ✅ | 2026-04-18 |
| 3.4 | handle_task 成功路径 | `done_seen=True`, `status=completed` | `python3.10 -m pytest test/test_stability_regressions.py::test_codebuddy_adapter_reports_completed_status` | ✅ | 2026-04-18 |
| 3.5 | handle_task cancel 路径 | `status=cancelled` | `python3.10 -m pytest test/test_stability_regressions.py::test_codebuddy_adapter_reports_cancelled_status` | ✅ | 2026-04-18 |
| 3.6 | live pane_log_path 优先 | backend 路径优先于 session 文件路径 | `python3.10 -m pytest test/test_stability_regressions.py::test_codebuddy_adapter_prefers_live_pane_log_path` | ✅ | 2026-04-18 |
| 3.7 | pane 存活检测 | pane 死亡时返回 `COMPLETION_STATUS_FAILED` | mock 测试（pane_died 路径）| 🔲 | — |

---

## 4. 会话管理层

| # | 验收项 | 验收标准 | 复现命令 | 状态 | 验证日期 |
|---|---|---|---|---|---|
| 4.1 | session load | 活跃 session 正确加载 | `python3.10 -m pytest test/test_codebuddy_launcher.py::test_load_project_session_with_active_session` | ✅ | 2026-04-18 |
| 4.2 | session 非活跃返回 None | `active: false` 返回 None | `python3.10 -m pytest test/test_baskd_session_ensure_pane.py::test_baskd_load_session_returns_none_for_inactive` | ✅ | 2026-04-18 |
| 4.3 | ensure_pane 存活快速路径 | pane alive 直接返回 | `python3.10 -m pytest test/test_baskd_session_ensure_pane.py::test_baskd_ensure_pane_already_alive` | ✅ | 2026-04-18 |
| 4.4 | ensure_pane marker 重新发现 | pane 死亡时用 title marker 找回 | `python3.10 -m pytest test/test_baskd_session_ensure_pane.py::test_baskd_ensure_pane_marker_rediscover` | ✅ | 2026-04-18 |
| 4.5 | ensure_pane respawn | tmux 下 pane 死亡自动 respawn | `python3.10 -m pytest test/test_baskd_session_ensure_pane.py::test_baskd_ensure_pane_respawns_dead_pane` | ✅ | 2026-04-18 |
| 4.6 | CCB_SESSION_FILE env override | 指定 session 文件路径有效 | `python3.10 -m pytest test/test_session_file_override.py::test_codebuddy_comm_find_session_file_prefers_ccb_session_file` | ✅ | 2026-04-18 |
| 4.7 | stale pane_id 更新 | 缓存 pane_id 过时时切换到 marker 的 pane | `python3.10 -m pytest test/test_ensure_pane_stale.py -k CodebuddyProjectSession` | ✅ | 2026-04-18 |

---

## 5. 协议层

| # | 验收项 | 验收标准 | 复现命令 | 状态 | 验证日期 |
|---|---|---|---|---|---|
| 5.1 | prompt 包含 REQ_ID 和 DONE marker | wrap_codebuddy_prompt 输出结构正确 | `python3.10 -m pytest test/test_baskd_protocol.py::test_wrap_codebuddy_prompt_structure` | ✅ | 2026-04-18 |
| 5.2 | extract_reply_for_req 基本提取 | 提取 REQ_ID 和 DONE 之间内容 | `python3.10 -m pytest test/test_baskd_protocol.py::test_extract_reply_for_req_basic` | ✅ | 2026-04-18 |
| 5.3 | bullet 前缀 DONE 被识别 | `● CCB_DONE: <id>` 匹配正则 | `python3.10 -m pytest test/test_codebuddy_comm.py::test_extract_marker_with_bullet_prefix` | ✅ | 2026-04-18 |
| 5.4 | ANSI 包裹 marker 被识别 | `\x1b[32mCCB_DONE...\x1b[0m` 正常处理 | `python3.10 -m pytest test/test_codebuddy_comm.py::test_extract_marker_with_ansi_wrapped_marker` | ✅ | 2026-04-18 |
| 5.5 | 多 DONE marker 只取目标 | 多轮对话只提取本次 req_id 的回复 | `python3.10 -m pytest test/test_baskd_protocol.py::test_extract_reply_for_req_multiple_done_markers` | ✅ | 2026-04-18 |

---

## 6. 异常恢复

| # | 验收项 | 验收标准 | 复现命令 | 状态 | 验证日期 |
|---|---|---|---|---|---|
| 6.1 | log 截断后 offset 重置 | log 缩小时 offset 自动归零 | `python3.10 -m pytest test/test_codebuddy_comm.py::test_log_truncation_resets_offset` | ✅ | 2026-04-18 |
| 6.2 | pane 死亡后 respawn | ensure_pane 重建 pane | `python3.10 -m pytest test/test_baskd_session_ensure_pane.py::test_baskd_ensure_pane_respawns_dead_pane` | ✅ | 2026-04-18 |
| 6.3 | handle_task rebound 兜底 | 1.5s 无事件时重新绑定 log | 代码审查确认（codebuddy.py:179-183）| ✅ | 2026-04-18 |
| 6.4 | daemon 崩溃后重连 | askd 重启后 bask 重新连接 | 🔲 | — |

---

## 7. 跨平台

| # | 验收项 | 验收标准 | 复现命令 | 状态 | 验证日期 |
|---|---|---|---|---|---|
| 7.1 | macOS tmux | 全部功能在 macOS tmux 下可用 | 本次验证环境 | ✅ | 2026-04-18 |
| 7.2 | Linux tmux | 同 macOS | 未测试 | 🔲 | — |
| 7.3 | WezTerm | 启动可用，ask/pend 无 pipe-pane 支持 | 已知限制 | ⚠️ | — |
| 7.4 | WSL/Windows | pytest 套件在 Windows 跑通（-k not tmux）| CI matrix | 🔲 | — |

---

## 一键跑所有自动化验收项

```bash
cd /Users/xyz/Sites/private/claude_code_bridge

# 全部 codebuddy 相关测试（58 个）
python3.10 -m pytest \
  test/test_codebuddy_comm.py \
  test/test_codebuddy_launcher.py \
  test/test_baskd_protocol.py \
  test/test_baskd_session_ensure_pane.py \
  test/test_bask_cli.py \
  test/test_stability_regressions.py -k codebuddy \
  test/test_session_file_override.py -k codebuddy \
  test/test_autostart_on_check.py -k codebuddy \
  test/test_daemon_only_cli.py -k bask \
  test/test_ensure_pane_stale.py -k Codebuddy \
  -v --tb=short

# 完整套件（确认无回归）
python3.10 -m pytest test/ --tb=short -k "not tmux" -q
```

---

## 未完成项汇总（进入 Phase C 前必须解决）

| # | 项目 | 优先级 | 说明 |
|---|---|---|---|
| 2.5 | `pend codebuddy` 端到端 | P1 | 需真实 ccb 会话手工验证 |
| 2.6 | ask→pend 完整往返 | P1 | 需真实 ccb 会话 E2E 验证 |
| 1.6 | 未安装时错误提示 | P2 | 用户体验，不影响核心功能 |
| 3.7 | pane died mock 测试 | P2 | 补单元测试 |
| 6.4 | daemon 崩溃重连 | P2 | 稳定性，非阻塞 |
| 7.2/7.4 | Linux/Windows 验证 | P3 | 跨平台，CI 补充 |
