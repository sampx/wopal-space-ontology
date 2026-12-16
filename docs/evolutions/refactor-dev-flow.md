# refactor-dev-flow

## Metadata

- **Type**: refactor
- **Project Path**: .wopal
- **Created**: 2026-12-01
- **Stage**: draft
- **Approved**: 2026-12-10 — Sam
- **Authorized scope**: 在本体项目内交付本提案规定的统一开发 SOP、项目级 Issue、Plan 指南及旧流程退出；不包含 CLI 或 Ellamaka 项目实施。
- **Delivery**: direct
- **Mode**: (none)
- **Worktree**: (none)
- **Branch**: (none)
- **Base Commit**: (none)
- **Final Commit**: (none)

用户已批准采用 Direct。批准记录在 Metadata 的 `Approved`、`Authorized scope`、`Delivery`，`Stage: draft` 只是旧格式残留，不代表未批准；迁入新格式时保留本次批准，不重复批准相同设计。

## Scope Assessment

- **Complexity**: High — 本体多技能契约联动。
- **Confidence**: Medium — 方向已确认，尚待前置 CLI 交付与具体技术接口验证。

## Goal

保留并精简 dev-flow 为唯一开发组织入口，扩展 6 已建立的公共交付 SOP，统一普通项目和本体 Proposal 的 Direct/Plan 实施；Graph 记录进度，退出旧 Python 生命周期。

## Technical Context

### Problem

dev-flow 的 Plan 同时承担任务组织、批准、实施状态、工作树、集成、验收及归档，导致 Proposal 已批准后仍重复审批，同一共享 Delivery 的多个 Plan 被逐个验收，Plan Graph 的依赖可能与共享交付完成门槛形成死锁。大量 Python 代码和模板只服务于这套重复状态机。

### Design Basis

- [开发工作流总提案](../../../docs/products/wopal-space/proposals/proposed/architecture/2026-11-20-development-governance.md)、[统一开发流程与公共 SDK](../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-12-02-unify-development-flow.md)、[统一 Proposal 与本体进化](../proposals/implemented/process/2026-12-01-unify-proposal-flow.md)、[CLI 接入统一开发流程 SDK](../../../projects/wopal-cli/docs/proposals/implemented/architecture/2026-12-02-integrate-development-flow-sdk.md) 是目标约束；本提案在子提案 5、6 完成后实施。
- [当前开发工作流](../DESIGN-coding-workflow.md)、[dev-flow](../../skills/dev-flow/SKILL.md)、[Graph 规则](../../skills/dev-flow/references/active-plan-graph.md) 记录旧机制的真实职责。旧草稿的底层 Git 安全、详细任务组织、并行写集、来源授权、旧 Phase 清理目标继续有效，但旧 Plan 状态机与 Graph 节点定义不再是实施目标。
- 继承已交付的文档、提案、实施评审及完整交付基线规范。旧历史 Plan 与已归档 Proposal 不批量迁移。

### Target design

#### One workflow owner

dev-flow 是主 Agent 的唯一统一开发流程入口。SKILL.md 只保留场景识别、授权边界和参考导航，按需加载公共交付 SOP、Issue/Proposal/Plan 的实施路径、Issue 创建与管理、Plan 创建与组织指导。6 已建立本体 Direct 所需公共 SOP，本提案扩展而不复制。取消 df-plan、df-issue 独立技能方案，不新增流程技能。探索性的提案形成与优化归 df-proposal，本体进化观察与形成归 ontology-evolution；Plan/Issue 创建与分析仍由 Agent 推理，指南提供规范而非强制线性脚本。df-implement 只负责实施质量，主 Agent 或受委派 Agent 均使用，不负责控制流程；独立评审归 df-proposal-review 与 df-implement-review。

普通项目开始实施前检查现行设计、来源及授权。Issue 本身不能授权设计变更，需改变设计时返回 df-proposal。明确用户授权后既定设计内可 Direct；获批 Proposal 的 Delivery 决定 Direct/Plan；Plan 的两个入口为获批 plan 模式 Proposal（可无 Issue）或用户明确授权采用 Plan 的普通项目 Issue。本体 bug fix 与进化只从获批本体 Proposal 触发，不用 Issue。不能由未批准、已实施、被拒绝、归档或 direct 的 Proposal 创建新的 Plan 实施授权。

#### Project-owned Issue

Issue 归目标普通项目自身的 GitHub repo，不再在空间根 repo 集中管理，不以 project/* 标签路由。先解析注册项目、实际 Git remote 与完整仓库身份；多 remote 歧义、非 GitHub、权限不足时报告并停止写入，不回退空间根仓库。查询使用 `wopal space issue list/view`；创建、编辑、关闭、合并整理及经授权删除由 Agent 按 Issue 指南调用原生 gh（显式 repo），不得建设重复 CLI/SDK 写操作。保持现有适用的标题、类型、内容和管理规范；标签仅为该 repo 本身语义。跨项目同号不混淆，Plan/Graph 记录 host/owner/repo + number，关联只指向实际 Issue，不复制权威状态。旧空间 Issue 保留原身份与追溯链接，默认不自动转移、重编号、删除或关闭；需要迁移时另行明确授权并核对 GitHub 实际结果。实际交付后按用户授权与既有约定更新/关闭 Issue；部分交付、失败或尚有剩余范围不误关闭。Issue 维护失败报告实际 Git 与 Graph 状态，重试 Issue 操作不重复集成。

#### Plan and Task

Plan 创建、优化、任务拆分与并行组织由 dev-flow 按需指南指导。Plan 路径、保留位置、显式 `Format: wopal-plan/v1`（顶层列表元数据区 `Format`/`Project ID`/`Source`/`Design Source`、围栏代码块跳过、`### Task <id>: <title>` 与 `- [ ] Done`/`- [x] Done` 勾选语法）按子提案 4 的确定性解析合同实现模板与校验；不自建第二套查询格式。每份 Plan 只描述一个项目的实施组织与 Task：目标、设计依据、上下文、接口、约束、验证、顺序/依赖和并行写集。精简模板，去除重复目标设计、逐 Plan 验收、实施状态、Git 交付字段与过程流水；保留具体执行指导及机械校验、必要方案质量审查。已批准范围不重复批准设计，越界返回 Proposal 或用户授权。Agent 直接编辑文档，CLI 仅 `plan list/view`，不增加 CRUD；Proposal 同样 `proposal list/view`，生命周期归 df-proposal。Task 定义、稳定 ID 与勾选进度均归 Plan 文档自身，交付节点状态、目标分支、工作区、依赖与里程碑归 Flow Graph；Direct 无 Plan/Task，不编造进度。多 Plan 共享交付归同一节点，节点内部顺序由 Task 表达，跨节点依赖仅真实交付；group 只组织目标。Plan 收尾保留必要追溯，不建额外状态或历史数据库。

#### Common delivery SOP

主 Agent 根据实际来源建立 `df create` 节点，准备实施工作区，使用 `df update` 记录 `targetBranch`、`worktree` 与 `implementing`；`worktree.relativePath` 记录实际工作目录——隔离实施为 `.worktrees/<单层目录名>`，经用户明确授权的非隔离实施为本节点 `projectId` 的真实注册目录（本体为 `.wopal`），不虚构不存在的隔离路径；按 Direct 或 Plan 组织实施并在 Plan 文档自身勾选 Task 完成状态；提交并记录 `reviewCommit` 后进入 `validating`，完成完整基线的独立实施评审和实际用户验收。默认验收后合并；经明确用户授权可先合并后验收（`reviewCommit` 仍锚定工作分支上的源提交）。评审结论（`reviewResult`）、用户验收（`userAcceptance`）与正式交付落地（`delivery`）独立记录，不以离线 JSON 伪造人工授权凭证；返工退回 `implementing`，或交付范围与工作身份发生变化（`reviewCommit`、`targetBranch`、`planIds` 集合增删、`worktree` 的 branch/baseCommit/relativePath）时，必须清除旧评审与验收结论并重新验证，不由工具编排。默认隔离工作树，主分支直改、已有工作树复用及保留历史须明确选择；普通项目 Git、worktree、squash（默认）或保留历史、PR 使用既有原生工具和 git-worktrees，不默认 push，不自动 stash/reset 或覆盖脏区。明确 PR 授权才执行 PR 路径。目标分支变化或冲突需核对实际合并结果并重验受影响范围。普通项目与本体均复用公共质量门禁；本体 Git 操作使用子提案 6 交付的 `ontology-evolution` 指导与脚本加原生 Git，保持 Fork/Clone 和同步/贡献的独立权限。

#### Git discipline in the common SOP

公共交付 SOP 承载本体与普通项目共用的 Git 纪律，写成原则、禁区与停下条件，不写成命令流水线：

1. **写前确认**：任何写入前先确认目标 ref 就是预期分支、工作区与 index 状态已知、没有他人未提交改动落在本次写集内；不满足即停下汇报，不自行 stash、reset 或覆盖。
2. **禁区**：禁止 `git reset --hard`、`git clean -fd`、`git checkout -- .`、未经用户授权的 `git stash`、`git push --force` 与历史改写；普通项目与本体仓库均适用。稀疏检出相关的禁区由 `ontology-evolution` 的本体指导补充。
3. **最小写集**：只暂存并提交本次任务拥有的路径；不因"顺手清理"提交无关改动，不把临时文件、构建产物或凭证纳入提交。
4. **事后验证**：命令无报错不等于成功；合并、提交、切换之后核对实际 ref 位置、`git status` 与目标文件内容。
5. **停下问用户**：出现合并冲突、预期之外的提交或分支推进、需要丢弃未合并提交、需要删除分支或工作树、需要动共享仓库或推送时，一律停下汇报并由用户拍板；冲突不自动选边。
6. **合并不等于可分发**：经用户授权先合并后验收时，合并产生的是普通 Git 提交，同步按真实分支历史计算待集成内容、不区分是否已验收。因此先合并后验收期间，普通同步授权不自动覆盖这些未验收内容，是否允许同步由用户明确决定。

本体在此之上叠加稀疏范围、装配引用完整性、验证视图切换与工作树清理的专有约束，由子提案 6 的 `references/ontology-git.md` 承载；公共 SOP 不重复其细则，只要求进入本体仓库操作前先读那份指导。合并结果按实际内容验证：squash 交付不依赖提交祖先关系，也不因命令成功就删除源分支。

用户验收通过后，本体隔离交付在正式合并前先在隔离源分支完成 `df-proposal` 提案迁移/合并与 `dev-doc-master` 现状 DESIGN/GLOSSARY/工程规则收尾提交，再执行正式合并；普通项目随交付同批完成文档收尾，主控记录评审、用户验收与实际 `delivery` 落地结果后更新 `done`，安全清理并 `df remove`。同一节点只一次完整交付；单 Plan/Task 完成不等于整个 Proposal 完成。Graph 写失败先核对 Git、文档及证据再补记录，不重复合并；安全检查失败保留现场并报告。用户明确放弃实施才移除未完成节点（`reason:"abandoned"`），不能伪造 `done` 或解除未满足下游依赖，工作产物保留/清理另由用户决定，已落地提交不自动回滚。放弃整项未交付 Proposal 则由 df-proposal 处理 rejected；部分交付保全已落地决定和证据。DF 四命令只做数据管理，CLI 不编排任一流程步骤、不操作普通 Git、不写 Issue/Plan/Proposal。

#### Rule and documentation closeout

保留 dev-flow，精简 SKILL.md 和参考导航，更新 Plan/Task 模板、Issue 指南与真实命令契约，移除旧 Phase/GAPS/目标态 DESIGN/Product/Phase 成对字段等不再适用的前置。同步 coding-workflow、实际消费者、Agent 权限、archetype/include/exclude、空间规则与生成模板、现状 DESIGN 及技能说明。Git 规则仅负责 Git 规范；Issue 规范归 dev-flow 的 Issue 指南，避免双份约束。保持灵活装配，不按空间类型复制工程技能。并行任务保护独立写集和共享文档，主控统一评审和交付。 删除旧生命周期字段的校验依赖并以新版 Plan 格式、真实来源与稳定 Task ID 规则替换；检查本体内全部真实 CLI JSON 消费者以使用 5 的普通输出，不复制 SDK 契约或旧机器协议。

#### Safe replacement

切换前核对 4、5、6 真实交付、旧 Graph、存量 Plan、工作树、refs 与交付记录，确认自 6 的切换窗口起旧工作流已暂停、无双轨写入；7 自身走已交付的新本体 Direct，由 6 交付的 `ontology-evolution` 指导与脚本加原生 Git 落地。

#### 实施前先把本提案归一到新格式

本提案当前仍是旧格式进化草稿。它与 P6 的关键区别在于：P6 交付完成后，本提案的前置条件（新 Proposal 规范、df-proposal、本体 Direct SOP、DF 命令）已经全部可用。因此本提案不允许在实施期间继续跑旧状态机，也不允许直接按草稿动手。

实施顺序固定为：

1. **先迁移**：前置 4、5、6 实际交付并可用后，用新 df-proposal 规范把本提案的目标设计迁入本体仓库新路径 `docs/proposals/{lifecycle}/{class}/`，按新骨架整理为正式 Proposal，保留本次 `Approved`、`Authorized scope` 与 `Delivery: direct`；核验迁移及尚未覆盖的衔接调整，不对相同设计重复请求批准。旧 `docs/evolutions/refactor-dev-flow.md` 不再作为活动权威，迁移时保全记录并按适用规则处理。
2. **再实施**：以迁移后的正式 Proposal 为唯一目标权威，走 6 已建立的本体 Direct 公共 SOP，用 `wopal space df` 建交付节点并记录四状态，Git 操作按 `ontology-evolution` 的 `references/ontology-git.md` 与 `scripts/ontology-worktree.sh` 执行。
3. **最后归档**：完整交付与用户验收通过后，按新 Proposal 生命周期迁入 `implemented/`，同步现状 DESIGN 与入链。

迁移前不得开始实施；迁移本身属于前置交付验收通过后的收尾动作，不得提前改写本文件正文充当新格式。

#### 本提案的正式归档位置

与 P6 不同，本提案最终以规范化后的新 Proposal 形式存在，归档到 `docs/proposals/implemented/architecture/`。旧的 `docs/evolutions/` 目录在本提案迁移后只保留历史记录，不再承载活动提案。新机制交付后，Agent 按新格式手工整理需要继续的旧任务，核对真实来源授权、Task、工作树、Git 版本和证据，再以新 Graph 登记；无法证实的进度或验收不沿用。保留未转换的原始记录和工作成果，不自动清理、不双写。旧 Graph 经核对后退出跟踪，唯一运行态为新 Flow Graph。删除旧 Python 生命周期、手工 Graph 管理、旧进度写入及其专用测试；按实际调用者逐项核对保留工具与废弃脚本的边界，在本提案正式完善时给出退留清单及校验入口；保留/精简 Plan 文档校验、Task 指导和仍使用的底层工具，不整体翻译 Python，不删除 dev-flow 技能。切换协调单位是共享同一本体 Git 仓库（同一真实 Git common dir）的全部受管写入入口：同一仓库下的空间一起停用旧写入口，不允许新旧入口同时写同一本体；不同本体仓库各自决定升级时间，不增加旧格式适配或自动转换功能。SDK/API 缺口返回 Ellamaka owner，CLI 缺口返回 CLI owner，不在技能重建程序业务。切换失败保全现场，不用旧工具修改新状态。

## In Scope

- 本体仓库内上述目标设计及相应技能、规则、模板、校验、测试、权限和现状设计。
- 使用已交付 CLI 能力进行真实隔离验证，确保跨项目契约一致。

## Out of Scope

- Wopal CLI 项目的源码与测试改造，归其独立子提案。
- 改变空间装配模型、Workbench、Scheduler、批量迁移历史记录。

## Affected Files

| Component | Files | Operation | Role |
|---|---|---|---|
| Ontology skills and rules | `skills/`、`rules/` 及实际消费者 | modify | 本体工作流契约 |
| Ontology docs | `docs/DESIGN-*.md` 及实际关联规则 | modify | 同交付记录真实现状 |

## Assembly Intent

| Ref | Scope | 理由 |
|---|---|---|

## Acceptance Criteria

### Agent Verification

1. [ ] 通过真实授权场景验证普通 Issue/Proposal/直接授权及本体 Proposal 的入口分流；本体无 Issue，Plan 两个合法来源与拒绝条件正确，既定设计内无重复批准。
2. [ ] 实际项目 Issue list/view 与原生 gh 写操作使用正确 repo，同号不混淆，不回退空间根仓库；旧 Issue 不自动迁移/删除，部分交付不误关闭；权限/网络/歧义失败明确报告。
3. [ ] Plan/Task 可真实指导顺序与并行实施，Task 勾选进度唯一来自 Plan 文档自身，交付节点状态唯一来自 Flow Graph；Direct 无虚构 Task。多个 Plan 共享一次评审、验收与合并，跨节点依赖无死锁；放弃不伪造 done 或放行未完成前置。 已知头部字段（`Format`、`Project ID`、`Source`、`Design Source`）重复、跨项目 Proposal 来源、本体 Plan 使用 Issue 来源均报 `PLAN_FORMAT_INVALID`，解析器不择一取值；SDK 解析与本提案交付的 Plan 文档校验器结果一致。
4. [ ] 主控使用统一 SOP、四项 DF 操作与原生 Git/工作树完成真实闭环，本体部分使用 6 交付的 `ontology-evolution` 指导与脚本；DF 无工作流和 Git 副作用；默认先验收后合并（本体先在源分支完成收尾提交再正式合并）、squash、不自动 push，显式例外与安全清理成立；Graph/文档/Issue 部分失败不重复合并或丢失他人内容。 交付范围或工作身份变化（`reviewCommit`、`targetBranch`、`planIds` 集合增删、`worktree` 的 branch/baseCommit/relativePath）时旧评审与验收结论必须一并清除并重新验证，保留任一旧结论即被拒绝；仅改标题或调整 Plan ID 顺序不失效。 普通项目与本体各验证隔离实施与非隔离实施四种场景均能完成四状态闭环，不虚构路径、不跳过 `implementing`、不降低工作区互斥要求。 先合并后验收期间，普通同步授权不自动覆盖未验收内容，是否允许同步由用户明确决定。
5. [ ] 新 Plan 无旧 Phase/GAPS 等前置；历史原样保留，存量由 Agent 在新机制交付后手工转换；旧 Python 状态机与 Graph 旧写入实际退出，保留有价值的工具及回归。 新版 `wopal-plan/v1` 头部元数据语法、Task ID、`- [x] Done` 勾选统计与查询一致，历史旧格式共存列表跳过、点查明确报不支持；检查旧 CLI 协议无实际消费者。
6. [ ] dev-flow 唯一入口按需加载 SOP 和 Plan/Issue 指南，不新增 df-plan/df-issue；df-proposal 更名引用、实际装配、权限、主/子 Agent 边界、Git 规则与技能职责一致，真实场景验证及文档门禁通过。 公共 SOP 的 Git 纪律六块经真实场景验证：写前确认目标 ref 与脏改动、`reset --hard` / `clean -fd` / `checkout -- .` / 未授权 `stash` / `push --force` 被拒绝、最小写集、事后核对实际 ref 与状态、冲突与意外推进与需丢弃或删除或推送时停下由用户拍板且不自动选边、先合并后验收期间同步需用户单独决定；进入本体仓库前要求先读 6 的 `references/ontology-git.md`。
7. [ ] 基于 4、5、6 真实可用版本验证普通项目及本体 Direct/Plan；本体 Git 操作由 6 的指导与脚本加原生 Git 承担，Fork/Clone 权限不退化，现状 DESIGN 与完整交付评审通过。 切换协调单位为共享同一本体 Git 仓库的全部受管写入入口，同一仓库下不出现新旧入口同时写。Workbench/Scheduler 不在本轮范围。
8. [ ] 实施前本提案已被迁移为 `docs/proposals/{lifecycle}/{class}/` 下的正式 Proposal 并完成独立方案评审与用户批准，实施记录进新 Flow Graph；旧 `docs/evolutions/refactor-dev-flow.md` 不再作为活动权威，最终交付归档至 `docs/proposals/implemented/architecture/`。未迁移即开工视为不满足本条。

### User Validation

用户验证最终加载的技能行为与完整交付，具体环境和操作入口在前置 CLI 版本确定后补齐，不将未验证的命令写成可用事实。
- [ ] The user has validated the behavior above and confirmed the result.

## Implementation

本草稿保留当前旧本体提案的模板外壳，仅用于过渡期草稿的结构兼容。用户已批准本提案采用 Direct；实施前按「实施前先把本提案归一到新格式」迁入新路径，迁移时保留既有批准，不重复批准相同设计，不以以下 Task 或 Stage 作为新机制的权威。本提案自身可用的路径是 6 已交付的本体 Direct 与本体 Git 指导；不使用待本提案交付的新 Plan 机制来实施自身。AC#8 是主控层面的开工前置，不归任何 Task 验证。

### Task 1: 精简 dev-flow 与统一 SOP

**Verification Intent**: AC#1–3、5、6
**Behavior**: 扩展公共 SOP（含 Git 纪律六块）、项目级 Issue 与 Plan/Task 指南；Graph 单点记录状态，原生工具负责普通 Git/gh，实施质量技能不负责控制流程。
**Pre-read**: 本提案目标设计、总提案、前置 CLI 的实际已交付接口、适用技能与本体规范。
**Design**: 遵循已确认目标；未确定接口返回设计讨论。
**TDD**: true
**Changes**: 本体仓库内对应行为的实际所有者。
**Verify**: 真实隔离 CLI/Git/Runtime 工作流、Plan/Issue 回归和适用文档门禁；具体验证入口待前置接口确定。
**Done**:
Task output: (实施后填写)
Files touched: (实施后填写)
- [ ] The implementation agent has completed all development and verification steps above.

### Task 2: 安全退出旧开发流程

**Verification Intent**: AC#4–7
**Behavior**: 全部消费者切换至精简 dev-flow 和 DF，退出旧 Python 状态机、旧 Graph 维护及旧模板，保留必要工具；解耦 Git/Issue 规则、更新权限与装配。
**Pre-read**: 本提案目标设计、总提案、前置已交付接口、适用技能与本体规范。
**Design**: 遵循已确认目标；未确定接口返回设计讨论。
**TDD**: true
**Changes**: 本体仓库内对应行为的实际所有者。
**Verify**: 真实隔离 CLI/Git/Runtime、装配及工作流回归，具体验证入口待前置接口确定。
**Done**:
Task output: (实施后填写)
Files touched: (实施后填写)
- [ ] The implementation agent has completed all development and verification steps above.

## Delegation Strategy

| Wave | Task | Executor | Depends on | Why delegated |
|---|---|---|---|---|
| 1 | Task 1 | Wopal 主控 | 前置 CLI 接口已验证 | 精简 dev-flow 并接入 DF |
| 2 | Task 2 | Wopal 主控 | Task 1 | 安全退出旧流程 |

## Delivery

待前置 4、5、6 实际可用后，先把本文按新版 Proposal 规范迁移为新路径下的正式 Proposal，保留本次批准，再实施；Plan 路径在本提案交付后启用。本提案最终归档至 `docs/proposals/implemented/architecture/`。只交付本体项目，不修改其他项目；空间同步和贡献分别授权。
