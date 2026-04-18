# codebuddy-strip-plan

CCB → CodeBuddy-only 改造的**工作规划文件**(活文档,会持续更新)。

## 🚀 新 agent / 新会话接手?

**先读 [`START-HERE.md`](START-HERE.md)**——这是专为入门设计的入口文档,读完即可开始工作。

## 文件说明

| 文件 | 作用 | 更新频率 |
|---|---|---|
| [`START-HERE.md`](START-HERE.md) | **入口说明**,新会话第一份读 | 极少 |
| [`task_plan.md`](task_plan.md) | 三阶段总计划,所有 step 带 checkbox | 里程碑节点 |
| [`findings.md`](findings.md) | 调研事实汇总:CodeBuddy 完成度、核心 bug、关键文件清单 | 发现新事实时 |
| [`progress.md`](progress.md) | 每次工作会话流水、错误记录、恢复清单 | **每次会话必更新** |

## 这是什么

计划把 CCB 仓库**只保留 CodeBuddy 这一个 provider**,删除其他 7 个 provider(claude / codex / gemini / opencode / droid / copilot / qwen)。

**不立刻删**——因为 CodeBuddy 本身还有未修复 bug(`ask/pend` 响应捕获问题,详见 `findings.md`)。先稳定 → 再验收 → 最后剥离。

## 与相邻文档的关系

- `../ccb-codebuddy-cli-adaptation-plan.md` — **Launcher 层**适配方案,已完成
- `../ccb-codebuddy-test-report.md` — 当前验证结果,记录已知限制
- 本目录 — **全局改造规划**,承接前两者的状态,推进到"Daemon 层修复 → 验收 → 剥离"

## 使用方式

**开始工作前**:先读 `task_plan.md` 定位当前阶段,再扫 `progress.md` 看上次遗留什么。

**工作中**:有新发现写 `findings.md`,有错误或里程碑写 `progress.md`。

**`/clear` 或换新会话后**:按 `progress.md` 底部"恢复清单"重新进入状态。
