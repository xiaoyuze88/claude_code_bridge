---
name: CCB → CodeBuddy-only 改造计划
description: 用户的终极目标是让 CCB 仓库只服务 CodeBuddy 这一个 provider;当前采用三阶段方案(稳定 → 验收 → 剥离),计划文件在 docs/codebuddy-strip-plan/ 目录下
type: project
---

## 项目目标
CCB 仓库最终只保留 CodeBuddy 这一个 provider。原因:公司内部场景下,CodeBuddy 能同时接入国产 + 外部多模型,适配它一个就够用,其他 provider(claude/codex/gemini/opencode/droid/copilot/qwen)是包袱。

## 核心策略:三阶段,顺序不可颠倒
- **Phase A**(当前):稳定 CodeBuddy。主要硬骨头是 `docs/ccb-codebuddy-cli-adaptation-plan.md` 7.5 节的 ANSI marker 吞并 bug,导致 `ask codebuddy` / `pend codebuddy` 不可用
- **Phase B**:写验收清单、E2E 冒烟脚本、针对性回归测试——给 Phase C 做安全网
- **Phase C**:删 ~60 个非 codebuddy 文件(~14000 行),编辑 6 个共享文件,瘦身 60%

**Why 这个顺序:** 半成品状态下剥离参照物 = 自找麻烦。其他 provider 现在是"对照组"——CodeBuddy 出 bug 时,可以对比结构化组(claude/codex)看"正常的 ask/pend 应该怎样"。删掉之后共享基础设施没有交叉验证来源,维护性骤降。

**How to apply:**
- 进入这个项目工作时,先读 `docs/codebuddy-strip-plan/task_plan.md` 确认当前在哪一阶段/step
- 除非 Phase A/B 都完成,否则不要做 `docs/ccb-codebuddy-cli-adaptation-plan.md` 7.5 节 bug 以外的 refactor/delete 操作
- 明确拒绝以下"投机性好主意":adapter 自动发现、ProviderSpec 统一、双轨基类抽象——等 Phase B 绿后再说

## 关键文件
- `docs/codebuddy-strip-plan/task_plan.md` — 三阶段总计划,所有 step 带 checkbox
- `docs/codebuddy-strip-plan/findings.md` — 调研结果汇总,含核心 bug 机制、关键文件清单
- `docs/codebuddy-strip-plan/progress.md` — 每次会话流水,错误记录,恢复清单
- `docs/codebuddy-strip-plan/README.md` — 目录说明
- `docs/ccb-codebuddy-cli-adaptation-plan.md` — Launcher 层适配方案(已完成)
- `docs/ccb-codebuddy-test-report.md` — 当前测试结果和已知限制

## 规划文件的位置约定(重要)
**不要放在仓库根目录**——用户明确要求放到项目子目录便于 review(`docs/codebuddy-strip-plan/`)。根目录有大量未提交改动时,根目录再加新文件会淹没在 git status 里不好 review。

## 当前状态(2026-04-18)
- 分支 `feature/add-codebuddy-provider`,有大量未提交改动
- Phase A0 还未开始(基线摸底)
- Launcher 层已完整;Daemon 层因 7.5 节 bug 不完整
