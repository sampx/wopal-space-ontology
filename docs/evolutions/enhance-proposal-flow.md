# enhance-proposal-flow

## Metadata

- **Type**: enhance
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

将 dev-proposal 更名为 df-proposal，统一提案判定、单项目归属和合并收尾；保留本体 Proposal 专有入口与 EVO 安全能力，接入公共实施 SOP。

## Technical Context

### Problem

本体进化和项目 Proposal 分别具有不同的判断条件、文档结构和实施状态。项目工作可能从 Issue、需求或优化讨论直接进入实施，缺少统一的设计变更判断。旧提案替代规则还未支持在新设计完整验收后将其有效内容合并回既有决策文档，导致 Agent 必须在实施前面对难以稳定判断的分类或产生大量碎片化记录。

### Design Basis

- [开发工作流总提案](../../../docs/products/wopal-space/proposals/proposed/architecture/2026-11-20-development-governance.md) 与 [统一开发流程与公共 SDK](../../../projects/ellamaka/docs/proposals/proposed/architecture/2026-12-02-unify-development-flow.md) 规定统一入口、授权与状态归属；本提案为子提案 6，依赖子提案 4 的完整 WopalSpace service/SDK 和[子提案 5 的真实 CLI 版本](../../../projects/wopal-cli/docs/proposals/proposed/architecture/2026-12-02-integrate-development-flow-sdk.md)。普通项目与 Plan 的 service/API 已由 4 交付，技能完整接入属于后续子提案 7。
- [现行工作流](../DESIGN-coding-workflow.md)、[本体进化](../DESIGN-evolution.md)、[CLI Evolution](../../../projects/wopal-cli/docs/DESIGN-evolution.md)、[装配设计](../DESIGN-assembly.md) 保留本体专有安全、观察、能力归属及灵活装配约束。
- 最新 dev-proposal 与 dev-doc-master 已建立目标方案/现状设计分离、五点契约覆盖、GLOSSARY、评审、提案迁移与冻结归档标准；本提案只改变与统一门禁和生命周期冲突的部分，不重建这些能力。

### Target design

#### Proposal admission

每次开始实施前，Agent 必须核查相关现行设计、已有决策、当前授权与真实代码。唯一的判断原则是本次实施是否能够完全遵循已经确定的设计决定。普通项目使用同一设计变更判定原则，不按任务规模、文件数或用户措辞决定是否需要提案。本体 bug fix 与进化是明确的特殊入口：一律通过本体 Proposal，不使用 Issue；纯同步、装配等维护沿用已有授权机制。

| 情况 | 行为 |
|---|---|
| 普通项目在已确定的行为、责任、接口与约束内修复或实现 | 按明确授权实施，不强制提案；必要时修正文档事实 |
| 本体 bug fix 或能力进化 | 统一通过本体 Proposal，独立评审与用户批准后实施；不使用 Issue |
| 目标要求新增或调整现行设计决定 | 新建 Proposal，确定目标方案、独立评审、用户批准后实施 |
| 尚不能确认已有设计是否授权目标 | 调查、讨论并确定设计，不擅自开工 |
| 实施中发现必须调整已获批但尚未验收的方案 | 停止受影响的实施，取得用户明确调整授权并维护当前 Proposal，重新核验相关证据 |
| 已实施的设计需要改变 | 统一创建新 Proposal，不提前改写旧决定 |

项目级提案只针对一个项目，拥有该项目内的目标设计、授权范围及验收，不将其他项目的生产变更写入其实施范围。涉及多个项目的目标由产品级 Proposal 协调，各项目分别编写子提案；引用其他项目的契约或依赖不构成修改权限。此规则明确替换 dev-proposal 及 lifecycle 参考中允许跨项目决定由主导项目独占的旧条款，并落实到模板指导、评审及验收。

此原则替换 ontology-evolution 中按少于 10 个文件、是否专门验证等判断正式提案的旧规则，以及本体 defect/进化可绕过 Proposal 的 instant 入口。稀疏安全 commit 仍可用于实施和既有授权的纯维护，不构成 bug fix/进化免提案的授权。观察与归纳继续由本体进化管理，形成正式设计前遵循用户确认要求；不得向本体 fork 或 upstream 自动创建 Issue。

#### A single proposal specification

将现有 dev-proposal 技能更名为 df-proposal，项目与本体的正式 Proposal 沿用其最新文档结构、类别、批准字段及 proposed / approved / implemented / rejected 生命周期；archived 是冻结位置而非新状态。Proposal 不保存 Task、逐任务 Done、工作树及实施 Stage。保留本体必要的能力归属、Assembly Intent 等领域设计内容，定义于目标设计而非另一套模板。独立方案评审按目标 Proposal 模式进行，不将本体 Proposal 当 Plan 审查。

本体的 Proposal 随本体仓库版本控制保留，不混入空间运行态 Graph。新本体提案统一使用本体仓库 `docs/proposals/{lifecycle}/{class}/yyyy-mm-dd-<slug>.md`；同步 df-proposal 路径及格式契约、Maka 权限、稀疏范围和装配引用。具体启用与手工转换的安全边界须结合子提案 4、5 的真实接口验证；Proposal 查询由 `wopal space proposal list/view` 提供，来源为版本化文档，不要求已有 Flow Node。既有冻结归档原样保留，不批量迁移，不恢复 archived 为现行权威。新 Proposal 查询只支持新格式，旧历史直接查阅原始文档。

#### Post-acceptance consolidation

所有设计变更先创建新的目标 Proposal，实施前不判断是否应该更新既有 implemented 文件。只有整个批准范围完成、独立评审与用户验收通过之后，在正式交付的设计文档收尾中，df-proposal 进行迁移与合并判断。

默认新 Proposal 迁入 implemented 并与既有受影响记录建立准确的替代/保留关系。主控认为合并能让一份已有 active implemented Proposal 更好承担长期设计知识时，提出具体合并对象和保留内容，获得用户明确确认后实施；无确认不合并。合并保留仍生效的决定、必要理由、剩余风险和代价，修复所有受影响入链，在正式交付提交说明或既有交付证据中明确吸收来源 Proposal 身份、用户批准/验收依据与对应 Git 版本，可追溯合并前后内容；复用现有 Git 历史与证据，不另设审计账本；现有校验器覆盖本体新路径及受影响的入链。旧记录不能在批准或部分交付时改写；已冻结归档永不编辑。被吸收的记录只有获准删除且独特内容完整保留、入链修复后才删除，否则按现有适用规则保留或归档。新旧记录不同时声称矛盾的决定仍有效。

dev-doc-master 负责依据验证结果更新现状 DESIGN 与 GLOSSARY；在相关设计句子后以相对链接关联最终 implemented 决策文档，禁止预链接尚未实施或被拒绝的 Proposal。实施评审核查授权到真实结果到现状文档的一致性；同交付完成收尾，禁止通过文档修改扩大已批准设计。没有设计变更的事实同步仍按既定规范处理。用户明确放弃整项未交付 Proposal 时迁入 rejected；仅放弃某个 Flow Node 不自动拒绝整个 Proposal，已正式交付部分的真实决策与证据必须保全，过程产物由用户与 Agent 商议处理，不自动回滚或删除。

#### Evolution delivery

本体正式 Proposal 以注册空间分支为批准和交付基线。本体项目身份、隔离分支命名空间及实际工作树定位、候选标记与安全操作使用子提案 4、5 的唯一契约，不在技能另定义路径、Git 标记或命令语义。主 Agent 加载 dev-flow 公共实施 SOP，调用 `wopal space df create/update/remove/status` 记录 Graph 四状态及事实，df-implement 专注实施质量，df-implement-review 独立评审。CLI 不控制流程，不推进 Proposal 状态。默认隔离，用户明确授权才使用 quick；Direct 不等于 quick。用户选择先验收还是先集成、实际验收、集成授权及返工由主控按 SOP 处理；本次切换覆盖本体 Direct，Plan 路径在子提案 7 完成后启用。

ontology-evolution 保留观察、归纳、能力归属、装配、稀疏安全、同步和贡献等专业知识，不再维护另一套实施 SOP/状态机。复用 4、5 交付的本体独立工具 `wopal space ontology worktree create/remove`、`commit`、`switch`、`integrate`，在技能指导下执行；去除旧 Stage/Task、路径及生命周期耦合，延用 EVO 的按名提交、候选身份、保护、装配和恢复逻辑。候选最终化是集成操作选项，不设置额外 seal 生命周期，不由工具修改 Proposal 或自动清理。完整用户验收及实际交付之后由 df-proposal 完成文档收尾，Graph 更新失败先核对真实 Git/文档再补记录。若先集成验证，则按现有候选保护约束完成文档及正式提交，不将候选误标为 done。

Fork 和 Clone 都可本地进化、提交及集成至注册空间分支，并经独立授权同步至本地 Ontology main；Clone 不向上游贡献、不自动向 origin push，保留本地独有成果；Fork 继续使用既有同步及独立授权的贡献 PR 机制。保持 remote 拓扑、装配范围与私有内容保护；不为本体创建 Issue，不自动同步或贡献，不通过重建 EVO 降低安全性。

本提案仅修改本体内技能、规则、模板、校验、角色权限及相应现状设计。业务实现由[子提案 4（Ellamaka）](../../../projects/ellamaka/docs/proposals/proposed/architecture/2026-12-02-unify-development-flow.md)负责，CLI 适配、旧 EVO 命令及独立 CLI Capability Protocol 退出由[子提案 5（CLI）](../../../projects/wopal-cli/docs/proposals/proposed/architecture/2026-12-02-integrate-development-flow-sdk.md)负责。6 自身作为最后一次合法旧本体进化，使用固定显式路径的保留原有 CLI 发布产物完成，并按旧格式归档于 docs/evolutions/archived（不在新版 Proposal 路径重复建档），不要求新 CLI 提供兼容入口；在同一交付建立 dev-flow 公共交付 SOP 的本体 Direct 路径，供 7 扩展。切换前核对旧 Graph、活跃任务、实际工作树/refs 及候选，停止相关旧写入口；未最终化候选须安全处理，不允许旧版本继续修改已切换的共享本体。新机制交付后，由 Agent 手工转换需继续的存量任务，保留原始证据和工作成果，不双写、不开发转换或兼容功能。6 自身的最后旧交付期间仅旧二进制写同一本体，新 CLI 在独立 fixture 验证；完成后停止所有共享本体旧写入口。6→7 期间暂停尚未切换的普通项目正式实施流程及旧 Plan 写入，7 自身走已交付的本体 Direct；不开发双轨适配。其他未归档旧草稿原样保留，需继续时由 Agent 手工整理。切换前由主控核对并更新实际空间 .gitignore，模板及实际规则覆盖 .wopal-space/flow-graph.json 和 flow-graph.json.*，不跟踪运行态。历史及失败现场保留。

旧模板外壳（Stage、Task 等）仅用于本次自身通过原有 CLI 完成交付，不是目标格式或实施授权。旧版 0.3.40 的实际二进制已用本草稿及隔离 Git fixture 跑通 check → accept → implementing → commit → validating → integrate → archived → archive，模拟 dev-proposal 更名及 Coding/Content 两份装配单修改；需要显式扩宽隔离工作树的稀疏范围以修改非当前类型装配单及新技能。该实验仅证明过渡路径可行；最终实际变更、全部技能依赖及新本体 Direct 可用性仍须在前置交付后验证。

#### Skills and assembly

沿用既有空间装配设计，不按 Coding/非 Coding 隔离、复制或拆分工程技能，不新增统一装配机制或强制固定技能清单。保持所有现行空间类型默认可进行本体进化；在现有 archetype（包括 Content）中补齐统一流程真实依赖的公共技能（df-proposal、dev-flow、df-proposal-review、df-implement、df-implement-review 及其实际必需依赖），不额外装配无关 Coding 规则或复制技能。用户按需要灵活装配技能，显式移除依赖时提示补齐，不绕过流程与权限门禁；工程技能的触发由真实工作对象、授权和阶段决定。更名 df-proposal 前按旧 CLI 安全规则显式扩宽受影响装配单及新资产的隔离工作树稀疏范围，再按名提交；更名 df-proposal 并更新所有技能引用、装配条目、角色权限、命令、脚本和校验器引用；复用 dev-doc-master、df-proposal-review、df-implement、df-implement-review；ontology-evolution 只保留本体专业职责及必要调用。将实际受影响的技能说明、参考、规则、命令、Agent 权限和现状设计一起更新，保证引用可解析；不因统一流程而调整角色体系或无关专业规则。保留 dev-flow，公共 SOP 的本体 Direct 接入属于本提案；普通项目 Issue/Proposal/Plan 实施、Plan 创建组织、项目级 Issue 管理及旧 Python 状态机退出属于 7，不新增 df-plan、df-issue。真实旧 CLI JSON 消费者与命令引用在本体切换中改用 5 的普通 JSON 契约（或 SDK），不残留旧 --api-version/独立机器协议；普通项目未切换的旧流程暂缓，7 再退出，不维护兼容分支。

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
| Assembly and command consumers | `assembly/`、`agents/`、`commands/`、技能中实际 CLI 调用 | modify | 默认本体进化依赖、权限、运行态忽略规则及新版 CLI 输出 |

## Assembly Intent

| Ref | Scope | 理由 |
|---|---|---|
| skill:df-proposal | type-default | 统一提案技能更名后由旧 CLI 按完整新资产采用；同步移除各装配单的旧引用并校验实际树 |

## Acceptance Criteria

### Agent Verification

1. [ ] 普通项目设计变更必经 Proposal；既定设计内修复不强制提案；本体 bug fix/进化必须通过 Proposal，Fork/Clone 均不使用 Issue，纯维护保持既有授权。超范围实施停止、未验收 Proposal 的明确调整正确更新。
2. [ ] df-proposal 更名后所有真实引用、权限、装配、脚本和校验通过；本体和普通项目统一格式、批准和生命周期，不新增实施 Stage/Task；旧冻结归档保持字节不变；存量由 Agent 手工转换，不新增兼容逻辑。 非 Coding 默认装配真实可执行进化；所有实际引用与权限可解析，旧协议消费者退出。
3. [ ] 部分交付不提前迁移或改写旧记录；完整交付后默认独立保留，获准合并保全有效决策、理由、追溯和链接；放弃整项未交付 Proposal 迁 rejected，单节点退出不误拒绝整项，未授权不删除。
4. [ ] 实际隔离本体环境从新版 Proposal Direct 经 dev-flow 公共 SOP 使用四项 DF 记录操作及独立本体工具完成评审、验收和集成；无虚构 Task、无新旧双权威、不由 DF 执行 Git。EVO 稀疏/装配/候选/验证切换与失败恢复安全语义不退化。
5. [ ] Fork 和 Clone 均可本地提交与集成、独立同步；Clone 无上游贡献或自动 push，Fork 现有独立贡献授权保持。真实装配与触发场景验证；不增加流程技能或改变装配模型。
6. [ ] 仅交付本体项目，原有 CLI 版本能完成本提案自身最后一次旧交付，之后使用 5 发布的新 CLI；文档门禁、完整交付评审及回归通过，现状 DESIGN 反映真实机制。 隔离旧版完整交付须包含技能更名、Assembly Intent 与真实全部受影响装配验证；不同二进制不并行写同一本体，6 自身归档不重复建档；新 Graph 与锁/临时文件不进 Git。

### User Validation

用户验证最终加载的技能行为与完整交付，具体环境和操作入口在前置 CLI 版本确定后补齐，不将未验证的命令写成可用事实。
- [ ] The user has validated the behavior above and confirmed the result.

## Implementation

本草稿的目标规格以上文为准。当前旧 CLI 仍要求旧本体提案包含 Task；以下仅为本次自身切换的过渡期实施组织边界，需在前置能力验证、正式评审前完善，不是另一套设计或已批准实施计划。

### Task 1: 统一 Proposal 入口与文档规范

**Verification Intent**: AC#1–3、6
**Behavior**: df-proposal 更名、统一判定及本体特殊入口、项目归属、合并收尾、模板和评审规则。
**Pre-read**: 本提案目标设计、产品总提案、前置 CLI 项目提案及实际已交付接口、适用技能与本体规范。
**Design**: 遵循本提案已确认目标；未确定接口返回设计讨论。
**TDD**: true
**Changes**: 本体仓库内该行为的实际所有者。
**Verify**: 以目标验收标准、实际文档校验器及真实隔离 CLI/Runtime 工作流验证；具体命令待前置接口定案。
**Done**:
Task output: (实施后填写)
Files touched: (实施后填写)
- [ ] The implementation agent has completed all development and verification steps above.

### Task 2: 本体技能接入公共交付

**Verification Intent**: AC#2、4–6
**Behavior**: 消费前置 CLI，建立 dev-flow 公共 SOP 的本体 Direct 路径，复用 EVO 专有能力并验证 Fork/Clone 与安全切换。
**Pre-read**: 本提案目标设计、产品总提案、前置 CLI 项目提案及实际已交付接口、适用技能与本体规范。
**Design**: 遵循本提案已确认目标；未确定接口返回设计讨论。
**TDD**: true
**Changes**: 本体仓库内该行为的实际所有者。
**Verify**: 以目标验收标准、实际文档校验器及真实隔离 CLI/Runtime 工作流验证；具体命令待前置接口定案。
**Done**:
Task output: (实施后填写)
Files touched: (实施后填写)
- [ ] The implementation agent has completed all development and verification steps above.

## Delegation Strategy

| Wave | Task | Executor | Depends on | Why delegated |
|---|---|---|---|---|
| 1 | Task 1 | Wopal 主控 | 前置 CLI 接口已验证 | 统一 Proposal 入口与文档规范 |
| 2 | Task 2 | Wopal 主控 | Task 1 | 本体技能接入公共交付 |

## Delivery

保持 draft，待目标规格及过渡执行路径定案后独立评审、用户批准。仅交付本体项目，不修改其他项目。使用当前可用且已验证的执行机制完成本次切换；空间同步与贡献分别由用户授权。
