---
name: ontology-evolution
description: >
  处理本体能力的观察、归纳、维护与进化，以及空间/本体同步、装配和上游贡献。涉及可复用工作方式的用户纠正、重复摩擦或本体能力资产变更时使用。
---

# ontology-evolution

把真实工作中的摩擦变成可靠信号，把成熟信号沉淀为持久能力，并让改进安全落地。

主流程：**观察 → 诊断 → 路由 → 汇总 → 直接维护或提案交付**。主文件只保留决策规则和主流程；具体落地、命令和维护细节按需读取 references。

## Core contract

- 先找已有能力 owner，优先修正已有能力；只有没有自然 owner 时才新增能力。
- 提案本身不是实施授权。任何提案都必须等待用户批准后才能落地。
- 提案交付的批准、验收和交付由用户决定；直接维护按明确授权与适用验证执行。
- Wopal 负责主控与记录；Fae 负责实施；经用户确认的独立评审者负责评审；Maka 负责观察、分析和提案。

## Roles

| 角色 | 负责 | 不负责 |
|------|------|--------|
| **Maka** | 观察信号、积累证据、汇总成熟问题、按需写提案 | 观察期写提案；修改能力资产；落地 |
| **Wopal** | 识别信号、保持主任务推进、触发汇总；用户批准后主控落地 | 因 Maka 中间分析打断主任务；代替 Fae 实施 |
| **Fae** | 在指定工作区修改能力资产并完成验证 | 提交；编辑提案；推进阶段 |
| **独立评审者** | 按用户确认的安排完成评审；Rook 是可选人选 | 修复问题、替用户验收 |
| **用户** | 确认评审安排、批准提案、选择并完成验收、决定集成与交付 | — |

---

# Continuous session evolution

## What is worth observing

只有当一个事件可能说明“**以后再遇到类似情况，某项能力应该表现得不同**”时，才把它当作进化信号。典型来源：

- 用户纠正了 Agent 的判断、行为、流程或表达。
- 同类绕路、误判或重复劳动再次发生。
- 工具 / 环境失败暴露了稳定的错误假设。
- 已知经验仍没有稳定的能力 owner。
- 新做法明显优于现有方式，值得复用。

普通项目 bug、一次性网络故障、单个任务的业务事实，不因“出错”自动成为进化信号。

## How Wopal collaborates with Maka

运行环境支持子 Agent 时：

1. **按需启动并复用。** 一个逻辑会话优先复用同一个 Maka 子线程。
2. **只传必要证据。** 给问题、用户纠正、关键上下文、失败结果或有效模式，不默认复制整段父会话。
3. **主任务不停。** Wopal 发送信号后继续当前工作，不等待 Maka，也不把中间分析带回用户对话。
4. **收尾再汇总。** 主任务完成、会话准备结束，或用户明确要求进化总结时，Wopal 才要求 Maka `synthesize`。

没有可用子 Agent 协作时，Wopal 可在收尾时自己做一次同等汇总；不要为了模拟后台 Maka 增加持久化机制。

## Maka's observation and synthesis modes

### Observation

Maka 只诊断、归类、积累证据，不创建提案：

| 状态 | 含义 |
|------|------|
| `discard` | 偶发、已被现有能力正确覆盖，或没有复用价值 |
| `local` | 有价值，但只属于当前项目 / 空间 |
| `candidate` | 可能需要能力变化，但证据或 owner 尚未稳定 |
| `mature` | 证据已足够，可在汇总期考虑形成能力变化 |

`mature` 不等于立即写提案。观察期的目标是降噪、合并重复、补齐证据。

### Synthesis

只有 Wopal 明确要求 `synthesize` 时，Maka 才：

1. 合并同源 / 重复信号，淘汰弱证据和已被现有能力覆盖的问题。
2. 泛化成熟信号并检查局部或敏感信息污染。
3. 先确定能力 owner，再判断修正已有能力还是新增能力。
4. 判断该变化适合直接维护还是需要正式提案，并把建议交给用户；**未经用户明确确认，不创建提案**。零提案是有效结果。

## Capability routing

| 问题本质 | 优先 owner |
|----------|------------|
| Agent 的角色、职责、决策原则或长期默认行为不对 | Agent prompt |
| 只在某类场景触发的行为约束 | Rule |
| 一项工作“怎么做”、步骤、验证或工具使用方式不稳定 | Skill |
| 人类发给 Agent 的固定工作入口 / 指令契约需要变化 | Command |
| 缺少真实工具、运行时状态、自动化或系统集成能力 | Plugin / runtime owner |
| 能力本身没问题，但某类空间该不该装配它 | Assembly / archetype |
| 只属于当前项目或空间的事实、偏好、经验 | 项目 `AGENTS.md` / 空间 memory |

owner 交叉、边界不清或准备写正式提案时，读取 [`references/capability-routing.zh-CN.md`](references/capability-routing.zh-CN.md)。只有问题触及能力模型、加载生命周期或架构归属时，才回查相关 DESIGN。

---

# Writing an evolution proposal

提案的目的不是记录发生了什么，而是让同类情况下一次处理得更好。

## Decide whether a proposal is needed first

本体与普通项目采用同一判断标准：是否需要新增、改变或推翻设计决定，而非改动大小、资产类型或开发阶段。本体不使用 Issue。

- 既定设计内的修复、优化和说明维护，按用户明确授权直接实施、验证并同步受影响的文档；无需 Proposal、Plan 或 Flow Graph，用户另行安排评审时遵从。按本体 Git 指导准备工作区，明确授权的有限直接维护可在注册分支执行。
- 涉及设计决定的变更，用 `df-proposal` 确定并记录目标设计，按获批方案交付后同步现状 DESIGN。尚不明确是否改设计时先调查；观察信号不自动成案。同步、装配和贡献按各自授权办理。

## Generalize first

- 去掉绝对路径、项目 / 产品 / 客户名、会话 id、时间戳、提交哈希等局部细节。
- 保留真正决定能力行为的证据和约束。
- 检验标准：没见过当前空间的人也能理解并应用这条变化。

## Decide content ownership and assembly scope separately

先决定内容本身放在哪里：

- 只属于当前项目 / 空间的事实、偏好、经验 → 项目 `AGENTS.md` 或空间 memory。
- 需要长期保留和复用的正式 Agent / Skill / Rule / Command / Plugin → 进入本体能力池。

未跟踪的能力文件只是临时 working-tree 状态。完整能力一旦决定保留，就安全扩宽 sparse range 并提交到注册 Space 分支。

再独立决定正式能力如何装配：

- **类型默认装配**：写入 `assembly/archetypes/<type>.yaml`，同类型空间默认拥有。
- **空间本地装配**：类型默认没有，但当前空间需要 → `space-meta.include`。
- **空间本地排除**：类型默认有，但当前空间不要 → `space-meta.exclude`。

能力进入能力池，不自动意味着它必须进入某个类型装配单；装配范围是独立决定。

## Write it

得到写提案的明确确认后，加载 `df-proposal`，使用统一模板在本体仓库 `docs/proposals/` 写目标方案和可核验的验收。需要时写明能力归属和 Assembly Intent，不另设模板或阶段。新格式用 `wopal space proposal list/view` 查询，不要求已有 Flow Node；历史记录直接查原文，冻结归档不改。按 `dev-flow` 由用户确认是否安排方案评审、由谁来审；获批后才实施。

# Landing an approved proposal

主控按 `dev-flow` 公共交付 SOP 编排实施、记录 Flow Graph、独立评审及用户验收；获批 Proposal 的 `Delivery` 决定 Direct 或 Plan。本技能只拥有本体 Git 与装配操作的专业指导。实施由主控按获批范围协调；如委派，Fae 不提交、不写提案，也不写 Flow Graph 或验收记录。管理员授权的同步及贡献另行执行。

执行本体 Git 写入前先读 [本体 Git 操作指导](references/ontology-git.zh-CN.md)；仅建树/复用使用 `scripts/ontology-worktree.sh`。

# Maintaining ontology and space capabilities

本技能也负责本体 / 空间的维护入口，包括状态检查、同步、能力装配和上游贡献。

- 做 `space status/sync`、`ontology status/sync`、能力 add/remove或处理未跟踪路径保护时，读取 [`references/maintenance.zh-CN.md`](references/maintenance.zh-CN.md)。
- 创建、修改、重试或收尾上游 PR 时，再读取 [`references/contribution.zh-CN.md`](references/contribution.zh-CN.md)。
- 同步授权不等于 PR 发布、合并或删除授权；这些都是用户的独立决定。
- 已合并的贡献如果仍保留 contribution worktree 或分支，就还没有完成收尾：Agent 必须在同一次交互中主动报告残留并取得用户的清理决定后再结束。当前指令已经明确授权清理该 PR 时直接执行，不重复确认；普通同步仍然绝不隐含删除授权。

---

# Boundaries

- **Maka 只写提案。** 它的写入范围是 `docs/proposals/proposed/`，不能修改能力资产。
- **Wopal 主控，Fae 实施，用户确认评审安排。** 不自动上传或发布。
- `/wopal:evolve` 与 `/wopal:distill` 属于记忆进化循环；如果记忆沉淀要求改变本体能力，仍走本技能。
- `wopal/ontology-maintain` 只是本技能的薄触发入口，不另建一套协议。
- 能力实现在装配后的 `.wopal` 或其派生隔离工作树中；上游发布使用独立 contribution worktree。

# References

- 能力 owner 与路由边界：`references/capability-routing.zh-CN.md`
- 本体 / 空间维护：`references/maintenance.zh-CN.md`
- 上游 PR 创建、修订与收尾：`references/contribution.zh-CN.md`
- 装配 / 稀疏隔离背景：`docs/DESIGN-distribution.md`
