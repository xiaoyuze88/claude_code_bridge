# CodeBuddy CLI 使用指南

> 整合自官方文档：[无头模式](https://www.codebuddy.ai/docs/zh/cli/headless) · [CLI 参考](https://www.codebuddy.ai/docs/zh/cli/cli-reference)

---

## 目录

- [1. 命令一览](#1-命令一览)
- [2. 核心参数详解](#2-核心参数详解)
- [3. 无头模式（Headless Mode）](#3-无头模式headless-mode)
- [4. 输出格式](#4-输出格式)
- [5. 输入格式](#5-输入格式)
- [6. 系统提示词配置](#6-系统提示词配置)
- [7. 自定义子代理（--agents）](#7-自定义子代理--agents)
- [8. 沙箱模式（BETA）](#8-沙箱模式beta)
- [9. 后台与会话管理](#9-后台与会话管理)
- [10. 实战集成示例](#10-实战集成示例)
- [11. 最佳实践](#11-最佳实践)

---

## 1. 命令一览

| 命令 | 说明 | 示例 |
|------|------|------|
| `codebuddy` | 启动交互式 REPL | `codebuddy` |
| `codebuddy "查询"` | 带初始提示词启动 REPL | `codebuddy "解释这个项目"` |
| `codebuddy -p "查询"` | 非交互模式：查询后退出 | `codebuddy -p "解释这个函数"` |
| `cat 文件 \| codebuddy -p "查询"` | 管道输入处理 | `cat logs.txt \| codebuddy -p "分析日志"` |
| `codebuddy -c` | 继续最近的对话 | `codebuddy -c` |
| `codebuddy -c -p "查询"` | 非交互模式继续对话 | `codebuddy -c -p "检查类型错误"` |
| `codebuddy -r "<session-id>" "查询"` | 按 ID 恢复会话 | `codebuddy -r "abc123" "完成这个 MR"` |
| `codebuddy update` | 更新到最新版本 | `codebuddy update` |
| `codebuddy mcp` | 配置 MCP 服务器 | 参见 MCP 文档 |
| `codebuddy daemon start` | 启动守护进程 | `codebuddy daemon start --port 8080` |
| `codebuddy daemon stop` | 停止守护进程 | `codebuddy daemon stop` |
| `codebuddy daemon status` | 查看守护进程状态 | `codebuddy daemon status` |
| `codebuddy daemon restart` | 重启守护进程 | `codebuddy daemon restart` |
| `codebuddy ps` | 列出活跃 Worker 进程 | `codebuddy ps` |
| `codebuddy logs <pid\|name>` | 查看 Worker 日志 | `codebuddy logs feature-x` |
| `codebuddy attach <pid\|name>` | 附加到后台 Worker | `codebuddy attach feature-x` |
| `codebuddy kill <pid\|name>` | 终止 Worker 进程 | `codebuddy kill feature-x` |

> 💡 `codebuddy` 可简写为 `cbc`。

---

## 2. 核心参数详解

### 2.1 基础参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `--print`, `-p` | 非交互模式，打印响应后退出 | `codebuddy -p "查询"` |
| `--output-format` | 输出格式：`text` / `json` / `stream-json` | `codebuddy -p --output-format json` |
| `--input-format` | 输入格式：`text` / `stream-json` | `codebuddy -p --input-format stream-json` |
| `--resume`, `-r` | 通过会话 ID 恢复对话 | `codebuddy --resume abc123` |
| `--continue`, `-c` | 继续最近的对话 | `codebuddy --continue` |
| `--verbose` | 启用详细日志 | `codebuddy --verbose` |
| `--model` | 设置模型（别名或全名） | `codebuddy --model gpt-5` |
| `--max-turns` | 限制非交互模式轮次数 | `codebuddy -p --max-turns 3 "查询"` |

### 2.2 权限与工具

| 参数 | 说明 | 示例 |
|------|------|------|
| `-y` / `--dangerously-skip-permissions` | 跳过权限提示（⚠️ 仅限受信环境） | `codebuddy -y` |
| `--permission-mode` | 权限模式：`default` / `acceptEdits` / `plan` / `bypassPermissions` | `codebuddy --permission-mode plan` |
| `--allowedTools` | 允许的工具列表（空格/逗号分隔） | `codebuddy --allowedTools "Bash,Read"` |
| `--disallowedTools` | 禁止的工具列表 | `codebuddy --disallowedTools "Bash(git push:*)"` |
| `--tools` | 限制可用内置工具集（白名单） | `codebuddy --tools "Bash,Read,Edit"` |

> ⚠️ **关键提示**：非交互模式（`-p`）下，涉及文件读写、命令执行、网络请求等操作**必须**加 `-y`，否则操作会被阻止。

### 2.3 提示词与设置

| 参数 | 说明 | 示例 |
|------|------|------|
| `--system-prompt` | 替换整个系统提示词 | `codebuddy --system-prompt "你是 Python 专家"` |
| `--system-prompt-file` | 从文件加载系统提示词（仅 `-p` 模式） | `codebuddy -p --system-prompt-file ./prompt.txt` |
| `--append-system-prompt` | 追加到默认提示词末尾 | `codebuddy --append-system-prompt "始终用 TypeScript"` |
| `--settings` | 从 JSON 文件或字符串加载设置 | `codebuddy --settings '{"model":"gpt-5"}'` |
| `--setting-sources` | 设置源：`user` / `project` / `local` | `codebuddy --setting-sources project,local` |
| `--mcp-config` | 从 JSON 文件加载 MCP 服务器配置 | `codebuddy --mcp-config servers.json` |
| `--json-schema` | JSON Schema 验证结构化输出 | 配合 `--output-format json` 使用 |

### 2.4 运行环境

| 参数 | 说明 | 示例 |
|------|------|------|
| `--add-dir` | 添加额外工作目录 | `codebuddy --add-dir ../apps ../lib` |
| `--agents` | 动态定义子代理（JSON） | 见 [第 7 节](#7-自定义子代理--agents) |
| `--ide` | 启动时自动连接 IDE | `codebuddy --ide` |
| `--sandbox` | 在沙箱中运行 | 见 [第 8 节](#8-沙箱模式beta) |
| `--worktree [name]` | 在独立 git worktree 中运行 | `codebuddy --worktree my-feature` |
| `--tmux` | 在 tmux 会话中运行（配合 `--worktree`） | `codebuddy --worktree --tmux` |
| `--plugin-dir` | 从本地目录加载插件 | `codebuddy --plugin-dir ./my-plugin` |
| `--bg` | 后台运行（detached 模式） | `codebuddy --bg "实现登录页面"` |
| `--name` | 后台会话名称（配合 `--bg`） | `codebuddy --bg --name feature-x "实现功能"` |
| `--serve` | 启动 HTTP 服务（Web UI / REST API / ACP） | `codebuddy --serve --port 8080` |
| `--debug` | 启用调试模式 | `codebuddy --debug` |
| `--text-to-image-model` | 文生图模型 ID | `codebuddy --text-to-image-model model-id` |
| `--image-to-image-model` | 图生图模型 ID | `codebuddy --image-to-image-model model-id` |

---

## 3. 无头模式（Headless Mode）

无头模式允许通过脚本和自动化工具以编程方式运行 CodeBuddy，无需交互式 UI。适用于 CI/CD 管道、自动化脚本和 Agent 集成。

### 3.1 基本用法

```bash
codebuddy -p "暂存我的更改并编写提交" \
  --allowedTools "Bash,Read" \
  --permission-mode acceptEdits
```

### 3.2 多轮对话

```bash
# 继续最近的对话
codebuddy --continue "现在重构以提高性能"

# 通过会话 ID 恢复特定对话
codebuddy --resume 550e8400-e29b-41d4-a716-446655440000 "更新测试"

# 非交互模式恢复
codebuddy --resume 550e8400-e29b-41d4-a716-446655440000 "修复 linting 问题" -p
```

### 3.3 定时任务支持

无头模式支持定时任务能力，可在脚本、SDK 或服务端集成场景中使用以下工具：

| 工具 | 说明 |
|------|------|
| `CronCreate` | 创建定时任务 |
| `CronList` | 查看定时任务列表 |
| `CronDelete` | 取消定时任务 |

---

## 4. 输出格式

### 4.1 文本输出（默认）

```bash
codebuddy -p "解释文件 src/components/Header.tsx"
# 输出：这是一个 React 组件，显示...
```

### 4.2 JSON 输出

返回包含元数据的结构化数据：

```bash
codebuddy -p "数据层是如何工作的?" --output-format json
```

### 4.3 流式 JSON 输出

逐条流式传输消息，适用于实时处理：

```bash
codebuddy -p "构建一个应用程序" --output-format stream-json
```

消息流结构：
1. `init` 系统消息（开始）
2. 用户/助手消息列表（交互过程）
3. `result` 系统消息（结束，含统计信息）

### 4.4 结构化 JSON 输出

使用 `--json-schema` 定义输出 schema，结果在 `structured_output` 字段中：

```bash
codebuddy -p "提取 auth.py 中的主要函数名称" \
  --output-format json \
  --json-schema '{"type":"object","properties":{"functions":{"type":"array","items":{"type":"string"}}},"required":["functions"]}'
```

### 4.5 用 jq 解析输出

```bash
# 提取文本结果
codebuddy -p "总结这个项目" --output-format json | jq -r '.result'

# 提取结构化输出
codebuddy -p "提取 auth.py 中的函数名称" \
  --output-format json \
  --json-schema '{"type":"object","properties":{"functions":{"type":"array","items":{"type":"string"}}},"required":["functions"]}' \
  | jq '.structured_output'
```

---

## 5. 输入格式

### 5.1 文本输入（默认）

```bash
# 直接参数
codebuddy -p "解释这段代码"

# 从 stdin
echo "解释这段代码" | codebuddy -p
```

### 5.2 流式 JSON 输入

通过 stdin 以 [JSONL](https://jsonlines.org/) 格式发送消息，支持多轮对话而无需重启进程。

**基本文本消息：**

```bash
echo '{"type":"user","message":{"role":"user","content":[{"type":"text","text":"解释这段代码"}]}}' | \
  codebuddy -p --output-format=stream-json --input-format=stream-json --verbose
```

**带图片的消息：**

```bash
echo '{"type":"user","message":{"role":"user","content":[{"type":"text","text":"参考以下图片的文案"},{"type":"image","source":{"type":"base64","media_type":"image/png","data":"原始base64（不含协议前缀）"}}]}}' \
  | codebuddy -p --input-format stream-json --output-format stream-json
```

**多轮对话：**

```bash
printf '%s\n' \
  '{"type":"user","message":{"role":"user","content":[{"type":"text","text":"第一问"}]}}' \
  '{"type":"user","message":{"role":"user","content":[{"type":"text","text":"第二问"}]}}' \
  | codebuddy -p --input-format stream-json --output-format stream-json --verbose
```

---

## 6. 系统提示词配置

| 参数 | 行为 | 适用模式 | 使用场景 |
|------|------|----------|----------|
| `--system-prompt` | 替换整个默认提示词 | 交互 + 打印 | 完全控制行为 |
| `--system-prompt-file` | 从文件替换 | 仅打印 | 可重现、可版本控制 |
| `--append-system-prompt` | 追加到默认提示词末尾 | 交互 + 打印 | 添加指令同时保留默认行为 |

```bash
# 完全控制
codebuddy --system-prompt "你是只编写带类型注解代码的 Python 专家"

# 从文件加载
codebuddy -p --system-prompt-file ./prompts/code-review.txt "审查这个 MR"

# 追加指令（✅ 推荐大多数场景使用）
codebuddy --append-system-prompt "始终使用 TypeScript 并包含 JSDoc 注释"
```

> ⚠️ `--system-prompt` 和 `--system-prompt-file` **互斥**，不能同时使用。
>
> 💡 **推荐**：大多数场景用 `--append-system-prompt`，在添加自定义需求的同时保留内置功能。

---

## 7. 自定义子代理（--agents）

`--agents` 接受 JSON 对象，定义一个或多个自定义子代理：

| 字段 | 必需 | 说明 |
|------|------|------|
| `description` | ✅ | 何时应调用子代理的自然语言描述 |
| `prompt` | ✅ | 子代理行为指引的系统提示词 |
| `tools` | ❌ | 可使用的工具数组（如 `["Read", "Edit", "Bash"]`），省略则继承所有 |
| `model` | ❌ | 模型别名：`sonnet` / `opus` / `haiku`，省略用默认 |

**示例：**

```bash
codebuddy --agents '{
  "code-reviewer": {
    "description": "专业代码审查员。代码更改后主动使用。",
    "prompt": "你是高级代码审查员。专注于代码质量、安全性和最佳实践。",
    "tools": ["Read", "Grep", "Glob", "Bash"],
    "model": "sonnet"
  },
  "debugger": {
    "description": "错误和测试失败的调试专家。",
    "prompt": "你是专业调试人员。分析错误，识别根本原因并提供修复方案。"
  }
}'
```

---

## 8. 沙箱模式（BETA）

### 8.1 沙箱参数

| 参数 | 说明 |
|------|------|
| `--sandbox [url]` | 不带参数或 `"container"` 使用 Docker/Podman 容器；提供 E2B API URL 使用云端沙箱 |
| `--sandbox-upload-dir` | 上传当前工作目录到沙箱（仅 E2B） |
| `--sandbox-new` | 强制创建新沙箱（忽略缓存） |
| `--sandbox-id <id>` | 连接到指定沙箱 ID 或别名 |
| `--sandbox-kill` | 退出时终止沙箱（默认保持运行以便复用） |
| `--teleport <value>` | Teleport 模式：连接远程创建的沙箱 |

### 8.2 使用示例

```bash
# 容器沙箱（Docker/Podman，自动挂载当前目录）
codebuddy --sandbox "分析这个项目"

# E2B 云端沙箱
codebuddy --sandbox https://api.e2b.dev "创建 Python web 应用"

# 强制创建新沙箱
codebuddy --sandbox --sandbox-new "从头开始"

# 连接指定沙箱
codebuddy --sandbox --sandbox-id sb_abc123 "继续工作"

# 退出时清理
codebuddy --sandbox --sandbox-kill "临时测试"

# Teleport 模式
codebuddy --teleport session_abc123XYZ4567890 "连接到远程沙箱"
```

### 8.3 环境变量

| 变量 | 说明 |
|------|------|
| `E2B_API_KEY` | E2B API 密钥（E2B 沙箱必需） |
| `E2B_TEMPLATE` | E2B 模板 ID（默认：`base`） |
| `CODEBUDDY_SANDBOX_IMAGE` | 自定义 Docker 镜像（容器沙箱） |

---

## 9. 后台与会话管理

### 9.1 后台运行

```bash
# 后台运行，日志输出到 ~/.codebuddy/logs/
codebuddy --bg "实现登录页面"

# 指定后台会话名称
codebuddy --bg --name feature-x "实现功能"
```

### 9.2 进程管理

```bash
codebuddy ps                      # 列出所有活跃 Worker
codebuddy logs feature-x          # 查看 Worker 日志
codebuddy attach feature-x        # 附加到后台 Worker
codebuddy kill feature-x          # 终止 Worker
```

### 9.3 Daemon 守护进程

```bash
codebuddy daemon start --port 8080   # 启动
codebuddy daemon stop                # 停止
codebuddy daemon status              # 状态
codebuddy daemon restart             # 重启
```

---

## 10. 实战集成示例

### 10.1 SRE 事件响应机器人

```bash
#!/bin/bash

investigate_incident() {
    local incident_description="$1"
    local severity="${2:-medium}"

    codebuddy -p "事件: $incident_description (严重性: $severity)" \
      --append-system-prompt "你是一名 SRE 专家。诊断问题，评估影响，并提供即时行动项。" \
      --output-format json \
      --allowedTools "Bash,Read,WebSearch,mcp__datadog" \
      --mcp-config monitoring-tools.json \
      -y
}

investigate_incident "支付 API 返回 500 错误" "high"
```

### 10.2 自动化安全审查

```bash
audit_pr() {
    local pr_number="$1"

    gh pr diff "$pr_number" | codebuddy -p \
      --append-system-prompt "你是一名安全工程师。审查此 PR 的漏洞、不安全模式和合规问题。" \
      --output-format json \
      --allowedTools "Read,Grep,WebSearch" \
      -y
}

audit_pr 123 > security-report.json
```

### 10.3 多轮法律助手

```bash
# 获取会话 ID
session_id=$(codebuddy -p "开始法律审查会话" --output-format json | jq -r '.session_id')

# 分步审查
codebuddy -p --resume "$session_id" "审查 contract.pdf 的责任条款" -y
codebuddy -p --resume "$session_id" "检查 GDPR 合规性" -y
codebuddy -p --resume "$session_id" "生成风险执行摘要" -y
```

---

## 11. 最佳实践

| 实践 | 说明 |
|------|------|
| **使用 JSON 输出** | 程序化解析响应：`result=$(codebuddy -p "生成代码" --output-format json)` |
| **优雅处理错误** | 检查退出码和 stderr：`if ! codebuddy -p "$prompt" 2>error.log; then ... fi` |
| **会话管理** | 多轮对话用 `--resume` / `--continue` 维护上下文 |
| **设置超时** | 长时间操作加超时：`timeout 300 codebuddy -p "$complex_prompt"` |
| **遵守速率限制** | 多请求间添加延迟 |
| **权限控制** | 非交互模式用 `-y` + `--allowedTools` 精确控制可用工具 |
| **提示词追加优先** | 用 `--append-system-prompt` 而非 `--system-prompt`，保留内置功能 |
| **结构化输出** | 用 `--json-schema` 确保输出格式可预测，便于下游处理 |

---

## 快速参考卡

```bash
# 🚀 最常用
codebuddy -p "你的查询" -y                          # 非交互查询
codebuddy -p "查询" --output-format json -y          # JSON 输出
codebuddy --continue "继续上次的任务"                 # 继续对话

# 🔧 工具控制
codebuddy -p "查询" --allowedTools "Bash,Read" -y    # 限制工具
codebuddy -p "查询" --permission-mode plan           # 规划模式

# 📦 结构化输出
codebuddy -p "查询" --output-format json \
  --json-schema '{"type":"object",...}' -y

# 🔄 多轮对话
codebuddy --resume <session-id> "下一步" -p -y

# 🖥️ 后台运行
codebuddy --bg --name my-task "执行任务"
codebuddy ps && codebuddy attach my-task
```
