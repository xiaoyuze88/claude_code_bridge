# 🚀 START HERE · 低级模型/新会话接手入口

> **如果你是新接手的 agent,读这一份就够启动工作。** 其他文件只在 Step 指向它们时再读。

---

## 你的任务(一句话)

让 CCB 仓库最终只服务 CodeBuddy 这一个 provider。但**现在还不到删除阶段**,当前核心任务是先把 CodeBuddy 自己跑稳。

---

## ⛔ 三条硬性规则(违反任何一条 = 立即停止)

1. **不要动根目录**:不要在仓库根目录创建新文件(`task_plan.md` / `findings.md` / `progress.md` 都属于 `docs/codebuddy-strip-plan/`)
2. **不要写到 `~/.codebuddy/projects/*/memory/`**:memory 文件只能写到项目内 `./.codebuddy/memory/`
3. **不要做投机性重构**:不要"顺手"做 adapter 自动发现、ProviderSpec 升级、双轨基类抽象这类大改造——等 Phase B 验收通过后再说

---

## 📖 必读(按顺序读,不要跳)

```
1. docs/codebuddy-strip-plan/progress.md      ← 最重要,看上次做到哪
2. docs/codebuddy-strip-plan/task_plan.md     ← 定位下一个未完成 step
3. docs/codebuddy-strip-plan/findings.md      ← 查事实(bug 机制 / 文件清单)
4. .codebuddy/memory/MEMORY.md                ← 扫一眼硬规则
```

读完问自己(5 个问题一个不能少):

- [ ] 现在在哪个阶段(A / B / C)、哪个 step?
- [ ] 上次会话最后做到哪一步?有没有未完成的错误?
- [ ] 下一个具体 step 的编号是什么?
- [ ] 这个 step 的验收标准是什么?
- [ ] 这个 step 涉及哪些文件?

答不出 = 继续读,不要动手。

---

## 🎯 当前起点(2026-04-18 会话 2 结束时)

**下一步: Phase B2（E2E 冒烟脚本）或 B3（补回归测试）**

已完成 commit:
- b08c84e: fix bullet prefix on CCB markers
- fb8a979: fix live pane_log_path in handle_task
- 23b7470: docs strip-plan files
- 8f48aef: B1 acceptance checklist

`test/e2e/codebuddy_smoke.sh` 已建好框架，可直接继续 B2.2 跑完并记录结果，
或跳过 B2 做 B3（pane died 路径 mock 测试）。

---

## 📋 每个 Step 的通用工作流程

```
 ┌─────────────────────────────────────────────────────────┐
 │ 1. 在 task_plan.md 找到下一个 [ ] 的 step              │
 │ 2. 读它的描述,如果看不懂就读上下文                     │
 │ 3. 执行(改代码 / 跑命令 / 写测试)                     │
 │ 4. 核对"Exit Criteria",不满足就继续做                 │
 │ 5. 把 [ ] 改成 [x] + 把结果记到 progress.md            │
 │ 6. 如果出错:                                            │
 │    - 第 1/2 次失败:换思路再试                          │
 │    - 第 3 次失败:停下,写 BLOCKED 到 progress.md,问人  │
 └─────────────────────────────────────────────────────────┘
```

---

## 🔑 核心认知(防止走偏)

### 为什么不立刻删其他 provider?

CodeBuddy 现在半成品——`docs/ccb-codebuddy-cli-adaptation-plan.md` 的 **7.5 节**有一个未修复 bug(`ask codebuddy` / `pend codebuddy` 不可用,ANSI marker 被剥离吞并)。

其他 provider(Claude / Codex 等)是"**对照组**":
- CodeBuddy 出问题时,可以对比 Claude / Codex 看"正常应该怎样"
- 共享基础设施(`terminal.py`, `ccb_protocol.py` 等)靠 6 个 provider 交叉验证
- 删掉之后没有参照物,出 bug 两眼一抹黑

所以顺序必须是:**稳定 CodeBuddy → 验收测试 → 再删其他 provider**。

### 当前三阶段进度

| Phase | 描述 | 状态 |
|---|---|---|
| **A** | 稳定 CodeBuddy | ⏳ A0 未开始 |
| **B** | 验收测试 + E2E 冒烟 | ⏳ 未开始 |
| **C** | 剥离其他 provider | 🚫 Phase B 全绿前不进入 |

---

## 🗺️ 关键文件速查表

### CodeBuddy 自身核心代码(会修改的目标)
- `lib/codebuddy_comm.py` — pane-log 读取,**ANSI 剥离 bug 在这里**(第 45 / 126 / 139 / 194 / 248 行)
- `lib/baskd_session.py` — 会话管理
- `lib/baskd_protocol.py` — 协议封装
- `lib/askd/adapters/codebuddy.py` — daemon 适配器,handle_task 逻辑
- `bin/bask` — CLI 入口

### 测试文件
- `test/test_codebuddy_comm.py`
- `test/test_codebuddy_launcher.py`(19 个)
- `test/test_baskd_protocol.py`
- `test/test_baskd_session_ensure_pane.py`
- `test/test_bask_cli.py`

### 跑测试
```bash
# 单个 codebuddy 测试
pytest test/test_codebuddy_comm.py -v

# 所有 codebuddy 相关
pytest test/test_codebuddy_*.py test/test_baskd_*.py test/test_bask_cli.py -v

# 完整套件(提交前必跑)
pytest test/ -v --tb=short

# 语法检查
python -m compileall -q lib bin ccb
```

### 手工验证命令(Phase A 的 smoke test)
```bash
ccb -a codebuddy              # 锚点模式启动,应该 ✅
ccb codebuddy                 # 当前窗格模式,应该 ✅
ccb codex codebuddy           # 多 provider 分屏,应该 ✅
ccb -r codebuddy              # resume,应该 ✅
ccb-ping codebuddy            # 连通性,应该 ✅
ask codebuddy "hello"         # ⚠️ 现在失败(A1 目标是修好它)
pend codebuddy                # ⚠️ 现在失败(A1 目标是修好它)
```

---

## ⚠️ Git 注意事项

- 当前分支 `feature/add-codebuddy-provider`,**有大量未提交改动**
- **不要**做 `git commit -a` 这种把所有东西一起 commit 的操作
- **一个 step = 一个 commit**,方便回滚
- 不要用 `--no-verify`,不要 `reset --hard`,不要 `force push`

---

## 🆘 遇到下列情况必须停下问人

1. 任何"删除文件"操作(除非明确在 Phase C 且前置条件满足)
2. 同一错误连续 3 次失败
3. 测试从通过变成失败(不是你改的代码也出错)
4. `task_plan.md` 没有对应的 step 但看起来需要做
5. `docs/ccb-codebuddy-cli-adaptation-plan.md` 7.5 节的修复方案都试过无效
6. 要动 `ccb` 主脚本(5000+ 行,风险高)——**先问**

---

## 📝 每次会话结束时必做

```
1. 把新做的事追加到 progress.md 的今天日期下
2. 未完成的 step checkbox 保持 [ ] 不要乱勾
3. 发现的新事实写到 findings.md
4. 如果有 commit,在 progress.md 记 commit hash
5. 留下一条"下一步从哪里开始"给下一个会话
```

---

**就这些。现在去读 `progress.md` 开始工作。**
