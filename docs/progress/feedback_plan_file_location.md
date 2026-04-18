---
name: 规划文件放项目子目录,不放根目录
description: 用户明确要求规划文件不要放仓库根目录,要放到项目内子目录(例如 docs/<topic>-plan/)方便 review
type: feedback
---

创建 planning-with-files 式的规划文件(task_plan.md / findings.md / progress.md)时,**不要直接放在仓库根目录**。

**Why:** 用户要 review 这些文件时,根目录混杂大量代码/配置/其他文件,很难单独审阅;尤其当仓库已经有大量未提交改动时(像 ccb 这种),根目录新增三个 md 文件会淹没在 `git status` 输出里。用户原话:"不要往根目录的下存,存到项目内,我 review 都没法 review"。

**How to apply:**
- 规划文件默认放 `docs/<topic>-plan/` 子目录(例如 `docs/codebuddy-strip-plan/`)
- 目录内同时加一个 `README.md` 说明该目录用途和三个文件的分工
- 每个规划文件里引用兄弟文件时用完整路径 `docs/<topic>-plan/xxx.md`,方便断点恢复后 LLM 能定位
- planning-with-files skill 模板里"创建在项目根目录"的默认行为,对此用户不适用——用户要的是项目内独立归档
- 加好后在 memory 里更新路径引用(比如 `project_*_plan.md` 里的"关键文件"列表)
