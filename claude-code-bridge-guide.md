# Claude Code Bridge (CCB) 完全指南

> **版本**: v5.2.8 | **许可证**: MIT | **仓库**: [github.com/bfly123/claude_code_bridge](https://github.com/bfly123/claude_code_bridge) | **Stars**: 2.2k

---

## 目录

- [一、项目概述](#一项目概述)
- [二、核心设计理念](#二核心设计理念)
- [三、架构原理](#三架构原理)
  - [3.1 整体架构](#31-整体架构)
  - [3.2 守护进程机制](#32-守护进程机制)
  - [3.3 通信流程](#33-通信流程)
  - [3.4 终端后端抽象](#34-终端后端抽象)
  - [3.5 MCP 委托系统](#35-mcp-委托系统)
- [四、Memory-First Agent 架构](#四memory-first-agent-架构)
  - [4.1 范式转变](#41-范式转变)
  - [4.2 三角色模型（A/B/C）](#42-三角色模型abc)
  - [4.3 三层存储架构](#43-三层存储架构)
  - [4.4 上下文组装策略](#44-上下文组装策略)
- [五、安装与配置](#五安装与配置)
  - [5.1 环境要求](#51-环境要求)
  - [5.2 安装步骤](#52-安装步骤)
  - [5.3 配置文件](#53-配置文件)
- [六、使用方法](#六使用方法)
  - [6.1 启动与恢复](#61-启动与恢复)
  - [6.2 统一命令系统](#62-统一命令系统)
  - [6.3 ask 命令详解](#63-ask-命令详解)
  - [6.4 技能系统](#64-技能系统)
  - [6.5 邮件系统集成](#65-邮件系统集成)
- [七、典型使用场景](#七典型使用场景)
- [八、版本演进](#八版本演进)
- [九、注意事项与常见问题](#九注意事项与常见问题)

---

## 一、项目概述

Claude Code Bridge（简称 **ccb**）是一个**终端分屏多模型协作工具**，通过分屏终端实现多个 AI 模型之间的实时通信与协作。

**支持模型**：Claude · Codex · Gemini · OpenCode · Droid · CodeBuddy

**一句话定义**：交互皆可见，模型皆可控。

与传统 MCP 或 API 调用式方案不同，ccb 提供所见即所得的分屏终端体验——所有模型交互可视化、完全可控，而非黑盒式的后台 API 通信。

---

## 二、核心设计理念

| 特性 | 价值 |
|:---|:---|
| **🖥️ 可见可控** | 多模型分屏 CLI 挂载，所见即所得，完全掌控 |
| **🧠 持久上下文** | 每个 AI 独立记忆，关闭后可随时恢复（`-r` 参数） |
| **📉 节省 Token** | 通过守护程序仅收发轻量级指令，而非完整文件历史 |
| **🪟 原生终端体验** | 直接集成 tmux（任何终端推荐）或 WezTerm（原生 Win 推荐） |

**为什么不选 MCP / API 方案？**

作者明确表示：ccb 不是工作流项目，而是出于对 API 调用式 Agent 交互方式的不满而打造的**可见可控的多模型通讯方案**。多模型协作能有效避免**模型偏见、认知盲区和上下文限制**。

---

## 三、架构原理

### 3.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                    WezTerm / tmux                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │  Claude   │ │  Codex   │ │  Gemini  │ │ OpenCode │   │
│  │  (Pane)   │ │  (Pane)  │ │  (Pane)  │ │  (Pane)  │   │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘   │
│       │             │            │             │         │
│  ┌────▼─────┐ ┌────▼─────┐ ┌───▼──────┐ ┌───▼──────┐  │
│  │  askd    │ │  askd    │ │  askd    │ │  askd    │   │
│  │ (Daemon) │ │ (Daemon) │ │ (Daemon) │ │ (Daemon) │   │
│  └────┬─────┘ └────┬─────┘ └───┬──────┘ └───┬──────┘  │
│       └────────┬────┘──────────┘────────────┘          │
│            ┌────▼─────┐                                │
│            │  CCB     │                                │
│            │  Core    │                                │
│            └──────────┘                                │
└─────────────────────────────────────────────────────────┘
```

**核心组件**：

- **CCB Core**：主入口脚本 `ccb`，负责终端布局管理、进程编排
- **askd Daemon**：每个 Provider 独立的守护进程，处理消息队列
- **Terminal Backend**：抽象层，适配 tmux 和 WezTerm 两种后端
- **MCP Delegation**：基于 MCP 协议的跨 Provider 委托系统

### 3.2 守护进程机制

每个 AI Provider 运行独立的 **askd 守护进程**，负责该 Provider 的消息队列管理：

| 特性 | 说明 |
|:---|:---|
| **并行队列** | 同时向不同 Provider 提交多个任务，守护进程串行执行，避免上下文污染 |
| **跨 AI 编排** | Claude 和 Codex 可同时驱动同一个 Agent（如 OpenCode） |
| **自动启停** | 首次请求时自动启动，空闲 60 秒后自动关闭 |
| **链式调用** | Codex 可自主调用 `oask` 将子任务委派给 OpenCode |
| **打断感知** | Gemini 任务支持智能打断检测 |
| **完成通知** | 任务完成后通过 Completion Hook 自动通知发起者 |

**守护进程生命周期**：

```
空闲 → [收到请求] → 启动 → 执行队列 → [空闲60s] → 自动关闭
                         ↑                      │
                         └── [新请求] ←─────────┘
```

### 3.3 通信流程

CCB 的核心通信模式是 **ask → pend** 异步通信：

```
发送方 (Claude)                    接收方 (Codex)
     │                                  │
     │── ask codex "帮我review这段代码" ─→│  ← 消息入队
     │                                  │  ← askd 守护进程接收
     │    [继续自己的工作...]            │  ← Codex 开始处理
     │                                  │
     │←── Completion Hook 通知 ─────────│  ← 处理完成
     │                                  │
     │── pend codex ──────────────────→│  ← 获取结果
     │←── [回复内容] ──────────────────│
```

**关键机制**：

- **异步护栏（Async Guardrail，v5.2.5+）**：防止 Claude 在提交异步任务后继续轮询/休眠
- **CCB_CALLER**：标识调用来源，用于完成通知的定向投递
- **CCB_DONE 标记**：AI 完成回复后写入，Gemini 额外支持空闲超时自动检测（默认 15s）

### 3.4 终端后端抽象

CCB 通过终端后端抽象层适配不同平台：

| 平台 | 终端后端 | 特点 |
|:---|:---|:---|
| Linux / macOS / WSL | **tmux** | 稳定布局 + 窗格标题/边框 + 会话级主题（CCB 运行期间启用，退出自动恢复） |
| Windows 原生 | **WezTerm** | PowerShell + `DETACHED_PROCESS` 后台执行，大载荷通过 stdin 传输 |

**布局规则**：当前 pane 对应 providers 列表的**最后一个**。额外 pane 顺序为 `[cmd?, providers 反序]`；第一个额外 pane 在右上，其后先填满左列（从上到下），再填右列。tmux 内按 `Ctrl+b` 再按 `Space` 可切换布局。

### 3.5 MCP 委托系统

CCB 提供了基于 **MCP (Model Context Protocol)** 的委托服务器（`mcp/ccb-delegation/`），允许 AI 通过标准化协议将任务委托给其他 Provider：

**架构**：
- 协议：MCP stdio，JSON-RPC 2.0
- 协议版本：`2024-11-05`
- 服务器名称：`ccb-delegation`

**工具定义（共 24 个）**：

每个 Provider 暴露 3 类操作，同时提供完整名称和短别名：

| 操作类型 | 完整名 | 短别名 | 功能 |
|:---|:---|:---|:---|
| 提交请求 | `ccb_ask_{provider}` | `cask/gask/oask/dask/lask/bask` | 提交后台请求 |
| 获取结果 | `ccb_pend_{provider}` | `cpend/gpend/opend/dpend/lpend/bpend` | 轮询获取结果 |
| 连通测试 | `ccb_ping_{provider}` | `cping/gping/oping/dping/lping/bping` | 检查可用性 |

**任务提交流程**：

```
1. 生成唯一 task_id（格式：{provider}-{timestamp}-{random_hex}）
2. 创建元数据文件 {task_id}.json 和输出文件 {task_id}.out
3. 构造命令行（如 cask --sync --output {out_path} --timeout {timeout_s} -q）
4. 通过 subprocess.Popen 后台启动进程
5. 将 message 写入子进程 stdin
6. 后台线程等待进程完成，更新元数据状态
```

**缓存机制**：
- 缓存目录：`~/.cache/ccb/delegation/`（可通过 `CCB_DELEGATION_CACHE_DIR` 覆盖）
- TTL：默认 86400 秒（24 小时），可通过 `CCB_DELEGATION_TTL_S` 覆盖
- 启动时自动清理过期缓存

---

## 四、Memory-First Agent 架构

CCB 的核心技术文档提出了一种**以记忆为核心**的 AI Agent 架构，这是整个项目的深层设计哲学。

### 4.1 范式转变

| 维度 | 传统架构 | 记忆优先架构 |
|:---|:---|:---|
| **核心** | 模型（能力受限） | 记忆（知识驱动） |
| **模型角色** | 大脑 | 可替换的"计算单元" |
| **记忆角色** | 辅助工具 | 一等公民、身份载体 |
| **迁移成本** | 换模型 = 从头再来 | 换模型 = 换执行器即可 |

**三大设计原则**：
- 🧠 **记忆 = 内核（Kernel）**：不是挂在模型上的缓存，而是系统的核心
- ⚙️ **模型 = CPU**：无状态执行单元，即插即用
- 🖥️ **数据库 = 主板**：连接感知、记忆与执行

### 4.2 三角色模型（A/B/C）

| 角色 | 名称 | 职责 | 特征 |
|:---|:---|:---|:---|
| **A** | Memory Keeper（记忆守护者） | 全局记忆维护：长期、持久、跨会话 | 向量DB + 结构化DB + 文件系统 |
| **B** | Context Builder（上下文构建者） | 短期记忆 + 上下文组装：实时、会话级、编排者 | Redis / 内存 |
| **C** | Executor（执行者） | 任务执行：无状态、纯函数、专注执行 | 无存储 |

**可选扩展 T 角色**：Task Tracker，负责中期任务记忆（plan → todo → 步骤执行 → done），映射到 CCB 的 `tp/tr` 工作流。

**CCB 环境映射**：

| 角色 | CCB 实现 |
|:---|:---|
| A（Memory Keeper） | Claude / Codex / 专用 Memory Agent |
| B（Context Builder） | Claude Code（当前会话）— 自然编排者 |
| C（Executor） | Codex / Gemini / OpenCode / Claude API |

### 4.3 三层存储架构

| 层级 | 数据类型 | 技术栈 | 设计模式 |
|:---|:---|:---|:---|
| **L1: 热层** | 当前会话、临时变量、工具输出 | Redis / Memcached | 滑动窗口 + 优先队列，毫秒级 R/W |
| **L2: 温层** | 任务状态 + 实体关系 | SQLite/Postgres + (可选)图数据库 | 任务状态机 + 知识图谱 |
| **L3: 冷层** | 历史日志、文档块、代码片段 | Pgvector / Chroma / LanceDB | 语义索引 + 时间戳，混合搜索 |

### 4.4 上下文组装策略

**核心原则：本地记忆优先**

```
┌─────────────────────────────────────────────────┐
│ Layer 1: System Prompt（固定）        ~5% 预算   │
├─────────────────────────────────────────────────┤
│ Layer 2: Injected Memory（注入记忆）  ~30-40%    │
│   - 从全局记忆检索                                │
│   - 项目背景、历史决策、相关代码                    │
├─────────────────────────────────────────────────┤
│ Layer 3: Local Context（本地上下文）  ~50-60%    │
│   - 当前会话对话历史                              │
│   - 近期任务链、迭代过程                          │
└─────────────────────────────────────────────────┘
```

**缓存效率**：同任务链后续轮次仅需更新 Delta（~20K），相比初始全量生成（~80K）效率提升约 70%。

**核心洞见**：

> "不要让模型'记住'——让模型'查询'。"
>
> 构建一个强大的检索引擎，理解代码结构、关联历史对话、实时更新文件状态。模型只是这个引擎的自然语言接口和决策者。

---

## 五、安装与配置

### 5.1 环境要求

| 要求 | 说明 |
|:---|:---|
| **Python** | 3.10+ |
| **终端** | WezTerm（强烈推荐）或 tmux |
| **AI CLI** | 至少安装一个：Claude Code / Codex CLI / Gemini CLI / OpenCode / Droid / CodeBuddy |

### 5.2 安装步骤

**Linux / macOS：**

```bash
git clone https://github.com/bfly123/claude_code_bridge.git
cd claude_code_bridge
./install.sh install
```

**WSL（Windows 子系统）：**

```bash
# ⚠️ 不要以 root 用户运行
git clone https://github.com/bfly123/claude_code_bridge.git
cd claude_code_bridge
./install.sh install
```

**Windows 原生：**

```powershell
git clone https://github.com/bfly123/claude_code_bridge.git
cd claude_code_bridge
powershell -ExecutionPolicy Bypass -File .\install.ps1 install
```

**macOS 常见问题**：

安装后命令找不到时：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

WezTerm 检测不到命令时，也需添加到 `~/.zprofile`。

### 5.3 配置文件

**查找顺序**：`.ccb/ccb.config`（项目级） → `~/.ccb/ccb.config`（全局）

**简单格式（推荐）**：

```text
codex,gemini,opencode,claude,codebuddy
```

**启用命令面板**：

```text
codex,gemini,opencode,claude,codebuddy,cmd
```

**高级 JSON 格式**：

```json
{
  "providers": ["codex", "gemini", "opencode", "claude", "codebuddy"],
  "cmd": { "enabled": true, "title": "CCB-Cmd", "start_cmd": "bash" },
  "flags": { "auto": false, "resume": false }
}
```

---

## 六、使用方法

### 6.1 启动与恢复

```bash
ccb                              # 按 ccb.config 启动所有 Provider
ccb codex gemini                 # 同时启动指定 Provider
ccb -r codex gemini              # 恢复上次会话上下文
ccb -a codex gemini opencode     # 自动权限模式（跳过确认提示）
ccb -a -r codex gemini opencode claude codebuddy  # 自动 + 恢复全部
```

**命令行标志**：

| 标志 | 说明 |
|:---|:---|
| `-r` | 恢复上次会话上下文 |
| `-a` | 自动模式，跳过权限提示 |
| `-h` | 显示帮助 |
| `-v` | 显示版本并检查更新 |

### 6.2 统一命令系统

v5.1.0 起将分散的 Provider 特定命令统一为通用命令：

| 旧命令（已废弃） | 新统一命令 |
|:---|:---|
| `cask`, `gask`, `oask`, `dask`, `lask` | `ask <provider> <message>` |
| `cping`, `gping`, `oping`, `dping`, `lping` | `ccb-ping <provider>` |
| `cpend`, `gpend`, `opend`, `dpend`, `lpend` | `pend <provider> [N]` |

**支持的 Provider**：`gemini` · `codex` · `opencode` · `droid` · `claude` · `codebuddy`

### 6.3 ask 命令详解

```bash
ask <provider> <message>              # 默认后台执行
ask <provider> <message> --foreground # 前台同步执行
ask <provider> <message> --notify     # 短同步通知模式
```

**模式说明**：

| 模式 | 行为 |
|:---|:---|
| **后台（默认）** | 异步提交，通过 `pend` 获取结果，Completion Hook 通知 |
| **前台** | 同步等待结果，默认抑制 Completion Hook |
| **通知** | 短消息同步通知，适用于快速确认 |

**环境变量控制**：

| 变量 | 说明 |
|:---|:---|
| `CCB_ASK_FOREGROUND=1` | 强制前台模式 |
| `CCB_ASK_BACKGROUND=1` | 强制后台模式 |
| `CCB_CALLER` | 指定调用者标识（Codex 环境默认 `codex`，否则 `claude`） |
| `CCB_COMPLETION_HOOK_ENABLED` | 前台模式下启用 Completion Hook |

**异步护栏（v5.2.5+）**：提交异步 `ask` 后，系统会输出 `[CCB_ASYNC_SUBMITTED provider=xxx]` 标记，并防止 AI 在提交后继续轮询/休眠。

### 6.4 技能系统

| 技能 | 说明 |
|:---|:---|
| `/ask <provider> <message>` | 请求 AI Provider（默认后台） |
| `/cping <provider>` | 测试连通性 |
| `/pend <provider>` | 获取回复 |
| `/all-plan <requirement>` | 多 AI 协作设计（苏格拉底式提问 + 超能力透镜 + 反模式分析） |

**`/all-plan` 详解**：将需求分发给已挂载的所有 AI，采用三重分析框架——苏格拉底阶梯式追问、超能力透镜（利用各模型特长）、反模式分析，经过两轮 reviewer 反馈后合并设计方案。

### 6.5 邮件系统集成

v5.2.0 新增邮件远程交互能力，通过邮件发送指令给 AI 并接收回复。

**工作流程**：

```
发送邮件 → 正文前缀指定 AI Provider → CCB ASK 系统路由 → AI 处理 → 邮件回复
```

**配置**：

```bash
maild setup    # 运行配置向导（支持 Gmail/Outlook/QQ/163/自定义 IMAP+SMTP）
maild start    # 启动邮件守护进程
maild stop     # 停止
maild status   # 查看状态
maild config   # 显示配置
maild test     # 测试连通性
```

**邮件格式**：

```text
正文：
CLAUDE: 你的问题       → 路由到 Claude
CODEX: 你的问题        → 路由到 Codex
GEMINI: 你的问题       → 路由到 Gemini
CODEBUDDY: 你的问题    → 路由到 CodeBuddy
（无前缀 → 发送到 default_provider，默认 claude）
```

---

## 七、典型使用场景

| 场景 | 示例 |
|:---|:---|
| **代码审查** | "让 Codex 帮我 Review 一下 `main.py` 的改动。" |
| **多维咨询** | "问问 Gemini 有没有更好的实现方案。" |
| **结对编程** | "Codex 负责写后端逻辑，我来写前端。" |
| **架构设计** | "让 Codex 先设计一下这个模块的结构。" |
| **信息交互** | "调取 Codex 3 轮对话，并加以总结。" |
| **多模型协作设计** | `/all-plan 设计一个微服务架构` |
| **链式委派** | Codex 收到任务后自主调用 `oask` 委派子任务给 OpenCode |
| **远程交互** | 通过邮件发送 `CLAUDE: 帮我分析一下这段代码` |

---

## 八、版本演进

| 版本 | 日期 | 里程碑 |
|:---|:---|:---|
| **v3.0** | — | 智能守护进程，真并行，跨 AI 编排 |
| **v4.0** | — | tmux 优先重构，终端后端抽象层 |
| **v5.0.0** | — | 🔥 任意 AI 可主控，解除 Claude 先启动依赖 |
| **v5.1.0** | 2025-01-26 | 🔥 统一命令系统 + Windows WezTerm 原生支持 |
| **v5.1.1** | 2025-01-28 | 统一 Daemon 架构，前台/后台执行模式 |
| **v5.1.2** | 2026-01-29 | Claude 完成钩子集成，askd 生命周期绑定 |
| **v5.2.2** | 2026-02-04 | 会话切换跟踪与自动上下文导出 |
| **v5.2.3** | 2026-02-09 | 项目本地历史（`./.ccb/history/`）+ 旧目录兼容 |
| **v5.2.5** | 2026-02-15 | 异步护栏加固，防止提交后轮询/休眠 |
| **v5.2.7** | 2026-03-07 | 完成状态精细化（4 种终态）+ 路由安全 + 取消处理 |
| **v5.2.8** | 2026-03-07 | 文档改进（tmux 布局提示） |

**核心演进方向**：

```
碎片化的 Provider 特定实现 → 统一架构 → 精细化状态管理与稳定性保障 → 开发者体验优化
```

**更新与卸载**：

```bash
ccb update              # 更新到最新版
ccb update 4            # 更新到最高 v4.x.x
ccb update 4.1.2        # 更新到指定版本
ccb uninstall           # 卸载并清理配置
ccb reinstall           # 清理后重新安装
```

---

## 九、注意事项与常见问题

### 关键原则

1. **环境一致性**：`ccb/ask/ccb-ping/pend` 必须与 `codex/gemini` 跑在**同一个环境**（WSL 就都在 WSL，原生 Windows 就都在原生 Windows）
2. **不要以 root 运行**：WSL 下切勿以 root/administrator 身份安装或运行
3. **Windows 原生需安装 WezTerm.exe**（不是 WSL 内的 Linux 版）
4. **WSL 用户需配置 WezTerm 自动进入 WSL**：设置 `default_domain = 'WSL:Ubuntu'`

### 会话与历史管理

- **会话恢复**：`-r` 参数可恢复上次会话的完整上下文
- **会话切换跟踪**（v5.2.2+）：`.claude-session` 记录旧会话 ID/路径，切换时自动导出历史
- **项目内历史**（v5.2.3+）：自动导出写入 `./.ccb/history/`，仅对当前工作目录触发
- **旧目录兼容**：检测到 `.ccb_config` 时自动升级为 `.ccb`
- 支持 Claude `/continue` 快速附加最新历史文件

### tmux 使用技巧

- 按 `Ctrl+b` 再按 `Space` 可循环切换布局
- CCB 运行期间自动应用会话级主题，退出后自动恢复原有主题

### Gemini 特殊处理

- **空闲超时检测**：当 AI 未正确写入 `CCB_DONE` 标记时，系统会通过空闲超时自动检测回复完成
- 默认超时：15 秒，可通过 `CCB_GEMINI_IDLE_TIMEOUT` 环境变量调整

---

> **参考链接**：
> - GitHub 仓库：https://github.com/bfly123/claude_code_bridge
> - 架构文档：`docs/memory-first-agent-architecture.md`
> - MCP 委托：`mcp/ccb-delegation/server.py`
> - 变更日志：`CHANGELOG.md`
