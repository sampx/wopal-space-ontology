# 统一开发工作流检查与 Issue 交付登记

Status: approved

- **Class**: process
- **Created**: 2026-12-19
- **Review**: PASS — 2026-12-19
- **Verification**: PASS — 2026-12-21
- **Approved**: 2026-12-19 — 愚佛
- **Authorized scope**: 按本提案完整范围实施本体统一检查脚本、测试及开发工作流规约同步（A1–A7），不修改 Ellamaka、SDK、CLI、Graph Schema/API 或装配方式。
- **Delivery**: direct

## Problem

当前 Agent 分别维护 Proposal、Plan、Flow Graph 和 Git 记录，文档校验与 Graph 结构校验各自通过，并不能证明交付步骤已完整执行。实际两份 Workbench 可靠性优化及 Wopal Plugin 会话参数继承提案获批并提交后遗漏 Graph 登记，直到用户指出才补登。这使实施者缺少交付身份及前置依赖记录。当前 Issue Direct 不纳入 Graph，用户无法在同一视图追踪这类正式交付。

目标是在不恢复工作流引擎的前提下，让主控在正常开发流程中通过统一、轻量、确定性的检查发现遗漏，得到简洁的下一步提示，并使 Proposal、Plan、Issue 正式交付的进度具有统一记录。

## Design Basis

- [本体设计](../../../DESIGN.md)、[开发工作流设计](../../../DESIGN-coding-workflow.md)：本体拥有技能、操作规约与文档校验；主控组织交付，用户决定授权，Graph 记录实际交付事实。
- [统一 Proposal 与本体进化流程](../../implemented/process/2026-12-01-unify-proposal-flow.md)：继续采用独立的提案生命周期与本体交付规约，不把实施进度写进提案。
- [Ellamaka 统一开发流程与公共 SDK](../../../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-12-02-unify-development-flow.md)：继续使用既有只读 Proposal/Plan/Issue 查询和 Graph 操作；Graph 支持以 Issue 为来源的 Direct 节点，完成态要求评审及验收通过。本次改变技能层对 Issue Direct 的交付规则，不改变服务契约。
- 本次明确改变 `skills/dev-flow/SKILL.md`、`skills/dev-flow/references/delivery.md`、`skills/df-implement/SKILL.md`、`skills/df-implement-review/SKILL.md`、`rules/coding-workflow.md` 及 `docs/DESIGN-coding-workflow.md` 中普通项目 Issue Direct 不登记 Graph、不强制独立实施评审的现行规则；同步受影响的同目录技能中文评审版及现行中文规则镜像。无 Proposal/Issue 的既定设计内直接交办仍保留轻量路径。

## Proposal

### 统一交付入口

| 工作来源及交付方式 | 默认登记时机 |
| --- | --- |
| 项目或本体 Proposal → Direct | 用户批准提案并选择 Direct 后 |
| 项目或本体 Proposal → Plan | 对应 Plan 经用户批准后 |
| 普通项目 Issue → Direct | 用户明确授权实施后 |
| 普通项目 Issue → Plan | 对应 Plan 经用户批准后 |

批准或授权包含默认登记，无须另问是否入队；用户明确要求暂缓时不登记。产品级协调提案不直接创建项目交付节点。无 Proposal/Issue 的既定设计内直接交办的小修、优化、维护保持现行轻量路径，不强制造 Issue、Plan 或节点。本体仍不使用 Issue。Issue Direct 不新建 Proposal 或 Plan，沿用既有节点生命周期、独立实施评审、用户验收、合入验证及收尾规则；Issue 仍不能授权设计变更。仅创建、编辑或查看 Issue 不等于授权实施。历史交付不批量补登。

### 统一检查入口

`dev-flow/scripts/verify-flow.py` 是无持久状态、只读、非交互的 Python 脚本，使用标准库。从当前空间执行，指定一个在办对象，自动依据实际记录判断该提示什么，不要求指定流程阶段。命令契约：

```text
python3 .wopal/skills/dev-flow/scripts/verify-flow.py <target>
    [--project <projectId>] [--authorized-direct] [--deferred]
    [--requires <nodeId>]...
```

| 输入 | 语义 |
| --- | --- |
| target（必填） | 空间相对或绝对的 Proposal/Plan 文件路径、规范 Issue 定位串 `issue:<host>/<owner>/<repo>#<number>`，或现存交付节点 UUID。文件按真实所属空间及项目解析；隔离树中的 Proposal 必须归属实际登记的工作区，不能按目录名猜项目。 |
| --project | 仅用于 Issue 定位串。Issue 查询关联唯一注册项目时可省略；未指定且查询结果的 `projectIds` 包含多个项目时，输出 UNKNOWN 并提示显式指定 --project，不依赖 CLI 自行拒绝，也不能任选。 |
| --authorized-direct | 仅用于 Issue；调用方已取得本次直接实施授权时提供（用户已明确选择 Plan 时不得提供）。缺节点时据此提示登记；同一命令可在登记后继续使用，已有 Plan 模式节点时提示核对冲突。未提供且无已批准 Plan/现存节点，只提示核对授权与交付方式，不把普通 open Issue 认作遗漏。不是授权证明。 |
| --deferred | 调用方已知用户明确暂不入队或已放弃本次交付时提供，仅对未登记情形有效。不能掩盖已登记节点或撤销授权；存在节点时提示核对安排，不自动移除。 |
| --requires | 调用方提供已确认且仍在 Graph 中的前置交付 UUID，可重复；检查应有依赖边，缺失时提示补记。已收尾并移除的前置交付不传入；主控核对实际已交付证据，不重建历史节点。未提供时只检查现有边，不宣称已验证所有约定依赖。 |

选项仅补充无法从持久记录确定的上下文，不是流程模式或新的授权机制；不持久化。不做全空间巡检、自动批量入队或历史迁移。非法参数、越界路径、无法唯一解析的身份不猜测。以节点 UUID 检查时反查其规范来源和全部关联 Plan；以文档或 Issue 检查时查询该来源及当前交付。如同一来源确有多个独立交付，按输入 Plan 关联定位，仍歧义时提示指定节点 UUID，不武断将多个合法分批交付判为重复。

### 事实来源与检查边界

- 复用现有 `verify-proposals.py`、`verify-plan.py` 检查当前目标文档；保留两者独立调用、退出码、现有输出结构与 CI 契约。由既有校验器所在模块提供最小的共享解析入口，复用原有头部字段、任务及生命周期解析规则，使检查器从同一份经校验的文档内容取得结构化事实；不在新脚本复制正则或格式校验。Proposal 读生命周期、Review、Verification、Approved、Authorized scope 及 Delivery；Plan 读经校验的 Status、Review、Verification、Source 及既有 Task 勾选。不能从既有诊断摘要或 CLI 查询结果猜测这些字段。关联 Plan 按项目及规范 Source 查询，必要时读完分页；读取失败不能当作没有 Plan。
- 复用 `wopal space proposal/plan/issue view/list --json` 的规范身份、文档及关联查询，以及 `wopal space df status --json` 的 Graph 快照、revision 和依赖信息。检查全量快照中的目标节点（包括 done），而非仅使用 activeDeliveries。涉及节点交付分支上的 Proposal 时，先确认注册项目及节点工作区归属：非隔离交付（`worktree.relativePath === projectId`）读取注册目录的实际文件，不传 `--branch`；已挂载隔离交付读取经归属、路径和分支核对的 `node.worktree.relativePath` 中的实际文件；隔离分支未挂载时，可在确认所属仓库及本地分支 ref 后用只读 Git 查询其提交中的文档内容，不调用要求已挂载工作树的 `proposal view --branch`，不创建或切换工作树。已挂载工作树的当前文件优先于提交快照；ref 仅证明提交内容，不证明工作树存在或未提交内容，仍需实际工作树的阶段按真实缺失事实提示，无法核实的必要事实输出 UNKNOWN。不将 CLI 的分支范围限制本身当作交付异常，不把注册目录的旧版本当当前候选。Graph 缺失与损坏有区别：首次合法入队时缺失可提示登记，损坏、查询失败及部分结果不可当空 Graph。
- 校验当前来源与节点的项目、规范 locator、workflowMode、Plan 关联一致。Direct 不关联 Plan；Plan 模式的实际开工与送审要求本次关联 Plan 已批准且属于同一来源及项目，阶段结束按现有收尾规则处理。禁止错误关联、同一份 Plan 多重占用、把未经授权的草稿当来源。现有 Graph 结构、状态转换及无环校验仍由 DF 负责。
- 使用只读 Git 命令核对入队所依据的获批 Proposal 已在所属集成分支提交、获批 Plan 已在空间根仓库提交，以及当前 Graph 文件与空间根 HEAD 的保存情况；核对实际工作树目录、分支和基线存在性，验证候选 commit 属于相应交付历史。检查目标文档与记录是否已保存，不要求实施中整个工作区无未提交代码，不把其他任务的改动当本次遗漏或建议一并提交。送审后的候选版本变化提示主控按原有证据失效规则核对，不要求所有情况下 HEAD 必须等于 reviewCommit。已集成不以 squash 前候选提交的祖先关系判断；不核验或执行复杂合并。
- 检查使用一次 Graph 快照；读取过程中发现 revision、当前对象版本或相关记录改变时，提示重读，不作跨仓原子性承诺。CLI/Git 不可用、权限拒绝、解析失败或超时，应说明具体不可核实项；不凭缓存或部分事实得出通过。仅使用只读操作，不修改 Git index、文件、Graph、Issue、环境或审批记录，不自动执行输出中的建议。

### 流程提示规则

下表为统一检查的行为规则，不是新增状态机。按实际对象和已有状态分支；首先报告阻止继续的记录错误、来源冲突及未保存的当前里程碑，再给出下一步，等待不等于失败。没有实际评审、用户授权或技术验证证据时只提示主控核实或请求决定，不自动认定完成。

| 实际事实 | 输出提示 |
| --- | --- |
| Proposal/Plan 尚未批准 | Review 为 PENDING 时提示定稿后确认评审安排；BLOCK/REVISE 提示处置发现，PASS 或合法 SKIPPED 提示等待用户批准。不要求草稿登记。 |
| 产品级 Proposal 已批准 | 按父子提案规则组织/核对独立子提案；不创建父节点，不从正文自动推断子提案全部交付。 |
| 已批准 Plan 方式的 Proposal，或存在关联 Plan 的 Issue | 尚无 Plan 的 Plan 方式 Proposal 提示编写；有在办 Plan（proposed/approved）时优先按当前在办 Plan 及其关联节点提示，不因同时存在历史 done Plan 而提示收尾。待批准 Plan 按 Plan 评审与批准流程处理；已批准但尚未关联的 Plan 提示登记或关联，不自动把历史 done Plan 加入节点；仅有已完成 Plan 时提示核实是否尚有授权范围待交付或应收尾，不默认再造 Plan。未有 Plan/节点且未传 --authorized-direct 的 Issue 仅提示核实当前授权与交付方式。 |
| 当前办理的获批 Direct Proposal、获批 Plan 或明确授权 Issue Direct 尚未登记 | 核对批准记录已提交，按默认入队规则提示登记节点/关联 Plan 与约定依赖、提交 Graph 后复查。明确暂缓时提示等待；既有已放弃安排不因文档仍 approved 被自动重新入队，主控核对实际授权后才续办。仅查看未获授权 Issue 时不判漏登。 |
| pending | 核对批准基线、关联 Plan、Graph 已保存及已指定依赖边；存在未完成的前置节点则提示等待具体节点，不把下游等待当错误。前置满足时提示按授权准备工作区、登记 implementing；不等于获得分支创建授权。 |
| implementing | 核对来源仍获授权、实际工作区身份及记录；提示继续实施和约定验证、阶段提交；Plan 还有未完成 Task 时提示未完成项数量，不把任务勾选当作实际验证通过。实施中未提交代码本身不是异常。 |
| validating | 核对实际候选 commit 和关联 Plan 完成条件；缺失 reviewCommit 或必要事实时指出遗漏。无 reviewResult 提示确认独立评审安排，失败提示处置并验证；通过后无用户验收提示请求用户验收（按已获准先合入再验收的例外执行），验收失败提示按实际决定返工；评审和验收记录均通过时提示核实实际集成、落地验证及收尾授权。不得从评审记录推出已合入。文档的真实裁决与 Graph 的最终处置通过结论按现有规则核对，不把正常的处置中状态或局部验证当全量通过。 |
| done | 核对已记录的交付证据及当前应保存的文档、Graph；全范围交付才要求 Proposal 迁移，部分交付可保持 approved；Plan 按实际完成范围迁移，Issue 按原授权和实际完成情况管理。提示先保全 done 快照，再按授权清理、移除节点并提交；未合入的 PR 不能作为已交付依赖，发现这类完成记录提示核实。清理受阻不重复集成。 |
| 已移除或终止 | 已 implemented 的 Proposal、已 done 的 Plan 无节点属正常；Issue closed 不证明交付已完成。仅提供不存在的 UUID 时报告无法定位，改用来源或已保存的 Git 证据核对；不声称已交付。批准但无节点且有暂缓、放弃或部分交付历史时由调用方提供当前安排，不遍历历史重构状态。已完成的 Issue 不再携带本次入队授权参数重新检查为待实施。 |

### 输出与调用纪律

结果首行为 `<目标标识> | <可观测状态或无法确定> | <结果>`，随后仅列需要处理的事项及下一步，不列所有已满足条件，不输出完整文档、Graph、长流程说明或敏感数据。采用简洁中文或技能正式英文环境对应的说明，结果标识统一：

| 结果 | 退出码 | 含义 |
| --- | --- | --- |
| OK | 0 | 未发现本次可检查的记录遗漏或冲突，提示下一步（也可能正常结束）。不代表授权、验收或技术测试通过。 |
| WAIT | 0 | 正常等待审批、前置交付或其他明确条件，不得因此擅自推进。 |
| INCOMPLETE | 1 | 已能确定的遗漏或不一致，输出需要补正的具体对象和动作。 |
| UNKNOWN | 2 | 输入错误、无法定位或必要事实不能可靠核实，说明原因及下一步核实动作。 |

存在多项问题时合并同类事项，优先必要的阻断原因；有无法核实的关键事实时不得输出 OK/WAIT。示例：`INCOMPLETE — 已批准的 Direct Proposal 未登记；登记节点及已约定依赖，提交 Graph 后复查。`；`WAIT — pending，前置 Ellamaka 尚未交付；等待该节点完成。`。提示用现有命令名称、文件或节点标识定位操作，不生成自动执行的写入命令。

`dev-flow` 在总纲醒目处规定一个公共动作：**办理正式交付时，在批准/授权、交付记录变更、实施交接或阶段完成报告前运行统一检查，处理与本次操作有关的遗漏后复查；正常等待按实际条件报告。** 失败时保留实际记录，只补缺项，不重放成功操作；与用户决定有关的事项由主控确认，Graph 提交遇其他任务并发变化则按现有 Git 纪律协调。检查在实际完成阶段运行，不按工具调用或 Task 勾选重复运行。收尾移除节点前检查 done 快照与对应来源，移除后核对 Graph 实际保存及已完成来源；Issue 仍须由主控结合真实交付证据判断结项。此规则不要求无节点的临时小修运行脚本。

`df-proposal` 与 Plan 指南在批准完成条件引用公共动作；Issue 指南明确获授权 Direct 也登记节点；`df-implement` 在正式交付开工前引用检查要求，发现遗漏交主控处置或按主控既有授权补记；`df-implement-review` 对正式交付的必做实施评审统一按节点/真实来源分流。Issue Direct 的独立评审返回实际评审报告，主控核对、处置并在 Graph 记录结论和可查证据，不发明 Proposal/Plan 评审字段或把 Issue 文本当作本地 Git 文档。相应清理旧例外及冲突表述，按本体多语言规约保持正式英文技能与同目录 `SKILL.<locale>.md` 评审版语义一致，并同步现行中文规则镜像；流程规则归 dev-flow，文档校验归各既有校验器，不在其他技能逐条复述检查矩阵。同步实际受影响的参考、现状 DESIGN 和守则，保留其他现有约束。

### 交付边界

本提案仅交付本体技能、配套脚本、测试、规约和文档。复用现有 Python、CLI 与 Git，不修改 Ellamaka、SDK、CLI、Flow Graph Schema/API 或装配方式，不引入依赖包、配置项、持久化新字段、审批环节、后台服务、工作流引擎或跨仓事务。脚本不能保证 Agent 一定调用，也不能证明用户授权和实际技术验证，公共完成条件及独立实施评审仍是必要约束。当前提案按现行规则实施和结项；在隔离环境验证新规则，不用新能力追溯改写当前或其他在途交付的记录。

## Acceptance criteria

实施者复用现有 Python 测试入口，在临时空间、文档、Git 仓库及受控 CLI 返回中验证；不写真实空间 Graph、不创建真实 GitHub Issue、不使用收费模型。独立评审者核对契约、可观察结果与证据。

| 场景 | 验证及通过条件 |
| --- | --- |
| A1 四条正式路径 | Proposal Direct、Proposal Plan、Issue Direct、Issue Plan 各验证尚未具备授权、具备授权、实际已登记的行为；获批 Direct 与获批 Plan 默认入队，Issue Direct 仅在明确授权实施后入队，未授权 Issue 和无来源小修不误报。Issue Direct 无额外 Proposal/Plan 且实施评审、验收、合入和收尾约束与其他正式路径一致。 |
| A2 复现漏登记 | 已批准并已提交的 Direct 提案无节点，输出 INCOMPLETE、具体缺项及动作；补登未提交提示 Graph 保存；提交后同一命令不再报告遗漏。Plan 批准但未关联、明确暂缓、产品级提案、已终止安排分别验证，不重复建节点。历史 done Plan 与当前 proposed/approved Plan 并存时，提示当前在办 Plan，不误判为应收尾。 |
| A3 关联及依赖 | 同名不同项目、不同仓库同号 Issue、多项目共享仓库、多关联 Plan、错误项目/Source/模式、歧义节点、草稿误登记、缺失指定依赖边分别测试；共享仓库查询成功但返回多个 projectIds 时，未指定 --project 输出 UNKNOWN 并提示指定项目，指定后按该项目核对。现有上游 pending/validating 时下游 WAIT，上游真实 done 或正常移除后不再等待该边。不得因缺失数据假装依赖已满足。 |
| A4 交付阶段 | 模拟 pending、implementing、validating、done 与正常移除；覆盖普通项目非隔离交付（relativePath === projectId）、已挂载隔离交付、未挂载但有可核实本地 ref 的隔离分支、真实工作树/分支不匹配、候选缺失、尚未评审/失败/通过、未验收、验收失败、返工及部分交付。非隔离及未挂载分支不因 CLI 的 --branch 限制误报 UNKNOWN；不把 ref 内容等同于当前工作树。历史 done Plan 与在办 Plan 并存时提示在办交付。提示与实际记录一致，不越权推进、不误报实施中正常脏工作树，不将已移除节点、普通 closed Issue 或未合入 PR 当成交付证据。 |
| A5 保存及异常 | 以实际临时 Git 仓库验证批准文件、Graph 未提交及提交后的变化；多仓库独立提交、并发 revision 变化、CLI 缺失/损坏/失败、文档/路径非法、分页不完整分别验证。返回码与首行结果符合契约，未知事实不报通过，不自动写入文件或 index。 |
| A6 兼容与真实入口 | 保留并运行既有 Proposal/Plan 校验回归，确认共享解析取得正确字段且既有 CLI 输出、退出码、CI 契约不变；在隔离的注册测试空间或现有受控集成入口至少实际调用一次 CLI JSON 查询及检查器，验证真实字段、路径、Graph 快照和 Git 保存语义。用真实临时 Git 仓库核对普通项目非隔离工作树与未挂载隔离分支的文档来源，证明无需 --branch 查询即可核对相应事实，不混用其他分支内容。对实际不可用的 GitHub 查询用独立受控返回验证并注明未实测；不以自造 schema 当已验证接口。 |
| A7 技能及体验 | 核对 Design Basis 所列变更规约及实际受影响的正式英文技能、同目录本地化评审版、参考、现行中文规则镜像及 DESIGN 一致性并运行适用文档/技能门禁。使用至少“批准时漏登记”和“Issue Direct 实施交接”两种输入检查实际 Agent 提示与动作，或在没有可用独立 Agent 的环境中由实施者和评审者按相同场景核对并注明未作 Agent 实测；不虚构已验证 Agent 服从率。用户体验提示简洁、下一步明确及统一进度展示，技术验证由 Agent 完成。 |

## Review and Verification

- **Verdict**: PASS
- **Date**: 2026-12-21
- **Candidate**: `cfccc587450c2ad4d712aea5387598c6f81d3e7d` (delivery_base `af378b76e6c5a22758a1a9cf9bcf5503c1fc6998`, branch `ontology/wopal-workspace/unify-flow-verification`; Round 2 targeted re-review after `46c77bdaf92e76e546020e9eab5e184e22ef75a4`)
- **Reviewed scope**: 第二轮定点修复差异 `46c77bd..cfccc58`（4 files，+94/-22）及直接影响范围，逐项复核上轮 B-01 与 W-01–W-03 处置、回归测试、`docs/DESIGN-coding-workflow.md` 同步及只读边界。

### Findings

- 无新增 Blocker 或 Warning。上一轮全部 4 项发现已确认解决：
  - **B-01（已解决）**：`plan_document.py` 新增 `plan_project_candidates()` 复用 `_locate_plan()`，`verify-flow.py` 通过 `plan_owner()` 结合 `wopal space projects list --json` 消歧归档 `done/` 路径归属（不凭文档声明猜测），单测及真实 CLI 联调均已覆盖。
  - **W-01（已解决）**：`verify-flow.py` 对所有已解析正式交付来源无条件查询关联 Plan，Direct Proposal 路径与节点 UUID 均可检出冲突活跃 Plan。
  - **W-02（已解决）**：先定型当前交付对象（优先当前活跃 Plan 并清除历史 `done` 节点）再执行 `--deferred` / `--authorized-direct` 冲突判断与 `proposal()` 快照检查。
  - **W-03（已解决）**：无节点且已批准 Plan 与草稿并存时优先检查已批准 Plan 的提交与登记遗漏，仅在无已批准 Plan 时返回草稿 `WAIT`。

### Verification

- 本轮独立执行：`dev-flow` 完整单测与真实 Wopal CLI 隔离空间兼容性联调（`WOPAL_FLOW_TEST_CLI=<space>/projects/wopal-cli/bin/wopal` + Node `v24.21.0` 运行 `unittest discover -s skills/dev-flow/tests/python/unit`，92/92 项全部通过，含真实 `done/` Plan 与 Direct 冲突 Plan 联调）；真实 `wopal space projects list --json` 契约结构核实（`items[].id` 与 `total` 一致）；真实节点 `5f31a89f-fd2f-486c-8ba6-71c1a1339aa0` 只读实测（输出 `validating | WAIT`，exit 0）；`verify-proposals.py --require-review-fields`（PASS）；`verify-docset.py`（临时标准目录布局全量引用检查 PASS，13 文档 123 处本地引用零断链；工作树内 `--check-sync --base af378b76e6c5a22758a1a9cf9bcf5503c1fc6998` 同步项 `OK: code changes in 'skills/dev-flow' synced with DESIGN-coding-workflow.md`）。
- 复用上轮有效证据（本轮未触及）：真实 GitHub Issue 只读查询联调（`issue:github.com/vllm-project/agentic-api#683`）、`df-proposal` 单元测试（139 项通过）、`verify-agents.py`（PASS）。
- 未验证事项：独立 Agent 行为未实测（已按 A7 对“批准时漏登记”与“Issue Direct 实施交接”场景核对技能规约与脚本输出）。
