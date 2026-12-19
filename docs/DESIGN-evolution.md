# DESIGN — Evolution Loop

> **Status**: Active
> **Updated**: 2026-12-19
> **Parent**: `./DESIGN.md`（ontology overall design: Module Architecture section）
> **Parent Architecture**: `../../docs/products/wopal-space/DESIGN.md`
> **Parent Product**: `../../docs/products/wopal-space/PRD.md`

---

## Overview and Scope

进化闭环将会话中的纠偏和重复摩擦沉淀为观察，成熟后按是否改变设计分流为直接维护或提案交付。既定设计内按明确授权实施并验证；设计变更记录在提案中，经批准、实施、验收和交付后同步现状设计。Wopal 负责组织落地，Fae 负责实施，独立评审者由用户确认。

最重要的限制是：进化只在被测出价值时才发生，零提案是正常结果；能力内容与装配选择是两件事——内容进 Git 就算共享，某空间用不用由装配单和空间选择决定。

本文件拥有协作模型、自进化闭环、提案与实施状态边界、隔离与交付纪律、维护命令面与设计知识分层。装配字段归 `./DESIGN-assembly.md`，分发与加载归 `./DESIGN-distribution.md`，技能与命令形态归 `./DESIGN-capabilities.md`。

## Ontology Collaboration Model

Ontology 以「中央能力池 + 空间装配 worktree」模型承载能力演化。一个空间是能力池的一次**可写装配视图**：能力组合由装配单决定，能力内容在空间内可写可进化，进化通过 `space sync` 汇入用户级能力池。

### Layered Structure

两级仓库，职责单一：

- **本地中央仓库（`~/.wopal/ontologies/<source>/`，`local main` 分支）**：用户级稳定能力池；所有公共 `agents/`、`skills/`、`rules/`、`commands/`、`plugins/` 与类型装配单的唯一真相源。跟踪 upstream/main。
- **空间装配 worktree（`<space>/.wopal/`，`space/<name>` 分支）**：按空间装配单 sparse-checkout 物化的**真实可写文件**视图。Agent 在此正常修改与提交，无需空间外写权限。

类型语义由装配单承载，不设 `type/*` 分支层级。

### Core Rules

1. **local main 是能力唯一真相源**：共享能力不维护长期空间分叉版本；空间的独有提交是待集成的进化，不是第二套能力池。
2. **`space sync` 定序：先上行、后下行**：先汇入空间独有进化，再 fast-forward 到 local main 最新，最终两分支指向同一提交。
3. **正常推进一律 fast-forward**：空间分支必须可对齐时才能推进；有待集成提交时先集成，有未提交修改时先处理工作区。
4. **冲突在隔离临时 worktree（`$WOPAL_HOME/.worktrees/`）中处理**：整合成功才推进 live space 与 local main 引用；失败双方保持原状。
5. **更新/移除/集成前检查工作区状态**：CLI 以工作区事实为准，不单信 Git 命令退出码。
6. **机制安全，不设审批门控**：CLI 默认 dry-run 预览，`--confirm` 才落盘；agent 按用户意图直接执行 `--confirm`，不引入额外审批门控。安全保障由机制承担——隔离整合、ff-only、冲突即停、工作区检查——最坏结果是未发生变更，而非破坏工作区。`--dry-run` 是诊断工具，不是执行前门控。
7. **共享内容与空间选择正交**：共享资产的 Git 新增、修改、删除随提交上行；空间装配选择以完整能力或 `path:` 身份记录在空间根仓库，只决定当前空间物化范围。共享资产可只在一个空间挂载，其选择不阻止内容上行。
8. **显式选择**：装配命令和新增整项资产的进化集成能更改空间挂载选择；已装配资产的内部文件编辑保持 Git 内容语义。同步范围由当前装配单、能力/`path:` 级选择及临时游离文件保护重算；未跟踪内容只是 working-tree 事实，内部文件删除不触发本地卸载。
9. **本体变更按设计分流**：既定设计内获明确授权的修复、优化和维护直接实施并验证；设计变更须获批 Proposal。装配、同步和贡献按各自授权执行。

## Self-Evolution Loop

进化观察、提案撰写与落地分离：Wopal 在正常工作中识别可能具有复用价值的纠正、摩擦、失败和有效模式，按需复用同一个 Maka 子线程持续分析；Maka 在观察期只诊断、归类和积累证据，不立即产出提案。主任务完成或用户准备结束会话时，Wopal 才触发汇总；空间运行中产生的经验遵循防污染与隔离纪律：

```text
会话观察 → Maka 诊断归类 → 主控请求归纳 → 判断是否改变设计
  ├─ 既定设计内：明确授权 → 实施与验证 → 同步受影响文档
  └─ 设计变更：提案 → 确认评审安排 → 用户批准 → dev-flow 组织实施
       → 核对实施结果 → 用户验收 → 授权合入与主干验证 → 授权收尾
```

核心进化规则：

1. **观察与提案分离**：单次批评或失败先进入 Maka 的观察池，不立即形成提案；Wopal 不等待或向用户暴露 Maka 的中间分析。汇总后仍成立的成熟信号按是否改变设计分流为直接维护或提案，零提案是正常结果。
2. **提案与落地分离，且提案须经用户批准**：Maka 只编辑 `docs/proposals/proposed/`，Wopal 也可撰写。Wopal 按用户确认的评审安排和获批范围组织实施；评审与批准的规则归开发工作流。
3. **能力路由先于资产修改**：Maka 先判断问题应由哪个能力组件承载，优先修正已有 owner；只有现有组件都无法自然承载时才新增能力。产品 DESIGN 只在 owner 边界、加载机制或架构职责本身不清时按需读取。
4. **进化先落在空间侧，再经 `space sync` 汇入**：完成适用的验证与交付后，另经同步授权，才把空间提交整合进 local main。
5. **项目经验物理隔离**：属于当前项目特有的架构规范写入空间记忆或项目 `AGENTS.md`。空间选择可以只挂载当前空间所需的共享资产；尚未提交的新能力只是临时 working-tree 内容，决定保留后进入空间分支 Git。

进化粒度遵循严格的防污染纪律：项目/空间局部经验留在对应局部载体，类型经验作用于类型装配，只有高度抽象且经受反污染审查的通用资产才允许回流中央。

## Capability Evolution Workflow

`ontology-evolution` 负责观察、归纳、能力归属、装配和本体 Git 安全；`df-proposal` 负责统一格式及审批记录；`dev-flow` 按获批 Proposal 的 `Delivery` 组织本体 Direct 或 Plan 并记录 Flow Graph 交付事实，主控协调实施、用户确认的评审和验收。Coding 和 Content 装配同一组必要技能，缺依赖时先补装。本体和普通项目均按是否改变设计判断是否需要 Proposal，本体不开 Issue。既定设计内获明确授权的维护直接实施并验证，不登记 Flow Graph；装配、同步和贡献沿用各自授权。

### Decisions and implementation state

新决策存于本体仓库 `docs/proposals/{lifecycle}/{class}/`，随 Git 分发；统一 `proposed`、`approved`、`implemented`、`rejected`，归档冻结，查询只接受统一提案格式。实施不写 Stage 或 Task。CLI 的 `space proposal list/view` 不依赖交付节点。见[统一 Proposal 与本体进化流程](./proposals/implemented/process/2026-12-01-unify-proposal-flow.md)。

Flow Graph 记录 `pending` → `implementing` → `validating` → `done`、真实工作身份、评审版本、评审与验收事实及落地结果；返工退到 `implementing` 时清除旧结论。主控用 `space df create/update/remove/status` 操作，本体 Git 写入由原生 Git 完成；主控按公共交付 SOP 在空间根仓库提交 Graph 和 Plan 的关键里程碑。Graph 不控制流程，不签发授权，不运行 Git。同一本体 Git common dir 上只有新流程受管写入口工作；Plan 文档为 `wopal-plan/v1`，Task 定义和 `- [ ] Done` / `- [x] Done` 勾选进度归文档自身，交付节点状态归 Flow Graph。

### Isolation and validation

走 Proposal 的交付在注册 `space/<name>` 分支上先单独提交获批提案。默认用本体脚本从 HEAD 创建 `ontology/<space>/<slug>` 与 `.worktrees/ontology-<slug>`，继承注册树的稀疏范围。创建或复用隔离树只取已提交内容，允许注册树存在已暂存、未暂存和未跟踪内容，并原样保留这些内容及索引；新挂载目标必须完整且干净，HEAD、index、稀疏标记与磁盘一致。未完成 Git 操作、未解决的索引冲突、稀疏配置异常及目标占用仍拒绝；复用仅接受真实已有节点基线或完整创建 reflog，不用前移的 merge-base 猜测。部分失败报告步骤并保留现场。仅用户明确授权才在注册 `.wopal` 和分支直接实施，Graph 记录真实 `.wopal` 路径和开始时的基线；验收、验证与收尾仍按[开发工作流](./DESIGN-coding-workflow.md)办理。

范围外路径先扩宽后按名暂存，不清空 skip-worktree 位。验证若需要 `.wopal` 视图，先核对覆盖冲突及 tracked、staged、untracked、ignored、子仓库内容；安全释放占用，合并稀疏范围并验证新能力实际加载，验收后回注册分支。切换期间不合并、同步或贡献。

评审、验收、合入和收尾按[开发工作流](./DESIGN-coding-workflow.md)办理。squash 交付核对实际内容；保留历史时才检查源提交是否在目标分支历史中。负责合入的 Agent 在注册分支的实际落地提交上跑完整本地验证，并核对受影响的装配和物化结果。非隔离交付记录注册分支的实际提交，不另行合并。用户同意收尾且验证通过后才记 Graph `done`；写记录失败先核对 Git 和文档，只补写，不重复合并。

### Delivery Terminal

进化的交付终点由用户拍板：实施产物停留在空间分支，`space sync`（汇入 local main）与原生 Git/GitHub PR（回流上游）均由用户逐次决定，技能不内置自动上行。

贡献流程的操作规范由 `ontology-evolution` 技能单点拥有：分支 `contribute/<slug>`，slug 为 2–4 个英文词、最多 24 个字符；worktree 固定在 `<space-root>/.worktrees/ontology-contribute-<slug>/`，从创建保留到 PR 处理及授权清理结束。Agent 用 `git` 与 `gh` 创建、修复和收尾，正文说明原因、改动、文件与增删统计、范围依据及验证结果。

`ontology status` 合并本地/远端贡献分支与 worktree，按需查询对应 PR，区分未找到、查询失败、open、merged、closed 与身份歧义；不保存贡献记账文件。"已合并，待收尾"只是提示。`ontology sync` 只同步 main；Agent 取得用户删除授权后，核对合并回流、干净现场与分支 head 无额外提交，再精确清理对应资源。失败与不明状态保留现场。具体服务边界见 `../../projects/ellamaka/docs/DESIGN-wopalspace.md`。

加载链路相关改动以用户重启 ellamaka 后的加载结果作为验证标准。

## Maintenance and Distribution Command Surface

空间侧与 ontology 侧命令职责分离，语义稳定：

| 命令 | 方向 | 职责 |
|------|------|------|
| `space status` | — | 只读：refs 双向差异、稀疏健康、当前有效装配、本地选择（include / exclude）与未登记未跟踪文件 |
| `space sync` | 双向 | 先整合空间分支提交、再 fast-forward 下行；按当前装配事实重算范围，并在触及未跟踪路径前拒绝碰撞；CLI 默认 dry-run 预览，`--confirm` 落盘 |
| `space capability add/remove` | — | 无旗标：调整类型默认装配；`--local`：调整本空间装配。`add` 遇到当前 worktree 新建但尚未入池的完整能力时，先安全纳入空间分支共享内容，再完成对应装配 |
| `space proposal list/view`、`space df create/update/remove/status` | — | 只读提案查询与交付事实记录；本体 Git 写操作由主控处理 |
| `ontology capability list` | — | 只读：列出本体拥有的全部能力，供空间装配挑选 |
| `ontology sync` | 三角 | `upstream ⇄ origin ⇄ local main` 三步双向对齐（fork：origin/main merge 进 local → upstream/main merge 进同一 local 结果 → local push origin；clone 仅 origin/main → local），`ontology update` 为兼容别名 |
| `git` + `gh`（技能指导） | 上行 | 选取已验证的主题改动 → upstream PR（fork 模式）；一个 PR 复用一个分支/worktree |

**内容与挂载分界**：文件是否共享由是否进入本体 Git 决定，能力是否被某个空间使用由类型装配单和空间本地覆盖决定。`space capability` 无旗标调整类型默认装配，`--local` 调整当前空间的 `include` / `exclude`；新能力若已经在当前 worktree 创建，`add` 同时负责把完整资产安全纳入空间分支。显式卸载完整资产与共享删除其内容是不同操作。多空间目录删除与重命名以全部适用装配单的候选树引用完整性为门禁，详见 `./DESIGN-assembly.md`。

**未跟踪内容保护**：`space sync`和装配重算在第一个文件变更前计算会触及的精确路径集，并检查这些路径上的未跟踪内容。发生碰撞时拒绝执行并列出路径；未跟踪文件不会被自动暂存、删除或覆盖。决定保留的新能力先扩宽 sparse range并提交到空间分支，再参与正常同步。

`space sync` 由 CLI 默认 dry-run 预览、`--confirm` 落盘，agent 按用户意图直接执行，不设审批门控；`--dry-run` 保留为诊断用途，展示将集成、将更新与将纳入范围保护的清单。向上游贡献使用 fork 分支上的原生 Git/GitHub PR，clone 模式 `ontology sync` 塌缩为单向下行拉取。

`ontology capability list` 揭示本体拥有的全部共享能力。对已有共享能力，`space capability add/remove` 调整类型默认组合，`--local` 调整本空间挂载；对刚在当前 worktree 创建的新能力，`space capability add` 可以直接完成共享纳管与装配。若只想把能力放入共享池而不改变任何装配，使用普通本体提交即可。



## System Prompt Self-Evolution

提示词是核心资产。Maka 提炼改进建议，Wopal 按设计变更标准组织直接维护或获批提案交付，由 Fae 在授权工作区更新提示词文件；经授权同步至中央能力池。

## Design Knowledge Layering

WopalSpace 的设计知识按三层分工，避免细节错位和维护混乱：

| 文档 | 定位 | 内容 |
|---|---|---|
| 产品 DESIGN / PRD | 跨项目的稳定架构与产品意图 | 系统分层、子系统职责边界、"谁负责什么"、能力路线 |
| 项目 / 模块现状 DESIGN | 单个项目或模块已交付的设计真相 | 已交付能力、模块协作、契约与状态归属、生效业务规则与失败边界 |
| Proposal | 待定的目标规格与决定理由 | 提案状态下的目标契约、备选与取舍；已实施决定转为现在时记录 |

关系：

- 产品 DESIGN 回答"系统如何组成"；项目 DESIGN 回答"单个项目现在长什么样"；Proposal 回答"要改成什么、为什么"。
- 稳定契约只进项目 DESIGN，交付状态归 Flow Graph，任务拆解归 Plan。
- 产品 DESIGN 引用但不复制项目 DESIGN 细节；Proposal 引用但不复制现有契约，只写增量。
- 讨论中形成的决定在落地时沉淀进对应项目 DESIGN，决定理由留在 Proposal。

## Business Rules and Failure Boundaries

生效规则：

1. **提案不是实施授权**：任何提案都等用户明确批准后才落地；批准、验证、交付三个终点都归用户。
2. **观察与提案分离**：单次失败或批评先进观察池；零提案是有效结果，不为"有产出"硬凑提案。
3. **能力 owner 先于新资产**：优先修正已有 owner，只有现有组件都无法承载时才新增。
4. **按设计分流**：既定设计内按明确授权直接实施；改变设计时先取得本体 Proposal 的用户批准。不使用 Issue。
5. **防污染边界**：项目/空间局部经验留在局部载体，只有通过反污染审查的通用资产才回流中央。
6. **进度只在 Graph**：Proposal 保存决定；走 Proposal 或 Plan 的实施里程碑由 Flow Graph 记录。
7. **评审由用户安排**：主控按[开发工作流](./DESIGN-coding-workflow.md)确认评审安排和候选版本；工具不能如实登记的例外留在验证阶段，不伪造结论。
8. **交付不由流程自动完成**：`space sync` 与上游 PR 都是用户逐次决定的独立动作。

失败与恢复：

| 失败 | 表现 | 恢复 |
| --- | --- | --- |
| 状态跳跃或非法回退 | `space df` 拒绝并保留有效快照 | 根据当前状态核对真实证据再推进 |
| 稀疏范围外无法暂存 | Git 原生拒绝范围外文件 | 先扩宽稀疏范围，再按名暂存 |
| skip-worktree 位被批量清除 | 全量暂存会把范围外文件记为删除 | 用 `sparse-checkout reapply` 恢复索引，通过扩展装配调整范围 |
| 同步遇到未跟踪路径碰撞 | 首个文件变更前停止并列出路径 | 保留则先纳管提交，否则移走或删除 |
| 合并冲突 | 冲突即停，双方保持原状 | 在隔离 worktree 中由用户决定保留哪边 |
| 隔离 worktree 丢失 | 保留源分支及真实交付证据 | 排除占用后按已核实的原始基线复用；证据缺失则停下 |
| Graph 更新失败 | Git 或交付动作成功但 Graph 未更新 | 先核对真实 Git 与文档事实，再补记录，不伪造回滚 |

已知边界：

- 克隆模式不向上游贡献，`ontology sync` 塌缩为单向下行拉取。
- 本体不自动向上游推送；贡献、清理与分支删除都需单独授权。
