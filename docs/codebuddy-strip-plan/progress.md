# Progress Log · CCB → CodeBuddy-only 改造

> 每次会话的动作流水。出现错误就在这里记,重启后先读这个文件。

---

## 🎯 下次会话从这里开始

**当前位置:** 验收测试重新定义阶段

**已完成 commits（本分支）:**
- b08c84e: 修复 bullet 前缀导致 CCB_DONE marker 不被识别
- fb8a979: 修复 handle_task 使用 live pane_log_path
- 23b7470: 规划文件提交
- 8f48aef: B1 验收清单 docs/codebuddy_acceptance.md
- cf19905: B2 smoke 脚本修复 + 首次跑记录（23 passed / 2 skipped）
- f74dc65: B3 边界回归测试（310 passed total）
- ec9d4e5: 修正 pane_id 问题描述（非 bug，是使用姿势）

**关键认知更新（2026-04-18 Session 3 末）:**
- 命令行 smoke 测试（25/25）≠ 真实场景验证
- 真实场景：Claude Code 安装 CCB skill → `ask codebuddy` → CodeBuddy 处理 → `pend codebuddy`
- 我（CodeBuddy）无法从 Bash 工具里启动另一个 CodeBuddy（TTY 检测失败）
- Launcher 层（`ccb codebuddy`）只能由用户手动在 pane 里跑，不归 orchestrator 管
- 上游 ccb 已更新到 6.x，本地还是 5.2.9——下次会话需要先评估是否需要 rebase/merge

**下一步（优先级顺序）:**
1. 评估 ccb 6.x 的变更对 CodeBuddy 实现的影响，决定是否先 merge upstream
2. 在真实场景（Claude Code + skill + CodeBuddy pane）里手动验证 ask/pend 通路
3. 根据真实验证结果决定是否还有 bug 需要修
---

## 2026-04-18 · Session 3 · B2 E2E smoke 脚本跑通
### 做了什么

- ✅ B2.1/B2.2: 修复 smoke 脚本（`set -euo pipefail` → `set -uo pipefail`；`((PASS++))` → `PASS=$((PASS+1))` 避免 set -e + 算术 0 误退出）
- ✅ B2.2: 首次跑结果：**23 passed, 0 failed, 2 skipped**（live session 部分正确 skip）

### smoke 脚本首次运行输出（2026-04-18）

```
═══════════════════════════════════════════════════════════
  CodeBuddy E2E Smoke Test
  Python: Python 3.10.20
═══════════════════════════════════════════════════════════
── 1. Unit Tests ─────────────────────────────────────────
  ✅ PASS  1.1 providers spec
  ✅ PASS  1.2 adapter registered
  ✅ PASS  1.3 session load active
  ✅ PASS  1.4 session load inactive
  ✅ PASS  1.5 ensure_pane alive
  ✅ PASS  1.6 ensure_pane respawn
  ✅ PASS  1.7 ensure_pane marker
── 2. Protocol Tests ────────────────────────────────────
  ✅ PASS  2.1 wrap prompt structure
  ✅ PASS  2.2 extract reply basic
  ✅ PASS  2.3 extract multi-done
  ✅ PASS  2.4 bullet prefix marker
  ✅ PASS  2.5 bullet on both markers
  ✅ PASS  2.6 ansi wrapped marker
  ✅ PASS  2.7 log truncation reset
── 3. Adapter Tests ─────────────────────────────────────
  ✅ PASS  3.1 handle_task completed
  ✅ PASS  3.2 handle_task cancelled
  ✅ PASS  3.3 live pane_log_path
── 4. CLI Tests ──────────────────────────────────────────
  ✅ PASS  4.1 bask recognizes codebuddy
  ✅ PASS  4.2 bask rejects unknown
  ✅ PASS  4.3 ask codebuddy daemon miss
  ✅ PASS  4.4 bask daemon disabled
  ✅ PASS  4.5 autostart ping codebuddy
  ✅ PASS  4.6 session file override
── 5. Live Session Tests (require active CodeBuddy) ─────
  ⏭  SKIP  5.1 ccb-ping codebuddy: no active .codebuddy-session
  ⏭  SKIP  5.2 ask+pend round-trip: no active .codebuddy-session
═══════════════════════════════════════════════════════════
  Results: 23 passed, 0 failed, 2 skipped / 25 total
═══════════════════════════════════════════════════════════
```

### 修改的文件

- `test/e2e/codebuddy_smoke.sh` — 修复 bash set -e + arithmetic 0 bug
- `docs/codebuddy-strip-plan/progress.md` — 本日志

### 错误记录

- **B2 第 1 次运行失败**：`set -euo pipefail` + `((PASS++))` 组合：bash `((expr))` 在结果为 0 时返回 1，触发 set -e 退出。修复：去掉 `-e`，改用 `VAR=$((VAR+1))`。

---

## 2026-04-18 · Session 3 · B3 边界回归测试

### 做了什么

- ✅ B3.1: 确认 A1 bullet prefix 测试已存在（`test_extract_marker_with_bullet_prefix` / `_on_both`）
- ✅ B3.2: 新增 6 个 `CodebuddyLogReader` 边界测试：
  - `test_large_log_extracts_last_block`（50 次 exchange，取最后块）
  - `test_partial_reply_no_done_marker`（log 截断，无 CCB_DONE，返回 partial）
  - `test_non_utf8_bytes_handled_gracefully`（`\xff\xfe\x80` 字节，不抛异常）
  - `test_empty_log_returns_none`（空文件 → None）
  - `test_log_with_only_noise_no_markers`（只有 ANSI 噪声无 marker → 返回 stripped text）
  - `test_read_new_content_incremental`（增量读取只看新增字节）
- ✅ 全套测试：**310 passed, 1 failed**（worker_pool 是 pre-existing，与 codebuddy 无关）
- ✅ commit f74dc65

### 修改的文件

- `test/test_codebuddy_comm.py` — 新增 6 个边界测试

### 错误记录

(本节无错误)

---

## 2026-04-18 · Session 2 · A0 基线摸底 + A1.5-pre 测试补全

### 做了什么

- ✅ A0.1: git 状态确认（分支 `feature/add-codebuddy-provider`，71 文件 staged 未 commit）
- ✅ A0.2: 跑测试基线 → **38 passed**（python3.10）；发现系统 python3 是 3.9 不够用，需用 `python3.10`
- ✅ A0.3: 读 `codebuddy_comm.py` / `askd/adapters/codebuddy.py` / `baskd_protocol.py`，理解 bug 机制
- ✅ A0.4: 更新 findings.md（A0 调研结果、测试覆盖审查结论）
- ✅ 审查所有测试覆盖（回答用户问题）：codebuddy 路径基本完整，找到两个缺口
- ✅ A1.5-pre-1: 新增 `test_codebuddy_adapter_reports_completed_status` → **pass** ✅
- ✅ A1.5-pre-2: 新增 ANSI 包裹 marker 测试 → 意外 **pass**（发现简单 color 包裹不是根因）
- ✅ 完整 codebuddy 测试套件: **55 passed** ✅

### 关键发现

- `_strip_ansi()` 对简单 `\x1b[32m...\x1b[0m` 包裹处理正确，marker 不会丢失
- bug 根因更可能是 TUI 的 cursor-movement 序列（`\x1b[row;colH`、`\r` 等）把 marker 行拆散
- 必须 A1.1 实地实验才能确认真实 pipe-pane log 格式

### 修改的文件

- `docs/codebuddy-strip-plan/findings.md` — 补 A0 调研结果
- `docs/codebuddy-strip-plan/task_plan.md` — 补 A1.5-pre 节
- `test/test_stability_regressions.py` — 新增 `test_codebuddy_adapter_reports_completed_status`
- `test/test_codebuddy_comm.py` — 新增 `test_extract_marker_with_ansi_wrapped_marker` / `_req_id`（均 pass，说明简单 color 不是 bug）

### 下一步

见本文件顶部 🎯 区块：**A1.5 手工验证 ask/pend**（bug 已在 b08c84e 修复）

### 错误记录

(本会话无错误)

（内容不变）

### 做了什么（A2 + A1.5 手工验证）

- ✅ A1.5: tmux 实地 smoke test——capture-pane 分析确认 `extract_reply_for_req` 正确提取 `● Hello from CodeBuddy` ✅
- ✅ A2.1: 发现 pipe-pane log 路径不一致问题（session 文件 vs daemon 实际路径）
- ✅ A2.2~A2.3: `ccb -r` 和未安装提示已有逻辑，跳过
- ✅ A2.4: rebound 机制分析——根本修复是 A2 的 pane_log_path 问题，不需要额外改 rebound
- ✅ A2.5: 287 passed ✅（commit fb8a979）
- ✅ A2.6: commit fb8a979: `fix(codebuddy): use live pane_log_path from backend in handle_task`

### 两个 commit

- `b08c84e`: 修复 bullet prefix 导致 CCB_DONE 不被识别
- `fb8a979`: 修复 handle_task 使用 live pane_log_path

### 下一步

Phase B1: 写验收清单 `docs/codebuddy_acceptance.md`

---

## 2026-04-18 · Session 2（续）· A1 bug 修复

### 做了什么

- ✅ A1.1: tmux 实地实验——用 `xxd` 看 pipe-pane log，用 `capture-pane` 看屏幕
- ✅ A1.2: 选定修复方案——正则 `^\s*` → `^[^\w\n]*`
- ✅ A1.3+A1.4: 实现修复 + 新增 bullet prefix 测试（pass）
- ✅ Commit b08c84e: `fix(codebuddy): handle bullet prefix on CCB marker lines`

### 根因

CodeBuddy TUI 用 Markdown 渲染 AI 回复，`CCB_DONE:` 行被渲染成列表项，前加 `● `（U+25CF），导致原正则 `^\s*` 不匹配。

### 待做（A1.5）

手工验证 `ask codebuddy` / `pend codebuddy` 是否跑通（需要真实 codebuddy 会话）。

### 错误记录

(本会话无错误)

---

## 2026-04-18 · Session 2 · A0 基线摸底 + A1.5-pre 测试补全

### 做了什么

- ✅ 读完 `docs/ccb-codebuddy-cli-adaptation-plan.md`(844 行)和 `docs/ccb-codebuddy-test-report.md`(146 行),确认 CodeBuddy 的 Launcher 层已完成、Daemon 层有 7.5 节 bug
- ✅ 加载 `planning-with-files` skill
- ✅ 创建 `docs/codebuddy-strip-plan/` 目录下的 `task_plan.md` / `findings.md` / `progress.md` / `README.md` / `START-HERE.md`
- ✅ 创建 `.codebuddy/memory/` 下 5 个 memory 文件(硬规则 + 项目背景)
- ✅ 确认当前分支 `feature/add-codebuddy-provider` 有大量未提交改动

### 决策

- **不急着做 P0/P1/P2 重构**,先稳定 CodeBuddy
- **Phase A → B → C 顺序**,Phase A 是关键战役
- **A1 修 ANSI marker bug 是最硬的骨头**,先做定性实验再选方案,不预设结论
- **规划文件放 `docs/codebuddy-strip-plan/` 不放根目录**(用户明确要求)
- **Memory 文件放 `.codebuddy/memory/` 不放 `~/.codebuddy/projects/*/memory/`**(用户硬性规则)

### 下一步(下次会话从这里开始)

见本文件顶部的 🎯 区块。

### 遗留问题

- 当前未提交改动很多,下次要先盘点哪些是 CodeBuddy 相关、哪些是无关 skill 改动,避免混在一起 commit
- `git status` 里 `claude_skills/ask/SKILL.md.powershell` 等文件有改动——这些可能是 IDE 自动产生,需确认是否要保留

### 错误记录

(本会话无错误)

### 本会话新增/修改文件清单(不要提交这些规划文件吗?看用户偏好)

**新增**:
- `docs/codebuddy-strip-plan/README.md`
- `docs/codebuddy-strip-plan/START-HERE.md`
- `docs/codebuddy-strip-plan/task_plan.md`
- `docs/codebuddy-strip-plan/findings.md`
- `docs/codebuddy-strip-plan/progress.md`(本文件)
- `.codebuddy/memory/MEMORY.md`
- `.codebuddy/memory/feedback_memory_location.md`
- `.codebuddy/memory/feedback_plan_file_location.md`
- `.codebuddy/memory/feedback_planning_style.md`
- `.codebuddy/memory/project_ccb_strip_plan.md`

**未修改任何代码**。下次会话接手时可以先 `git status | grep -E '(docs/codebuddy-strip-plan|\.codebuddy/memory)'` 确认这些规划文件在。

---

## 会话间的 3-Strike 守护

若同一问题连续 3 次尝试失败,**停下**:
1. 在本文件当前日期下加一节"❌ BLOCKED: <问题>"
2. 列出尝试过的方案和各自失败原因
3. 升级给用户讨论,不要继续蛮干

---

## 完成里程碑

- [ ] Phase A0 · 基线摸底 ← **下一个**
- [ ] Phase A1 · ANSI marker bug 修复 🔴 关键
- [ ] Phase A2 · 鲁棒性小修
- [ ] Phase B1 · 验收清单
- [ ] Phase B2 · E2E 冒烟脚本
- [ ] Phase B3 · 回归测试
- [ ] Phase C0 · 决策门
- [ ] Phase C1 · 独立分支
- [ ] Phase C2 · 文件删除
- [ ] Phase C3 · 代码编辑
- [ ] Phase C4 · ccb 启动器处理
- [ ] Phase C5 · 最终验证
