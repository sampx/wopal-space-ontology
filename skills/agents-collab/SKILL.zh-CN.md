---
name: agents-collab
description: |
  Wopal 与子 Agent（fae、rook 等）交互的基础规范。⚠️ MUST load before ANY delegation — 涵盖委派工具 API、任务生命周期、通知处理、状态检查与恢复。

  🔴 Trigger: "委派"、"delegate"、"让 fae 执行"、"fae 任务"、"rook 审查"、"检查状态"、"取消任务"、"abort 任务"、"agent 协作"、或任何意图将任务交给子 Agent 执行的场景。

  🔴 严禁不加载本技能就直接委派，这是严重失职。

  注意：本技能不包含与特定工作流（如 dev-flow）绑定的 prompt 模板 — 那些由对应工作流技能提供。
---

# agents-collab — Sub-agent collaboration basics

本技能定义**如何**与子 Agent 进行工具级交互。至于**何时**委派、prompt 中应包含哪些工作流特定指令（如 Plan 路径、Done checkbox），由上层工作流技能（如 dev-flow）决定。

---

## Tool priority

必须优先用 `wopal_task` 委派任务，只有当 `wopal_task` 不可用时才用内置 `task` 工具。
`wopal_task` 提供：双向通信、进度监控、非阻塞执行。用 `task` = 放弃以上能力 = 降级执行。

---

## Prompt format

委派 prompt 必须精准完整，确保子 Agent 一次就能准确完成任务。标准格式：

```
你好 <agent>, 我是 wopal, 现在由于 <原因>, 请你执行以下任务:

Task: <任务描述>
Goal: <目标描述>

<精准上下文：绝对路径、文件:行号、当前代码、改动位置、不改动的边界>
```

**必须包含的位置信息**：
- 有 Plan 时：给出 Plan 文件绝对路径
- 涉及 worktree（如 `.wopal/`）时：明确指出 worktree 根路径，提醒不要改错位置

**核心原则**：上下文精准完整，一次给全，减少返工。

### Code review delegation contract, especially for rook

委派 rook 做代码审查时，必须先明确**变更载体**，否则 rook 无法建立准确审查边界：

| 场景 | Prompt 必填信息 | rook 应如何审查 |
|------|----------------|------------------|
| **未提交变更** | `review_type: implementation`、`project_path`、`change_scope: working_tree`，以及变更文件列表或直接说明审查 `git diff` / `git diff --cached` | 以 working tree / staged diff 为准，做 planless diff review |
| **已提交变更** | `review_type: implementation`、`project_path`、`commit: <hash>` 或 `commit_range: <A>..<B>`、改动背景 `background` | 必须以该 commit / range 的 `git diff` 为准审查，不能只给文件路径 |

附加要求：

1. **已提交变更禁止只给文件名**。没有 commit / range，rook 往往会把整文件当审查对象，失去精确 diff 上下文。
2. **无 Plan 的代码审查默认是 technical review**：明确告诉 rook 关注 bug、测试、重复逻辑、规范违背、技术债；不要替用户评判业务逻辑。
3. **若确实要审业务逻辑**，必须在 prompt 明说，例如：`business_logic_review: requested`。否则 rook 只把严重逻辑风险放进“需与用户讨论”的提示区。

---

## Delegation tools

### wopal_task — launch a task

```typescript
wopal_task({
  description: "3-5词",
  prompt: "<按上方 Prompt 格式编写>",
  agent: "fae"       // 或 "rook"、"general" 等，默认 "general"
})
// 返回 task_id，用于后续监控和交互
```

- 异步非阻塞，主 session 不等待，可同时启动多个任务
- 并发上限：由 wopal 插件配置决定，超出自动排队
- TTL：30min 无交互自动清理

### wopal_task_output — inspect status and output

```typescript
wopal_task_output({ task_id })                              // 概要状态
wopal_task_output({ task_id, section: "text" })             // 文本输出
wopal_task_output({ task_id, section: "tools" })            // 工具调用记录
wopal_task_output({ task_id, section: "reasoning" })        // 思考过程
wopal_task_output({ task_id, section: "text", last_n: 3 })  // 只看最近 3 条
```

### wopal_task_reply — communicate, resume, or redirect

向 idle/waiting/stuck 任务发送消息，恢复执行或纠正方向。`error` 任务不可恢复，只能 finish 后重新创建。子 Agent **会被唤醒**。

```typescript
wopal_task_reply({ task_id, message: "继续完善测试覆盖" })
wopal_task_reply({ task_id, message: "改为...", interrupt: true })  // abort 当前执行 + 注入消息
```

| 适用状态 | 行为 |
|---------|------|
| `waiting` | 发送消息，恢复执行 |
| `idle` | 清除 idle 标记，发送消息，恢复执行 |
| `stuck` | 发送消息，重新执行 |
| `error` | 不可 reply；finish 清理后用有效配置重新创建 |
| `running`（活跃）| 必须用 `interrupt=true`，否则消息排队 |

**禁止**：`wopal_task_reply({ message: "任务完成" })` — 子 Agent 被唤醒继续运行，形成无意义循环。IDLE 本身就是"完成信号"，验收通过后用 `wopal_task_finish` 终结。

### wopal_task_abort — stop an actively running task

纯停止，不发送消息，不唤醒子 Agent。后续可用 `finish` 终结或 `reply` 恢复。

```typescript
wopal_task_abort({ task_id })
```

### wopal_task_finish — terminate a task

终结 idle/waiting/stuck/error 任务并删除子会话。子 Agent **不会被唤醒**。运行中任务需先 `abort` 或 `reply(interrupt=true)`。

```typescript
wopal_task_finish({ task_id })
```

---

## Task lifecycle

### State model

状态模型：`running | idle | waiting | stuck | error`

- `running`: 唯一活跃状态（子会话正在执行）
- `idle`: 停止态，有新的 assistant text，等待 Wopal 验收
- `waiting`: 停止态，等待 native question reply
- `stuck`: 停止态，已观察到 assistant 执行证据（任意 assistant part / 工具调用 / text delta），但本轮无新 assistant text；可恢复或清理
- `error`: 停止态，未观察到 assistant 执行证据即失败（如 agent 不存在）；不可恢复，只能清理后重建

### States and actions

| 状态 | 含义 | Wopal 行动 |
|------|------|-----------|
| `running` | 执行中 | 等待通知或 `output` 检查进度 |
| `idle` | 已停止，有产出 | 验收 → `finish` 或 `reply` 返工 |
| `waiting` | 等待 native question reply | `reply` 回答（走 question.reply 路径） |
| `stuck` | 已有执行证据但本轮无新产出 | `output` 查日志 → `reply` 引导修复 或 `finish` 清理 |
| `error` | 启动/配置级失败，未进入可恢复执行链 | `output` 查原因 → `finish` 清理 → 新建 task |

---

## Notification-driven flow

任务状态变更通过系统通知 `[WOPAL TASK *]` 告知 Wopal。**不要轮询，等待通知。**

| 通知 | 触发条件 | 处理流程 |
|------|---------|---------|
| `[WOPAL TASK PROGRESS]` | 定期心跳 | 了解进度即可，无需行动 |
| `[WOPAL TASK IDLE]` | 子 Agent session idle，有新 assistant text | 见下方 IDLE 决策树 |
| `[WOPAL TASK QUESTION]` | 子 Agent 使用 native question tool，进入 waiting 状态 | `reply` 回答（走 question.reply 路径） |
| `[WOPAL TASK STUCK]` | 已有 assistant 执行证据，但停止时本轮无新 assistant text | `output(section="reasoning")` 检查 → `reply` 恢复 或 `finish` 清理 |
| `[WOPAL TASK ERR]` | 未观察到 assistant 执行证据即失败（如 agent 不存在） | `output` 查原因 → `finish` 清理；不要 reply |

`STUCK` 由停止事件分类产生：子会话停止、本轮无新的非 synthetic assistant text、且已有 assistant 执行证据。`ERR` 表示没有进入可恢复执行链。bash 命令报错不会触发 ERR；`reply` 无法更换 agent 类型——需要换 agent 只能创建新 task。

---

## IDLE task decision tree

```
IDLE 通知到达
    ↓
① wopal_task_output(section="text") 查看输出
    ↓
② 验收判定
    ├─ 通过、无后续需要 → wopal_task_finish 释放资源
    │                       ❌ 禁止什么都不做等 TTL（僵尸 task 占并发槽位）
    ├─ 通过、后续可能复用 → 保留（如 rook PASS 后可能需再审）
    ├─ 不通过 → wopal_task_reply 返工（⚠️ 上下文 >50% 时见下方规则）
    └─ 子 Agent 提问 → wopal_task_reply 回答
```

## STUCK task decision tree

```
STUCK 通知到达
    ↓
① wopal_task_output(section="reasoning") 检查推理过程
    ↓
② 判定
    ├─ 正常推理，只是本轮无文本输出 → 可继续等待（回复 wopal_task_reply 引导）
    ├─ 死循环 / 反复重试同一操作 → wopal_task_abort 或 wopal_task_finish 清理
    └─ 异常停止（session crash 等）→ wopal_task_reply 尝试恢复 或 wopal_task_finish 清理
```

## ERR task decision tree

```
ERR 通知到达
    ↓
① wopal_task_output 查看错误原因
    ↓
② wopal_task_finish 清理
    ↓
③ 如需继续，用有效 agent / 配置重新创建 task
```

---

## Rework and reuse strategy

### Controller responsibility

委派规范、复盘结论、何时复用/换 task 的判断由 Wopal 负责。fae/rook 不负责总结委派经验。收到审查结论后，Wopal 按当前工作流决定推进修复、清理，或向用户确认下一步安排（复审或换人须经用户确认）。

### Reuse or spawn — the context budget

- 小幅返工与复审重审：`reply` 原 task——快，保住上下文。
- 重型轮次先预估：`当前 + 本轮预估`——多 finding 修复批、大型 TDD 轮每轮耗 20–40%。
- 预估越过 ~50–60% → 新开 fae（带完整交接 prompt）或 Wopal 直接收尾；**绝不在历史任务中继续**。
- IDLE 时已超 ~50–60% → 会话已耗尽，不再喂下一轮。
- 以下情形同样新开：scope 实质变化；子 Agent 跑偏、循环、质量下滑。
- 不打断健康运行任务——仅受下方救援规则约束。

---

## Child-session context compaction

收到 `[WOPAL TASK PROGRESS]` 时检查上下文占用：

| 上下文 | 处置 |
|------|------|
| ≤ 60% | 无需处置 |
| > 60%，完成度不高且后续工作量大 | 强制救援（见下） |
| ≥ 75% | 紧急压缩 |

压缩前确认：无未提交变更、无阻塞依赖、非 stuck 状态。

**主会话**：`context_manage(action="compact")`，压缩后 Plugin 自动发送恢复指令。

**子会话**：`context_manage(action="compact", session_id="wopal-task-xxx")`，压缩后 Plugin 发送 `[WOPAL TASK COMPACTED]` 通知，Wopal 用 `reply` 发送精准恢复指令。

### Context rescue (suspend → compact → resume)

运行中 fae 超 ~60%、完成度不高、后续工作量大 → 输出质量快速下降，**必须**救援。用户亦可直接下令：

1. `wopal_task_abort`（纯停止），随即对 task 项目 `git status`。工作区状态即恢复点：干净，或带着本轮未提交变更。
2. 确认该状态前不碰任何东西。
3. `context_manage(action="compact", session_id="wopal-task-xxx")`；等 `[WOPAL TASK COMPACTED]`，期间不对该 task 做任何工具调用。
4. `wopal_task_reply` 发自包含恢复指令：worktree 路径、HEAD、剩余工作、探针结论、恢复点。压缩后会话只有摘要——默认它什么都不记得。

---

## Cross-agent artifacts in parallel delegation

多 Agent 并行时，`output` 返回的文件列表可能含其他 Agent 的工作成果。只关注当前任务的预期产出，通过 `git status` 在对应项目目录检查。不要误判为异常或删除其他 Agent 的文件。

### Workspace protection in parallel delegation (high-risk)

并行运行多个 Agent 时，工作区是**共享的**。任何 Agent 一个不经意的 git 操作都可能吞掉其他 Agent 的未提交改动，而且无法从 git 历史找回（未提交 = 无记录）。**Wopal 在编写每个并行任务的 prompt 时，必须显式写入以下禁令**（不要依赖 Agent 自觉）：

```
## Workspace protection (mandatory in parallel environments)
- 禁止执行 `git stash`、`git stash push/pop/apply`、`git checkout`、`git restore`、
  `git reset`、`git clean`、`git switch`、`git merge`、`git rebase`、`git worktree`
  等任何可能触碰共享工作区或他人未提交变更的命令。
- 运行测试/基线验证时，禁止用 `git stash` 清理工作区。需要干净基线时，应：
  a) 在 `/var/folders/.../T` 或 `.wopal-space/.tmp/` 的隔离副本里操作；或
  b) 只在项目内临时新建文件（改完删除），不要动既有未提交文件；或
  c) 直接在当前工作区跑，只关注你改的文件是否通过。
- 只有在所属工作流授权提交时才提交自己的文件；禁止覆盖、撤销、清理任何不属于你的未提交改动。
- 若发现 stash 冲突、merge 冲突或工作区异常：停止，报告 wopal，不要自行"解决"。
```

这条禁令应放在每个并行委派 prompt 的**末尾**（Out of scope 之后），确保 Agent 看到并遵守。

---

## Prohibitions and limits

| 禁止 | 原因 |
|------|------|
| 不加载本技能就委派 | 缺乏机制指引，必然出错 |
| 频繁轮询 `output` | 浪费上下文，等待通知即可 |
| 嵌套 wopal_task | 子 Agent 已禁用 |
| 同一 task 反复 reply 返工（上下文 >50%） | 高上下文下返工质量下降 |
| `reply("任务完成")` | 子 Agent 被唤醒继续运行，无意义循环 |

| 限制 | 应对 |
|------|------|
| 并发上限由插件配置 | 超出自动排队 |
| TTL 30min | 通知后未处理则自动清理 |

---

## Troubleshooting

详见 `references/troubleshooting.md`
