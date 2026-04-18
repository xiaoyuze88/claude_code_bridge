# CCB → CodeBuddy-only 改造总计划

**Goal:** 让 CCB 在 CodeBuddy provider 上达到"生产可用"状态,然后把其他 provider 剥离干净,仓库专注服务 CodeBuddy 这一个 provider(因为它已能同时接入国产+外部多模型,对内部场景而言足够)。

**Owner:** xyz
**Start Date:** 2026-04-18
**Branch:** `feature/add-codebuddy-provider`(已存在,有未提交改动)

---

## 核心原则(不要动摇)

1. **先让 CodeBuddy 验收通过,再删其他 provider**——现在半成品状态下剥离参照物 = 自找麻烦
2. **不做投机性重构**——在 CodeBuddy 稳定之前,不做 P0/P1/P2 架构级改造(adapter 自动发现、ProviderSpec 升级、双轨基类等)
3. **每一步可独立 commit、可回滚**——以 CodeBuddy 稳定性为准绳,失败了就退回上一个 green 状态
4. **不做不必要的扩展**——每一步只做"必要 + 足够"的工作

---

## 三阶段全景

| 阶段 | 目标 | 进入条件 | 验收标准 |
|---|---|---|---|
| **Phase A: 稳定 CodeBuddy** | 让所有 CodeBuddy 路径可靠 | 现在 | `ask/pend/ccb -r/ccb-ping/多 provider 共存` 全部 ✅ |
| **Phase B: 充实验收矩阵** | 有完整测试和文档保护 | Phase A ✅ | E2E 冒烟脚本 + 验收文档 + 测试覆盖核心路径 |
| **Phase C: 剥离其他 provider** | 仓库瘦身 60% | Phase B ✅ | 其他 provider 代码全部删除,CodeBuddy 单 provider 仍然工作 |

**Phase A 比 B/C 重要十倍。** 如果 Phase A 卡住,就一直待在 A,不要向前。

---

## Phase A: 稳定 CodeBuddy(核心战役)

### A0 · 基线 · 摸清当前 CodeBuddy 实际能跑到什么地步

**Status:** ✅ done (2026-04-18 Session 2)
**Files:** N/A(只读调查)

- [x] Step A0.1:收集当前分支所有未提交改动的上下文
  - `git diff --stat` 看影响面
  - `git log --oneline -20` 看最近的 codebuddy 相关 commit
  - 记录到 `findings.md` 的"当前改动现状"一节
- [x] Step A0.2:在干净的 tmux 环境里跑 smoke test(对照 `docs/ccb-codebuddy-test-report.md` 第二节)
  - `ccb -a codebuddy` — 应该 ✅
  - `ccb codebuddy` — 应该 ✅
  - `ccb codex codebuddy` — 应该 ✅
  - `ccb -r codebuddy` — 应该 ✅
  - `ccb-ping codebuddy` — 应该 ✅
  - `ask codebuddy "hello"` — **预期 ⚠️(ANSI marker 问题)**
  - `pend codebuddy` — **预期 ⚠️**
  - 把实际结果逐项记录到 `findings.md`,和文档对不对得上
- [x] Step A0.3:读一遍 `lib/codebuddy_comm.py` 的 `_strip_ansi()` 和读取回路(codebuddy_comm.py:45, 126, 139, 194, 248),彻底理解 bug 机制
- [x] Step A0.4:更新 `findings.md` 写清楚"A0 结束时我确信的事实 vs 仍不确定的事实"

**Exit Criteria:** 清楚知道当前跑通哪些、卡在哪,且 bug 复现路径明确。

---

### A1 · 关键 Bug · 修复 ask/pend 无法捕获响应(7.5 节的那个)

**Status:** ⏳ pending
**Risk:** 🔴 高——这是 Phase A 最硬的一块
**Files:** 主要 `lib/codebuddy_comm.py`,可能涉及 `lib/askd/adapters/codebuddy.py`

问题根因(来自 `docs/ccb-codebuddy-cli-adaptation-plan.md` 7.5 节):
- CCB marker `CCB_REQ_ID` / `CCB_DONE` 在 CodeBuddy 的 TUI 里被渲染成 ANSI 彩色文本
- `CodebuddyLogReader._strip_ansi()` 把所有 ANSI 序列干掉时,连 marker 一起抹了

- [x] Step A1.1:**先做定性实验** — 实地用 xxd 看 pipe-pane log，确认根因是 CodeBuddy TUI Markdown bullet `●` 前缀，非 ANSI 序列问题
- [x] Step A1.2:选定修复方案 — 正则 `^\s*` → `^[^\w\n]*`，覆盖 `●`/`>`/空格等各种前缀
- [x] Step A1.3:**写复现测试** — `test_extract_marker_with_bullet_prefix` / `test_extract_marker_with_bullet_on_both`
- [x] Step A1.4:实现修复，57 passed ✅ — commit b08c84e
- [x] Step A1.5:手工验证 — pipe-pane log 分析确认 CCB_DONE marker 被正确识别 ✅
- [x] Step A1.6:不需要 3-Strike，一次成功
- [x] Step A1.7:Commit b08c84e 已完成代码修复；A1.7 文档更新待做（docs/ 在 .gitignore 里）

**Exit Criteria:** `ask codebuddy` / `pend codebuddy` 可靠返回响应,多次跑不失败。

---

### A1.5-pre · 测试覆盖补全 · 补齐 codebuddy 缺失的 case

**Status:** ✅ done (2026-04-18 Session 2)
**Files:** `test/test_stability_regressions.py`, `test/test_codebuddy_comm.py`

> 2026-04-18 Session 2 审查发现:现有测试套件对 codebuddy 有两处空白,需在 A1 修复之前补齐(补完才能作为 A1 的基线)。

- [x] Step A1.5-pre-1:**`CodebuddyAdapter.handle_task` 正常成功路径缺少 mock 测试**
  - `test_stability_regressions.py` 里只有 `test_codebuddy_adapter_reports_cancelled_status`(cancel 路径)
  - 参照同文件中的 `test_gemini_adapter_reports_cancelled_status` 结构,新增:
    `test_codebuddy_adapter_reports_completed_status` — mock session/backend/reader,让 `wait_for_events` 返回包含 `CCB_DONE` 的 assistant 事件,断言 `result.status == "completed"` 且 `result.done_seen is True`
  - 这个测试**现在应该 pass**——只是补空白,不是 bug 复现
- [x] Step A1.5-pre-2:**ANSI 包裹 marker 的 case** — 意外 pass；简单 color 包裹不是根因，需 A1.1 实地确认真实 log 格式
  - 在 `test/test_codebuddy_comm.py` 新增 `test_extract_marker_with_ansi_wrapped_marker`
  - 内容:log 文件里 marker 行本身被 ANSI 颜色序列包裹,如 `\x1b[32mCCB_DONE: {req_id}\x1b[0m`
  - 断言 `_extract_assistant_blocks` 能正确识别到 marker,reply 非空
  - **这个测试现在必须 fail**——A1.1 实验后再确认实际 ANSI 形态,如与预期不符则更新 fixture
- [x] Step A1.5-pre-3:跑测试确认基线状态 → 55 passed ✅
  - `python3.10 -m pytest test/test_stability_regressions.py::test_codebuddy_adapter_reports_completed_status -v` → 应该 pass
  - `python3.10 -m pytest test/test_codebuddy_comm.py::test_extract_marker_with_ansi_wrapped_marker -v` → 应该 fail
  - 把结果记到 `progress.md`

**Exit Criteria:** pre-1 测试 pass,pre-2 测试 fail(这是 A1 的起点)。

---

### A2 · 鲁棒性 · 补齐已知的小坑

**Status:** ⏳ pending
**Files:** 取决于 A0.2 暴露的问题

- [ ] Step A2.1:列出 A0.2 里所有 ⚠️ 或 ❌ 的条目,逐项诊断
- [ ] Step A2.2:`ccb -r codebuddy` resume 如果不精确恢复上次 CodeBuddy session,考虑是否改用 `-r <session-id>`(参考 `docs/ccb-codebuddy-cli-adaptation-plan.md` 7.2 节)
  - **仅在实际有用户痛点时做**,否则跳过
- [ ] Step A2.3:CodeBuddy CLI 未安装时给明确提示(参考 7.4 节)
  - 检查 `_build_codebuddy_start_cmd()` 是否已经有这个逻辑
  - 没有就补
- [ ] Step A2.4:pane-log 延迟的 grace 机制(参考 7.3 节)
  - 确认 `CodebuddyAdapter.handle_task()` 的 anchor grace + rebound 逻辑在 A1 修复后仍然工作
  - **新增(来自 A1.5 手工验证)**:daemon 的 `ensure_pane_log` 与已有 pipe-pane 冲突时 log 为空——确认 rebound 机制能兜底
- [ ] Step A2.5:跑完整测试套件 `pytest test/ -v --tb=short`
  - 所有 codebuddy 相关测试 ✅(A1 修复后已验证 286 passed, 1 known pre-existing failure)
  - 其他测试如果因为 A1 改动出现回归,立即修(不要拖到 B 阶段)
- [ ] Step A2.6:Commit(如有改动)

**Exit Criteria:** Phase A 所有已知小问题都解决或明确记录为"不修"。

---

## Phase B: 充实验收矩阵与 E2E 测试

### B1 · 写验收清单

**Status:** ✅ done (2026-04-18 Session 2, commit 8f48aef)
**Files:** `docs/codebuddy_acceptance.md`

- [x] Step B1.1:基于前面讨论的矩阵,写一份正式的验收清单
  - 维度:启动 / 通信 / Daemon / 长会话 / 异常恢复 / 跨平台
  - 每项标注:验收标准 + 当前状态(✅/⚠️/❌) + 负责人 + 验收日期
- [x] Step B1.2:每一项指向一个具体的复现命令或测试用例
- [x] Step B1.3:Commit:`docs: add codebuddy acceptance checklist`

### B2 · 端到端冒烟测试

**Status:** ✅ done (2026-04-18 Session 3)
**Files:** `test/e2e/codebuddy_smoke.sh`

- [x] Step B2.1:写一个可重复执行的脚本,自动跑 A0.2 清单里的所有命令
  - 不需要 CI 集成,先能在本地一键跑
  - 用文本匹配判断成功(例如 `ccb-ping` 输出包含 "OK")
- [x] Step B2.2:记录第一次跑的输出到 `progress.md` — 23 passed, 0 failed, 2 skipped ✅
- [x] Step B2.3:Commit

### B3 · 增加针对性回归测试

**Status:** ✅ done (2026-04-18 Session 3, commit f74dc65)
**Files:** `test/test_codebuddy_comm.py`

- [x] Step B3.1:A1 引入的修复要有专属回归测试——bullet prefix 测试已有
- [x] Step B3.2:补测试覆盖 `CodebuddyLogReader` 的边界情况(大 log、断流、非 UTF-8 输入等)——6 个新测试
- [x] Step B3.3:Commit f74dc65

**Exit Criteria:** 有文档化的验收清单 + 可重复的 E2E 脚本 + 关键路径有回归测试。之后删代码时,这些是安全网。

---

## Phase C: 剥离其他 provider(只在 Phase B 全绿后启动)

### C0 · 决策门:最后一次确认

**Status:** ⏳ pending

- [ ] Step C0.1:在 `findings.md` 确认以下条件都为真,否则不进入 C:
  - [ ] CodeBuddy 所有验收项 ✅
  - [ ] E2E 冒烟脚本可重复通过 ≥ 3 次
  - [ ] 至少跨两台机器/两种终端验证过
  - [ ] 当前没有正在追踪的 CodeBuddy 生产 bug
- [ ] Step C0.2:**同时考虑替代方案**:保留其他 provider,只做 P0(adapter 自动发现)这种零删除的轻量重构。如果保留派能满足需求,不走 C 阶段。
- [ ] Step C0.3:最终决定记到 `findings.md`

### C1 · 开独立分支,冻结删除工作

**Status:** ⏳ pending

- [ ] Step C1.1:从 Phase B 完成后的 commit 开新分支 `strip-to-codebuddy-only`
- [ ] Step C1.2:在 `progress.md` 里标出这个 commit 作为"剥离前基线",出问题时可 diff

### C2 · 文件删除(低风险,纯删)

**Status:** ⏳ pending
**Files:** 删除 ~60 个文件,约 14000 行

- [ ] Step C2.1:删除非 CodeBuddy 的 `lib/*_comm.py`(7 个)
- [ ] Step C2.2:删除非 bask 的 `lib/*askd_protocol.py` 和 `lib/*askd_session.py`(14 个)
- [ ] Step C2.3:删除非 codebuddy 的 `lib/askd/adapters/*.py`(7 个)
- [ ] Step C2.4:删除非 bask 的 `bin/{c,g,o,l,d,h,q}{ask,ping,pend}`(21 个)
- [ ] Step C2.5:删除非 codebuddy 的测试文件
- [ ] Step C2.6:删除 `mcp/ccb-delegation/`(Droid 专用)
- [ ] Step C2.7:删除非 codebuddy 的 skills 目录(codebuddy_skills 保留,claude_skills 根据使用情况决定)
- [ ] Step C2.8:`python -m compileall lib` 看哪些文件 import 坏了——这是 C3 的工作清单
- [ ] Step C2.9:Commit:`chore: delete non-codebuddy provider files`

### C3 · 代码编辑(高风险,需逐个核查)

**Status:** ⏳ pending
**Files:** 6 个核心文件

- [ ] Step C3.1:`lib/providers.py` 只保留 `BASKD_SPEC` / `BASK_CLIENT_SPEC` 和通用工具函数
- [ ] Step C3.2:`lib/ccb_start_config.py` 把 `DEFAULT_PROVIDERS` / `_ALLOWED_PROVIDERS` 缩成 `["codebuddy"]` / `{"codebuddy"}`
- [ ] Step C3.3:`bin/askd` 删掉非 codebuddy 的 import、`ADAPTER_CLASSES`、`ALL_PROVIDERS`
- [ ] Step C3.4:`bin/ask` 清理 `PROVIDER_DAEMONS` / `CALLER_*` 字典
- [ ] Step C3.5:`bin/pend` / `bin/ccb-ping` 清理 provider 字典
- [ ] Step C3.6:`install.sh` 清理 `SCRIPTS_TO_LINK`,删除非 codebuddy 的 `install_*_skills` 函数
- [ ] Step C3.7:每做完一个文件,`python -m compileall` + `pytest test/test_codebuddy_*` 验证
- [ ] Step C3.8:Commit,单个文件一个 commit,方便出问题 revert

### C4 · ccb 启动器最后处理(最高风险)

**Status:** ⏳ pending
**Files:** `ccb` 主脚本(5000+ 行)

- [ ] Step C4.1:用 `grep -n 'provider == ' ccb` 找出所有分支点
- [ ] Step C4.2:**不要重写,只删分支**。每个 switch 只保留 `if provider == "codebuddy"` + `else raise`
- [ ] Step C4.3:删非 codebuddy 的 `_start_*_tmux` / `_build_*_start_cmd` / `_write_*_session` 方法(7 套)
- [ ] Step C4.4:B2 的 E2E 冒烟 + 完整 pytest 全绿
- [ ] Step C4.5:Commit:`refactor(ccb): strip non-codebuddy dispatch branches`

### C5 · 验证与清理

**Status:** ⏳ pending

- [ ] Step C5.1:B1 验收清单重跑一遍,全绿
- [ ] Step C5.2:`README.md` 改一句"CCB 现已专注 CodeBuddy"(不改项目名,改名风险高)
- [ ] Step C5.3:更新 `CODEBUDDY.md` 去掉其他 provider 的描述
- [ ] Step C5.4:合并到主分支(经用户确认)

**Exit Criteria:** 仓库只剩 CodeBuddy provider,所有测试通过,E2E 冒烟通过。

---

## 全局决策记录

| 日期 | 决策 | 理由 |
|---|---|---|
| 2026-04-18 | 先稳定 CodeBuddy,再剥离其他 provider | 半成品状态下剥离会丢失参照物;`docs/ccb-codebuddy-test-report.md` 已记录 7.5 节 response capture bug 未解决 |
| 2026-04-18 | 不做 P0/P1/P2 架构级重构 | 在 CodeBuddy 稳定之前做重构会混淆 bug 来源;是否做重构推迟到 Phase B 之后再决策 |
| 2026-04-18 | `claude_skills/` 暂不删除 | `ask` skill 可能跨 provider,删除决策推迟到 C5 |

## 错误与障碍记录

| 阶段 | 错误 | 尝试 | 解决 |
|---|---|---|---|
| (空) | | | |

## 文件位置

所有规划文件都在 `docs/codebuddy-strip-plan/` 下:
- `task_plan.md`(本文件)
- `findings.md`
- `progress.md`
- `README.md`

## 会话恢复清单(`/clear` 或重启后读这里)

1. 读 `docs/codebuddy-strip-plan/task_plan.md`(本文件)确定现在在哪一阶段哪一 step
2. 读 `docs/codebuddy-strip-plan/findings.md` 确认到目前为止知道什么
3. 读 `docs/codebuddy-strip-plan/progress.md` 看上次做了什么、有没有残留错误
4. 运行 `git log --oneline -10` 看最近 commit
5. 运行 `git status` 看未提交改动
6. 必要时重跑 B2 E2E 冒烟(如果已完成 Phase B)
