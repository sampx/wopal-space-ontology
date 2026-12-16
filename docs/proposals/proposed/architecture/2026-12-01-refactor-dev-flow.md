# 精简 dev-flow 与统一实施 SOP

Status: proposed

- **Class**: architecture
- **Created**: 2026-12-01
- **Review**: PASS — 2026-12-16

## Problem

dev-flow 的 Plan 同时承担任务组织、批准、实施状态、工作树、集成、验收及归档，导致 Proposal 已批准后仍重复审批，同一共享 Delivery 的多个 Plan 被逐个验收，Plan Graph 的依赖可能与共享交付完成门槛形成死锁。大量 Python 代码和模板只服务于这套重复状态机。

目标是保留并精简 dev-flow 为唯一开发组织入口，扩展子提案 6 已建立的公共交付 SOP，统一普通项目和本体 Proposal 的 Direct/Plan 实施；Graph 记录进度，退出旧 Python 生命周期。

## Design Basis

- [开发工作流总提案](../../../../../docs/products/wopal-space/proposals/proposed/architecture/2026-11-20-development-governance.md)、[统一开发流程与公共 SDK](../../../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-12-02-unify-development-flow.md)、[统一 Proposal 与本体进化](../../implemented/process/2026-12-01-unify-proposal-flow.md)、[CLI 接入统一开发流程 SDK](../../../../../projects/wopal-cli/docs/proposals/implemented/architecture/2026-12-02-integrate-development-flow-sdk.md) 是目标约束；本提案在子提案 5、6 完成后实施。
- [当前开发工作流](../../../DESIGN-coding-workflow.md)、[dev-flow](../../../../skills/dev-flow/SKILL.md)、[Graph 规则](../../../../skills/dev-flow/references/active-plan-graph.md) 记录旧机制的真实职责。旧草稿的底层 Git 安全、详细任务组织、并行写集、来源授权、旧 Phase 清理目标继续有效，但旧 Plan 状态机与 Graph 节点定义不再是实施目标。
- 继承已交付的文档、提案、实施评审及完整交付基线规范。旧历史 Plan 与已归档 Proposal 不批量迁移。

## Proposal

本提案只交付本体仓库内的目标设计及相应技能、规则、模板、校验、测试、权限和现状设计，并使用已交付 CLI 能力进行真实隔离验证。Plan 文档与 Graph 是各用户空间自己的记录：Plan 仍按空间既有文档保留规则管理，新 Graph 及锁、临时文件只属于该空间的本地运行态，不纳入 Git；本体只交付通用能力和新建空间模板。实际空间根仓库的旧 Graph 清理和忽略规则由该空间主控按既有授权执行，不进入本体交付提交。Wopal CLI 源码与测试归其独立子提案；不改变空间装配模型，不建设 Workbench 或 Scheduler，不批量迁移历史记录。

### One workflow owner

dev-flow 是主 Agent 的唯一统一开发流程入口。SKILL.md 只保留场景识别、授权边界和参考导航，按需加载公共交付 SOP、Issue/Proposal/Plan 的实施路径、Issue 创建与管理、Plan 创建与组织指导。6 已建立本体 Direct 所需公共 SOP，本提案扩展而不复制。取消 df-plan、df-issue 独立技能方案，不新增流程技能。探索性的提案形成与优化归 df-proposal，本体进化观察与形成归 ontology-evolution；Plan/Issue 创建与分析仍由 Agent 推理，指南提供规范而非强制线性脚本。df-implement 只负责实施质量，主 Agent 或受委派 Agent 均使用，不负责控制流程；独立评审归 df-proposal-review 与 df-implement-review。

普通项目开始实施前检查现行设计、来源及授权。Issue 本身不能授权设计变更，需改变设计时返回 df-proposal。明确用户授权后既定设计内可 Direct；获批 Proposal 的 Delivery 决定 Direct/Plan；Plan 的两个入口为获批 plan 模式 Proposal（可无 Issue）或用户明确授权采用 Plan 的普通项目 Issue。本体 bug fix 与进化只从获批本体 Proposal 触发，不用 Issue。不能由未批准、已实施、被拒绝、归档或 direct 的 Proposal 创建新的 Plan 实施授权。

### Project-owned Issue

Issue 归目标普通项目自身的 GitHub repo，不再在空间根 repo 集中管理，不以 project/* 标签路由。先解析注册项目、实际 Git remote 与完整仓库身份；多 remote 歧义、非 GitHub、权限不足时报告并停止写入，不回退空间根仓库。查询使用 `wopal space issue list/view`；创建、编辑、关闭、合并整理及经授权删除由 Agent 按 Issue 指南调用原生 gh（显式 repo），不得建设重复 CLI/SDK 写操作。保持现有适用的标题、类型、内容和管理规范；标签仅为该 repo 本身语义。跨项目同号不混淆，Plan/Graph 记录 host/owner/repo + number，关联只指向实际 Issue，不复制权威状态。旧空间 Issue 保留原身份与追溯链接，默认不自动转移、重编号、删除或关闭；需要迁移时另行明确授权并核对 GitHub 实际结果。实际交付后按用户授权与既有约定更新/关闭 Issue；部分交付、失败或尚有剩余范围不误关闭。Issue 维护失败报告实际 Git 与 Graph 状态，重试 Issue 操作不重复集成。

### Plan and Task

Plan 创建、优化、任务拆分与并行组织由 dev-flow 按需指南指导。Plan 路径、保留位置、显式 `Format: wopal-plan/v1`（顶层列表元数据区 `Format`/`Project ID`/`Source`/`Design Source`、围栏代码块跳过、`### Task <id>: <title>` 与 `- [ ] Done`/`- [x] Done` 勾选语法）按子提案 4 的确定性解析合同实现模板与校验；不自建第二套查询格式。每份 Plan 只描述一个项目的实施组织与 Task：目标、设计依据、上下文、接口、约束、验证、顺序/依赖和并行写集。精简模板，去除重复目标设计、逐 Plan 验收、实施状态、Git 交付字段与过程流水；保留具体执行指导及机械校验、必要方案质量审查。已批准范围不重复批准设计，越界返回 Proposal 或用户授权。Agent 直接编辑文档，CLI 仅 `plan list/view`，不增加 CRUD；Proposal 同样 `proposal list/view`，生命周期归 df-proposal。Task 定义、稳定 ID 与勾选进度均归 Plan 文档自身，交付节点状态、目标分支、工作区、依赖与里程碑归 Flow Graph；Direct 无 Plan/Task，不编造进度。同一节点可关联多个 Plan，但它们必须属于同一项目、具有相同的规范 `Source`（与节点不可变 `source` 一致），并共享工作区、评审、用户验收和正式交付；主 Agent 在建立节点、增删关联 Plan 或调整来源时核对实际文档。不同 Proposal 或 Issue 的 Plan 分别建节点，即使它们属于同一项目；一个 Proposal 也可按独立交付拆成多个节点。来源变更按 4 的不可变身份与新授权规则处理，不改写节点来源来拼接不同授权。节点内部顺序由 Task 表达，跨节点依赖仅真实交付；group 只组织目标。Plan 收尾保留必要追溯，不建额外状态或历史数据库。

### Common delivery SOP

主 Agent 根据实际来源建立 `df create` 节点，准备实施工作区，使用 `df update` 记录 `targetBranch`、`worktree` 与 `implementing`；`worktree.relativePath` 记录实际工作目录——隔离实施为 `.worktrees/<单层目录名>`，经用户明确授权的非隔离实施为本节点 `projectId` 的真实注册目录（本体为 `.wopal`），不虚构不存在的隔离路径；按 Direct 或 Plan 组织实施并在 Plan 文档自身勾选 Task 完成状态；有实际交付变更时提交并记录源提交 `reviewCommit`（确无变更时允许为 `null`）后进入 `validating`，完成完整基线的独立实施评审和实际用户验收。默认验收后合并；经明确用户授权可先合并后验收（`reviewCommit` 仍锚定工作分支上的源提交）。评审结论（`reviewResult`）、用户验收（`userAcceptance`）与正式交付落地（`delivery`）独立记录，不以离线 JSON 伪造人工授权凭证；返工退回 `implementing`，或交付范围与工作身份发生变化（`reviewCommit`、`targetBranch`、`planIds` 集合增删、`worktree` 的 branch/baseCommit/relativePath）时，必须清除旧评审与验收结论并重新验证，不由工具编排。即使 Graph 字段不变，已提测的同一 Plan 正文若实质增删或改变 Task 的交付范围、行为约束或验收要求，主 Agent 也主动退回 `implementing`，通过 `df update` 同时清空 `reviewResult` 与 `userAcceptance`，完成受影响工作后重新提测、独立评审及用户验收；单纯错字、说明澄清和正常 Task 勾选不使结论失效。超出已授权范围先取得用户授权或获批新 Proposal。不新增文档哈希或审批字段。默认隔离工作树，主分支直改、已有工作树复用及保留历史须明确选择；普通项目 Git、worktree、squash（默认）或保留历史、PR 使用既有原生工具和 git-worktrees，不默认 push，不自动 stash/reset 或覆盖脏区。明确 PR 授权才执行 PR 路径。目标分支变化或冲突需核对实际合并结果并重验受影响范围。普通项目与本体均复用公共质量门禁；本体 Git 操作使用子提案 6 交付的 `ontology-evolution` 指导与脚本加原生 Git，保持 Fork/Clone 和同步/贡献的独立权限。

### Git discipline in the common SOP

公共交付 SOP 承载本体与普通项目共用的 Git 纪律，写成原则、禁区与停下条件，不写成命令流水线：

1. **写前确认**：任何写入前先确认目标 ref 就是预期分支、工作区与 index 状态已知、没有他人未提交改动落在本次写集内；不满足即停下汇报，不自行 stash、reset 或覆盖。
2. **禁区**：禁止 `git reset --hard`、`git clean -fd`、`git checkout -- .`、未经用户授权的 `git stash`、`git push --force` 与历史改写；普通项目与本体仓库均适用。稀疏检出相关的禁区由 `ontology-evolution` 的本体指导补充。
3. **最小写集**：只暂存并提交本次任务拥有的路径；不因"顺手清理"提交无关改动，不把临时文件、构建产物或凭证纳入提交。
4. **事后验证**：命令无报错不等于成功；合并、提交、切换之后核对实际 ref 位置、`git status` 与目标文件内容。
5. **停下问用户**：出现合并冲突、预期之外的提交或分支推进、需要丢弃未合并提交、需要删除分支或工作树、需要动共享仓库或推送时，一律停下汇报并由用户拍板；冲突不自动选边。
6. **合并不等于可分发**：经用户授权先合并后验收时，合并产生的是普通 Git 提交，同步按真实分支历史计算待集成内容、不区分是否已验收。因此先合并后验收期间，普通同步授权不自动覆盖这些未验收内容，是否允许同步由用户明确决定。

本体在此之上叠加稀疏范围、装配引用完整性、验证视图切换与工作树清理的专有约束，由子提案 6 的 `references/ontology-git.md` 承载；公共 SOP 不重复其细则，只要求进入本体仓库操作前先读那份指导。合并结果按实际内容验证：squash 交付不依赖提交祖先关系，也不因命令成功就删除源分支。

用户验收通过后，按已授权交付范围完成 `df-proposal` 与 `dev-doc-master` 的文档收尾和实际差异门禁；本体隔离交付在正式合并前先于源分支完成收尾提交，普通项目随交付同批收尾。只有整项 Proposal 已获完整交付和用户验收才迁入 `implemented/`；部分交付仅记录已交付事实，Proposal 仍为 `approved`。主控核对真实交付结果，按 4 的既有契约记录 `delivery`：本地合并或授权的非隔离落地使用 `outcome: merged` 与实际 `landedCommit`，非隔离不虚构合并；经用户明确授权以 PR 为交付结果时使用 `outcome: pr` 与实际 `prUrl`，核对 PR 的仓库、分支及内容，不把未合并 PR 当作目标分支已落地，也不把仅供后续交付的 PR 当作整项 Proposal 已完成；确无交付变更且评审与用户均确认目标已满足时使用 `outcome: no-change`，无 `landedCommit`，不制造空提交。两项结论通过并完成必要收尾后，原子记录真实 `delivery` 与 `done`，安全清理并 `df remove`。同一节点只一次完整交付；单 Plan/Task 完成不等于整个 Proposal 完成。Graph 写失败先核对 Git、文档及证据再补记录，不重复合并；安全检查失败保留现场并报告。用户明确放弃实施才移除未完成节点（`reason:"abandoned"`），不能伪造 `done` 或解除未满足下游依赖，工作产物保留/清理另由用户决定，已落地提交不自动回滚。放弃整项未交付 Proposal 则由 df-proposal 处理 rejected；部分交付保全已落地决定和证据。DF 四命令只做数据管理，CLI 不编排任一流程步骤、不操作普通 Git、不写 Issue/Plan/Proposal。

### Rule and documentation closeout

保留 dev-flow，精简 SKILL.md 和参考导航，更新 Plan/Task 模板、Issue 指南与真实命令契约，移除旧 Phase/GAPS/目标态 DESIGN/Product/Phase 成对字段等不再适用的前置。同步 coding-workflow、实际消费者、Agent 权限、archetype/include/exclude、空间规则与生成模板、现状 DESIGN 及技能说明。Git 规则仅负责 Git 规范；Issue 规范归 dev-flow 的 Issue 指南，避免双份约束。保持灵活装配，不按空间类型复制工程技能。并行任务保护独立写集和共享文档，主控统一评审和交付。 删除旧生命周期字段的校验依赖并以新版 Plan 格式、真实来源与稳定 Task ID 规则替换；检查本体内全部真实 CLI JSON 消费者以使用 5 的普通输出，不复制 SDK 契约或旧机器协议。

旧机制按职责退留，实施时核对实际调用关系：

| 处置 | 范围 |
|---|---|
| 保留并精简 | dev-flow 技能、公共 `references/delivery.md` 及本地化版本、Plan 模板及 Plan/Issue 指南、适用的 Task 组织与验证规则；复用 `git-worktrees`、`ontology-evolution` 和原生 Git/gh。 |
| 替换 | 旧 `flow.sh plan check` 机械门禁改为独立的只读 Plan 文档校验入口（`python3 .wopal/skills/dev-flow/scripts/verify-plan.py <Plan 路径>`，目标入口，尚未交付）；复用现有校验中仍有效的文档规则，移除旧状态、Phase、Issue 路由等依赖。新版格式以 4 的解析契约和实际 `wopal space plan view` 为准，用相同样本检验两者结果；不另建查询或写入能力。更新 `df-proposal-review` 技能及 rubric 中英引用、`df-proposal` 的本体 Direct-only 限制、`config/settings.jsonc` 旧 `flow.sh` 权限、dev-flow 目录规则、命令参考和故障指导。 |
| 退出 | `flow.sh` / `flow.py` 旧命令入口、`scripts/commands/` 生命周期及 Issue/Plan 管理命令、`workflow.py`、`lib/plan_state.py` / `lib/plan_commit.py` 等旧状态和 Git 编排、旧 Graph 指南及双语版本；`issue.py`、`labels.py`、`plan.py`、`validation.py` 和 `lib/` 中已被 CLI、原生 Git/gh 或新文档校验替代的逻辑与专属测试随之退出。只保留新校验器及其他真实消费者仍需的独立底层工具及有效回归，不保留兼容命令或第二状态机。 |

退留清单是职责边界，非逐文件实施任务。删除或改名先迁移所有实际消费者，包含装配清单、Agent 权限、模板、规则、测试与中英导航。对于已实施子提案 4 的 Design Basis 等跨仓库历史引用，空间主控协调原文档所有者同步失效链接，保持原决定不变；本体交付不代写其他仓库，冻结历史不追改。

### Safe replacement

前置能力以已实施的 4、5、6 及实际可用 CLI 为准。7 自身走 6 已交付的新本体 Direct，由 `ontology-evolution` 指导、脚本加原生 Git 落地。按总提案既定规则停用共享同一本体 Git 仓库的旧写入口，避免同一本体同时被新旧流程修改；不同本体仓库独立升级。此要求是切换工作流入口的普通安全检查，不表示各空间共享 Graph 或 Plan，也不要求本体交付代替其他空间清理运行记录。

### 存量切换与历史保全

每个空间主控在启用新流程前检查本空间旧 Graph、存量 Plan 与实际工作树、refs 和交付证据，确认新 Graph、锁及临时文件已被空间根 Git 忽略。旧 Graph 为空且无待保全的运行记录时，停用旧写入口后可直接删除该空文件并在空间根仓库退出跟踪，不做迁移；若有尚需继续的任务，先保全原始记录和工作成果，新机制交付后手工核对真实来源授权、Task、工作区、Git 版本及证据，再以新格式整理 Plan 和登记新 Graph，不能证实的进度或验收不沿用。完成核对与必要保全后退出旧 Graph 跟踪。新 Graph 独立初始化、唯一运行态，不自动转换、不双写、不批量改写历史。SDK/API 缺口返回 Ellamaka owner，CLI 缺口返回 CLI owner；切换失败保留现场，不用旧工具修改新状态。

## Acceptance criteria

1. 通过真实授权场景验证普通 Issue/Proposal/直接授权及本体 Proposal 的入口分流；本体无 Issue，Plan 两个合法来源与拒绝条件正确，既定设计内无重复批准。
2. 实际项目 Issue list/view 与原生 gh 写操作使用正确 repo，同号不混淆，不回退空间根仓库；旧 Issue 不自动迁移/删除，部分交付不误关闭；权限/网络/歧义失败明确报告。
3. Plan/Task 可真实指导顺序与并行实施，Task 勾选进度唯一来自 Plan 文档自身，交付节点状态唯一来自 Flow Graph；Direct 无虚构 Task。同项目、同一规范 Source 且共享工作区和交付的多个 Plan 使用一个节点、一次评审与验收；不同 Proposal/Issue 的 Plan 拒绝混入同一节点并分别交付，验证节点来源与 Plan 文档及三类查询中的活跃关联一致，单个 Plan 完成不误关闭其他来源或整项 Proposal；跨节点依赖无死锁；放弃不伪造 done 或放行未完成前置。 已知头部字段（`Format`、`Project ID`、`Source`、`Design Source`）重复、跨项目 Proposal 来源、本体 Plan 使用 Issue 来源均报 `PLAN_FORMAT_INVALID`，解析器不择一取值；SDK 解析与本提案交付的 Plan 文档校验器结果一致。
4. 主控使用统一 SOP、四项 DF 操作与原生 Git/工作树完成真实闭环，本体部分使用 6 交付的 `ontology-evolution` 指导与脚本；DF 无工作流和 Git 副作用；默认先验收后合并（本体先在源分支完成收尾提交再正式合并）、squash、不自动 push，显式例外与安全清理成立；Graph/文档/Issue 部分失败不重复合并或丢失他人内容。 交付范围或工作身份变化（`reviewCommit`、`targetBranch`、`planIds` 集合增删、`worktree` 的 branch/baseCommit/relativePath）时旧评审与验收结论必须一并清除并重新验证，保留任一旧结论即被拒绝；同一 Plan 正文实质增删 Task 或改变交付范围/验收要求而 Graph 字段不变时，验证主控主动退回 `implementing`、清空两项结论并重新提测；仅改标题、调整 Plan ID 顺序、修正错字或正常勾选 Task 不失效。 普通项目与本体各验证隔离实施与非隔离实施四种场景均能完成四状态闭环，不虚构路径、不跳过 `implementing`、不降低工作区互斥要求。 先合并后验收期间，普通同步授权不自动覆盖未验收内容，是否允许同步由用户明确决定。 验证实际 `merged`（含授权非隔离）、授权 `pr` 和 `no-change` 出口分别记录正确证据，未合并 PR 不冒充本地合并，无变更不制造提交；部分交付不迁移整项 Proposal，完整交付且用户验收后才迁移。
5. 新 Plan 无旧 Phase/GAPS 等前置；历史原样保留，存量由 Agent 在新机制交付后手工转换；旧 Python 状态机与 Graph 旧写入实际退出，保留有价值的工具及回归。 新版 `wopal-plan/v1` 头部元数据语法、Task ID、`- [x] Done` 勾选统计与查询一致，历史旧格式共存列表跳过、点查明确报不支持；新校验入口与 CLI 对同一组新版合法/非法 Plan 样本结果一致；核对退留清单、旧 CLI 协议和旧生命周期入口无实际消费者，历史引用按所属仓库同步。隔离验证空旧 Graph 可直接退出跟踪、有存量则保全并手工整理；新 Graph、锁及临时文件不进入 Git，各空间的记录互不混用。
6. dev-flow 唯一入口按需加载 SOP 和 Plan/Issue 指南，不新增 df-plan/df-issue；df-proposal 更名引用、实际装配、权限、主/子 Agent 边界、Git 规则与技能职责一致，真实场景验证及文档门禁通过。 公共 SOP 的 Git 纪律六块经真实场景验证：写前确认目标 ref 与脏改动、`reset --hard` / `clean -fd` / `checkout -- .` / 未授权 `stash` / `push --force` 被拒绝、最小写集、事后核对实际 ref 与状态、冲突与意外推进与需丢弃或删除或推送时停下由用户拍板且不自动选边、先合并后验收期间同步需用户单独决定；进入本体仓库前要求先读 6 的 `references/ontology-git.md`。
7. 基于 4、5、6 真实可用版本验证普通项目及本体 Direct/Plan；本体 Git 操作由 6 的指导与脚本加原生 Git 承担，Fork/Clone 权限不退化，现状 DESIGN 与完整交付评审通过。 共享同一本体 Git 仓库的受管写入入口不同时使用新旧工作流；各空间主控分别核对和处置自己的运行记录，本体提交不包含空间根仓库文件。Workbench/Scheduler 不在本轮范围。
8. 本提案已位于正式 Proposal 路径；当前修订版本须独立方案评审 PASS 后，由用户重新明确批准范围与 Delivery，才可依 6 的本体 Direct 路径开工。实施记录进入新 Flow Graph，整项交付且用户验收通过后迁入 `docs/proposals/implemented/architecture/`。

### User validation

以已安装的 Wopal CLI 0.4.0（或实际验证通过的兼容后续版本）为基线，先用 `wopal --version`、`wopal space df --help` 和 `wopal space issue/plan/proposal` 各自的 `--help` 核实入口。隔离 Space 与测试项目中通过真实 `wopal space df status --json`、`df create/update --input-json - --confirm --json`、`df remove <id> --revision <rev> --reason completed|abandoned --confirm --json` 和三类 `list/view --json`（含实际项目参数）核对节点、状态与关联；Git/gh 变更使用经授权的测试目标，核对实际结果和失败恢复。以最终装配的技能实际触发普通项目 Direct/Plan 与本体 Direct/Plan，用户验收完整交付及旧入口退出。具体命令参数以该版本实际 help 与子提案 4/5 为准，未交付的校验入口由本提案实施后验证。

## Review

- **Verdict**: PASS（0 Blocker / 0 Warning）
- **Scope**: 当前工作树中的本提案（评审前内容 SHA-256 `5af4d91e1ed90474b88a438d7695b7bcefbf76ba662135040d07c487f311465c`），按 Business Proposal 模式（P1–P5 与本体能力门禁）独立核查。对照总提案（`docs/products/wopal-space/proposals/proposed/architecture/2026-11-20-development-governance.md`）、已实施子提案 4/5/6、Ellamaka 源码（`a9e260525c`：`packages/wopalspace/src/df/graph.ts`、`plan/parse.ts`、`plan/query.ts`、`query/compose.ts`）、Wopal CLI 源码（`719df13`：`package.json` 0.4.0、`src/commands/space-df.ts`、`space-queries.ts`）以及本体现有技能/规则/权限/装配与空间根只读状态。
- **Checked**:
  - **目标设计与单项目边界（P1/P2）**：本体交付与空间根旧 Graph 清理/忽略的权责切分明确，不越权修改其他仓库；`dev-flow` 作为唯一流程入口与 `df-proposal`、`ontology-evolution`、`df-implement`、`git-worktrees` 及评审技能职责清晰无重叠。
  - **与已交付契约一致性（P2）**：Direct/Plan/Issue/Proposal 与 Flow Graph 关系同子提案 4/5/6 及实际代码一致——单节点不可变 `source` 与同项目同规范 `Source` 的多 Plan 共享约束对齐 `graph.ts` 和 `compose.ts`；`wopal-plan/v1` 元数据重复、跨项目来源及本体禁用 Issue 报错（`PLAN_FORMAT_INVALID`）对齐 `parse.ts`；非隔离 `worktree.relativePath`、`reviewCommit: null`、`delivery.outcome`（`merged`/`pr`/`no-change`）及 CLI 0.4.0 参数均与源码一致。
  - **公共交付 SOP、退出范围与验收（P3/P4/P5）**：Graph 字段变更与 Plan 正文实质变更的失效规则、六条通用 Git 纪律（叠加 `references/ontology-git.md` 不重复）、先合并后验收的同步边界、部分交付与放弃处置均闭合；旧 Python 状态机与旧 Graph 退留清单、新 `verify-plan.py` 校验入口、实际消费者及跨仓历史链接同步归属明确，无多余兼容层或过度设计；8 条 AC 与 User validation 均可在真实入口证伪，且不破坏历史 `implemented/` / `archived/` 记录。
- **Verified / limits**: `python3 .wopal/skills/df-proposal/scripts/verify-proposals.py .wopal/docs/proposals` 通过（3 files checked，PASS）；空间根 `.wopal-space/plans/active-graph.json` 当前为空且受 Git 跟踪，`.wopal-space/flow-graph.json` 与 `.wopal-space/flow-graph.json.*` 已被 `.gitignore` 忽略。受沙箱路径边界限制，未直接执行本机 `wopal` 二进制与 `.wopal` 外部 Git common dir 的 `worktree list`，相关 CLI 0.4.0 入口与参数均已通过源码核实；`verify-plan.py` 与真实 Graph/Git/gh 闭环属实施与用户验收阶段。本评审不修改目标设计，不构成批准或开工授权。
