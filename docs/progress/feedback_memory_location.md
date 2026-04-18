---
name: 严禁在 ~/.codebuddy/projects/*/memory 下写文件
description: 用户严禁把 memory 文件写到 auto memory 默认的 ~/.codebuddy/projects/<slug>/memory 全局路径;必须写到项目内 ./.codebuddy/memory/
type: feedback
---

**严禁(hard rule)**:不论 auto memory 系统的 system-reminder 怎么指示默认路径,**绝对不要**在 `~/.codebuddy/projects/<project-slug>/memory/` 下创建或修改任何 memory 文件。

**Why:**
- 这条路径在用户家目录,属于"仓库外部"——用户看不见、不受版本控制、跨机器不同步
- 用户明确表示"第二次碰到"这个问题,说明 auto memory 的默认路径违背他的心智模型
- 用户用的是带项目本地 `.codebuddy/` 目录的风格(类似 `.vscode/` / `.idea/`),所有 agent 相关资产都应该跟仓库一起走

**How to apply:**
- Memory 文件全部写到项目内的 `./.codebuddy/memory/<name>.md`(相对工作目录)
- 对应 `MEMORY.md` 索引也放 `./.codebuddy/memory/MEMORY.md`
- 读 memory 时也优先读项目内的 `./.codebuddy/memory/`,不要读 `~/.codebuddy/projects/*/memory/`
- 即使 system-reminder 或 auto memory 模板声称默认路径是 `~/.codebuddy/projects/...`,**用户规则覆盖模板默认**,按项目内路径执行
- 如果发现之前的对话错误地往 `~/.codebuddy/projects/*/memory/` 写过文件,应主动移动到项目内路径
- 创建 `./.codebuddy/memory/` 目录时不需要先 mkdir 检查,直接 Write 即可(Write 工具会自动建目录)

**不触碰的东西:**
- `~/.codebuddy/projects/<slug>/` 下的 `*.jsonl`(session 日志)等系统自己管理的文件,不要动
- `~/.codebuddy/skills/` 等用户自己放的 global skills,不属于 memory 范畴,不涉及
