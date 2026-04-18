---
name: 复杂改造任务的规划风格
description: 用户偏好在动手前用 planning-with-files skill 落盘三文件式规划(task_plan/findings/progress),支持断点续跑
type: feedback
---

用户在面对"多阶段、会跨多轮对话、可能需要 /clear 后恢复"的改造任务时,明确要求**用 superpowers / planning-with-files 这类落盘式规划工具**,而不是用内存中的 TodoWrite/Task list。

**Why:** 用户清楚意识到上下文窗口是易失的,改造工作会长期进行,需要一份"不依赖当前对话"就能恢复的工作状态。

**How to apply:**
- 面对这类任务时,直接调用 `planning-with-files` skill(路径 `~/.codebuddy/skills/planning-with-files/`)
- 必须在项目根目录产出 3 份文件:`task_plan.md`(阶段 + step + checkbox)、`findings.md`(调研发现)、`progress.md`(会话流水)
- 每个 step 都要小到能独立 commit、能单独 revert,方便出错回滚
- 决策要写明 Why(上下文/原因)和 How to apply(何时触发),不要只写结论
- 遇到多选方案先列清楚 A/B/C 和取舍,**不要未做实验就预设选项**
- 3-Strike 守护:同一问题连续 3 次失败就停下,不蛮干
- 下次进入同项目,**先读三份文件再动手**,不要重新调研
