# refactor-dev-flow

## Metadata

- **Type**: refactor
- **Project Path**: .wopal
- **Created**: 2026-12-01
- **Stage**: draft
- **Mode**: (none)
- **Worktree**: (none)
- **Branch**: (none)
- **Base Commit**: (none)
- **Final Commit**: (none)

## Scope Assessment

- **Complexity**: High — 本体多技能契约联动。
- **Confidence**: Medium — 方向已确认，尚待前置 CLI 交付与具体技术接口验证。

## Goal

保留并精简 dev-flow 为唯一开发组织入口，扩展 6 已建立的公共交付 SOP，统一普通项目和本体 Proposal 的 Direct/Plan 实施；Graph 记录进度，退出旧 Python 生命周期。

## Technical Context

### Problem

dev-flow 的 Plan 同时承担任务组织、批准、实施状态、工作树、集成、验收及归档，导致 Proposal 已批准后仍重复审批，同一共享 Delivery 的多个 Plan 被逐个验收，Plan Graph 的依赖可能与共享交付完成门槛形成死锁。大量 Python 代码和模板只服务于这套重复状态机。

### Design Basis

- [开发工作流总提案](../../../docs/products/wopal-space/proposals/proposed/architecture/2026-11-20-development-governance.md)、[统一开发流程与公共 SDK](../../../projects/ellamaka/docs/proposals/proposed/architecture/2026-12-02-unify-development-flow.md)、[统一 Proposal 与本体进化](enhance-proposal-flow.md)、[CLI 接入统一开发流程 SDK](../../../projects/wopal-cli/docs/proposals/proposed/architecture/2026-12-02-integrate-development-flow-sdk.md) 是目标约束；本提案在子提案 5、6 完成后实施。
- [当前开发工作流](../DESIGN-coding-workflow.md)、[dev-flow](../../skills/dev-flow/SKILL.md)、[Graph 规则](../../skills/dev-flow/references/active-plan-graph.md) 记录旧机制的真实职责。旧草稿的底层 Git 安全、详细任务组织、并行写集、来源授权、旧 Phase 清理目标继续有效，但旧 Plan 状态机与 Graph 节点定义不再是实施目标。
- 继承已交付的文档、提案、实施评审及完整交付基线规范。旧历史 Plan 与已归档 Proposal 不批量迁移。

### Target design

#### One workflow owner

dev-flow 是主 Agent 的唯一统一开发流程入口。SKILL.md 只保留场景识别、授权边界和参考导航，按需加载公共交付 SOP、Issue/Proposal/Plan 的实施路径、Issue 创建与管理、Plan 创建与组织指导。6 已建立本体 Direct 所需公共 SOP，本提案扩展而不复制。取消 df-plan、df-issue 独立技能方案，不新增流程技能。探索性的提案形成与优化归 df-proposal，本体进化观察与形成归 ontology-evolution；Plan/Issue 创建与分析仍由 Agent 推理，指南提供规范而非强制线性脚本。df-implement 只负责实施质量，主 Agent 或受委派 Agent 均使用，不负责控制流程；独立评审归 df-proposal-review 与 df-implement-review。

普通项目开始实施前检查现行设计、来源及授权。Issue 本身不能授权设计变更，需改变设计时返回 df-proposal。明确用户授权后既定设计内可 Direct；获批 Proposal 的 Delivery 决定 Direct/Plan；Plan 的两个入口为获批 plan 模式 Proposal（可无 Issue）或用户明确授权采用 Plan 的普通项目 Issue。本体 bug fix 与进化只从获批本体 Proposal 触发，不用 Issue。不能由未批准、已实施、被拒绝、归档或 direct 的 Proposal 创建新的 Plan 实施授权。

#### Project-owned Issue

Issue 归目标普通项目自身的 GitHub repo，不再在空间根 repo 集中管理，不以 project/* 标签路由。先解析注册项目、实际 Git remote 与完整仓库身份；多 remote 歧义、非 GitHub、权限不足时报告并停止写入，不回退空间根仓库。查询使用 `wopal space issue list/view`；创建、编辑、关闭、合并整理及经授权删除由 Agent 按 Issue 指南调用原生 gh（显式 repo），不得建设重复 CLI/SDK 写操作。保持现有适用的标题、类型、内容和管理规范；标签仅为该 repo 本身语义。跨项目同号不混淆，Plan/Graph 记录 host/owner/repo + number，关联只指向实际 Issue，不复制权威状态。旧空间 Issue 保留原身份与追溯链接，默认不自动转移、重编号、删除或关闭；需要迁移时另行明确授权并核对 GitHub 实际结果。实际交付后按用户授权与既有约定更新/关闭 Issue；部分交付、失败或尚有剩余范围不误关闭。Issue 维护失败报告实际 Git 与 Graph 状态，重试 Issue 操作不重复集成。

#### Plan and Task

Plan 创建、优化、任务拆分与并行组织由 dev-flow 按需指南指导。Plan 路径、保留位置、显式 Format: wopal-plan/v1、项目 ID、来源定位串、必要元数据及稳定 Task ID 按子提案 4 的查询合同实现模板与校验；不自建第二套查询格式。每份 Plan 只描述一个项目的实施组织与 Task：目标、设计依据、上下文、接口、约束、验证、顺序/依赖和并行写集。精简模板，去除重复目标设计、逐 Plan 验收、实施状态、Git 交付字段与过程流水；保留具体执行指导及机械校验、必要方案质量审查。已批准范围不重复批准设计，越界返回 Proposal 或用户授权。Agent 直接编辑文档，CLI 仅 `plan list/view`，不增加 CRUD；Proposal 同样 `proposal list/view`，生命周期归 df-proposal。Task 定义及稳定 ID 归 Plan，进度归 Graph；Direct 无 Plan/Task，不编造进度。多 Plan 共享交付归同一节点，节点内部顺序由 Task 表达，跨节点依赖仅真实交付；group 只组织目标。Plan 收尾保留必要追溯，不建额外状态或历史数据库。

#### Common delivery SOP

主 Agent 根据实际来源建立 `df create` 节点，准备实施工作区，使用 `df update` 记录 implementing、工作区和 Git 基线；按 Direct 或 Plan 组织实施、验证与进度；进入 validating 后完成完整基线的独立实施评审和实际用户验收。默认验收后集成；经明确用户授权可先集成后验收。评审、验收、集成授权及 Git 实际结果是独立事实，关联候选版本，变更使旧证据失效；返工由主控记录回 implementing，不由工具编排。默认隔离工作树，主分支直改、已有工作树复用及保留历史须明确选择；普通项目 Git、worktree、squash（默认）或保留历史、PR 使用既有原生工具和 git-worktrees，不默认 push，不自动 stash/reset 或覆盖脏区。明确 PR 授权才执行 PR 路径。目标分支变化或冲突需核对实际集成候选并重验受影响范围。普通项目与本体均复用公共质量门禁，本体仅将特定 Git 操作替换为子提案 4、5 已交付的专用工具，保持 Fork/Clone 和同步/贡献的独立权限。

完整交付后 df-proposal 负责提案迁移/合并收尾，dev-doc-master 与实施技能同步实际 DESIGN/GLOSSARY、工程规则；主控记录实际集成提交、用户验收和必要文档收尾后方可更新 done，安全清理并 `df remove`。同一节点只一次完整交付；单 Plan/Task 完成不等于整个 Proposal 完成。Graph 写失败先核对 Git、文档及证据再补记录，不重复集成；安全检查失败保留现场并报告。用户明确放弃实施才移除未完成节点，不能伪造 done 或解除未满足依赖，工作产物保留/清理另由用户决定，已落地提交不自动回滚。放弃整项未交付 Proposal 则由 df-proposal 处理 rejected；部分交付保全已落地决定和证据。DF 四命令只做数据管理，CLI 不编排任一流程步骤、不操作普通 Git、不写 Issue/Plan/Proposal。

#### Rule and documentation closeout

保留 dev-flow，精简 SKILL.md 和参考导航，更新 Plan/Task 模板、Issue 指南与真实命令契约，移除旧 Phase/GAPS/目标态 DESIGN/Product/Phase 成对字段等不再适用的前置。同步 coding-workflow、实际消费者、Agent 权限、archetype/include/exclude、空间规则与生成模板、现状 DESIGN 及技能说明。Git 规则仅负责 Git 规范；Issue 规范归 dev-flow 的 Issue 指南，避免双份约束。保持灵活装配，不按空间类型复制工程技能。并行任务保护独立写集和共享文档，主控统一评审和交付。 删除旧生命周期字段的校验依赖并以新版 Plan 格式、真实来源与稳定 Task ID 规则替换；检查本体内全部真实 CLI JSON 消费者以使用 5 的普通输出，不复制 SDK 契约或旧机器协议。

#### Safe replacement

切换前核对 4、5、6 真实交付、旧 Graph、存量 Plan、工作树、refs 与交付记录，确认自 6 的切换窗口起旧工作流已暂停、无双轨写入；7 自身走已交付的新本体 Direct。新机制交付后，Agent 按新格式手工整理需要继续的旧任务，核对真实来源授权、Task、工作树、Git 版本和证据，再以新 Graph 登记；无法证实的进度或验收不沿用。保留未转换的原始记录和工作成果，不自动清理、不双写。旧 Graph 经核对后退出跟踪，唯一运行态为新 Flow Graph。删除旧 Python 生命周期、手工 Graph 管理、旧进度写入及其专用测试；按实际调用者逐项核对保留工具与废弃脚本的边界，在本提案正式完善时给出退留清单及校验入口；保留/精简 Plan 文档校验、Task 指导和仍使用的底层工具，不整体翻译 Python，不删除 dev-flow 技能。其他空间自行决定升级时间，不增加旧格式适配或自动转换功能。SDK/API 缺口返回 Ellamaka owner，CLI 缺口返回 CLI owner，不在技能重建程序业务。切换失败保全现场，不用旧工具修改新状态。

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
3. [ ] Plan/Task 可真实指导顺序与并行实施，进度唯一来自 Graph；Direct 无虚构 Task。多个 Plan 共享一次评审、验收与集成，跨节点依赖无死锁；放弃不伪造 done 或放行未完成前置。
4. [ ] 主控使用统一 SOP 及四项 DF 操作、原生 Git/工作树与本体专用工具完成真实闭环，DF 无工作流和 Git 副作用；默认先验收后集成、squash、不自动 push，显式例外与安全清理成立；Graph/文档/Issue 部分失败不重复集成或丢失他人内容。
5. [ ] 新 Plan 无旧 Phase/GAPS 等前置；历史原样保留，存量由 Agent 在新机制交付后手工转换；旧 Python 状态机与 Graph 旧写入实际退出，保留有价值的工具及回归。 新版格式标记、身份、Task ID 与查询一致，历史旧格式共存不报错、不解析或自动转换；检查旧 CLI 协议无实际消费者。
6. [ ] dev-flow 唯一入口按需加载 SOP 和 Plan/Issue 指南，不新增 df-plan/df-issue；df-proposal 更名引用、实际装配、权限、主/子 Agent 边界、Git 规则与技能职责一致，真实场景验证及文档门禁通过。
7. [ ] 基于 4、5、6 真实可用版本验证普通项目及本体 Direct/Plan；本体复用 EVO 专用机制且 Fork/Clone 权限不退化，现状 DESIGN 与完整交付评审通过。Workbench/Scheduler 不在本轮范围。

### User Validation

用户验证最终加载的技能行为与完整交付，具体环境和操作入口在前置 CLI 版本确定后补齐，不将未验证的命令写成可用事实。
- [ ] The user has validated the behavior above and confirmed the result.

## Implementation

本草稿保留当前旧本体提案的模板外壳，仅用于过渡期草稿的结构兼容；本提案计划在子提案 5、6 已交付后，依据新 Proposal 规范正式审议并迁入新路径，使用新版 DF 实施，不以以下 Task 或 Stage 作为新机制的权威。本提案自身的前置可用路径只有 6 已交付的本体 Direct，批准时明确选择 Direct；不使用待本提案交付的新 Plan 机制来实施自身，不重复设计批准。

### Task 1: 精简 dev-flow 与统一 SOP

**Verification Intent**: AC#1–3、5、6
**Behavior**: 扩展公共 SOP、项目级 Issue 与 Plan/Task 指南；Graph 单点记录状态，原生工具负责普通 Git/gh，实施质量技能不负责控制流程。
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

保持 draft；待前置能力实际可用，将目标规格按新版 Proposal 规范迁入新路径并完善、独立评审、用户批准，本提案自身由用户批准 Direct 后实施，Plan 路径在本提案交付后启用。只交付本体项目，不修改其他项目；空间同步和贡献分别授权。
