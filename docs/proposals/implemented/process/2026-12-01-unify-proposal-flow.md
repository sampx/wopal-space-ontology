# 统一 Proposal 与本体进化流程

Status: implemented

- **Class**: process
- **Created**: 2026-12-01
- **Review**: PASS — 2026-12-15
- **Approved**: 2026-12-10 — Sam
- **Authorized scope**: 本体项目内本决策规定的统一 Proposal、本体 Git 指导与脚本、公共 SOP 的本体 Direct 接入、装配与过时机制清理，以及正式评审写回规范（评审技能、Proposal 生命周期、Rook、C2C 及相关现状 DESIGN）；不包含其他项目的业务设计或代码实施（本体更名落地后，空间内外部文档/守则中受更名直接影响的机械引用同步由主控按目标仓库适用规则另行协调授权）。
- **Delivery**: direct

## Problem

本体进化和项目 Proposal 曾分别使用不同的判断条件、文档结构和实施状态。项目工作可能从 Issue、需求或优化讨论直接进入实施，缺少统一的设计变更判断。旧提案替代规则未支持在新设计完整验收后将其有效内容合并回既有决策文档，导致 Agent 必须在实施前面对难以稳定判断的分类，或产生大量碎片化记录。

本体侧还并存另一套流程：`dev-proposal` 负责项目提案，旧 `ontology-evolution` 提案模式及其 EVO 状态机承载本体进化。两者在提案准入、归属、批准字段、生命周期和交付路径上互相重叠，本体实施无法复用公共实施 SOP，维护两套文档规范的成本持续增长。

目标是把 `dev-proposal` 更名为 `df-proposal`，统一提案判定、单项目归属和合并收尾；本体采用统一 Proposal 规范，同时保留本体专有入口与 EVO 安全能力，并接入公共实施 SOP。

## Design Basis

- [开发工作流总提案](../../../../../docs/products/wopal-space/proposals/implemented/architecture/2026-11-20-development-governance.md) 与 [统一开发流程与公共 SDK](../../../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-12-02-unify-development-flow.md) 规定统一入口、授权与状态归属；本决策是其子提案 6。前置子提案 4（WopalSpace service/SDK）与[子提案 5（CLI 适配）](../../../../../projects/wopal-cli/docs/proposals/implemented/architecture/2026-12-02-integrate-development-flow-sdk.md)已交付，本机 CLI 0.4.0 提供新版 DF 查询与记录命令。普通项目与 Plan 的技能完整接入归后续子提案 7。
- [现行工作流](../../../DESIGN-coding-workflow.md)、[本体进化](../../../DESIGN-evolution.md)、[CLI Evolution](../../../../../projects/wopal-cli/docs/DESIGN-evolution.md)、[装配设计](../../../DESIGN-assembly.md) 保留本体专有安全、观察、能力归属及灵活装配约束。本决策改变上述装配设计中旧的 Protected Paths 固定路径防删与提交前自动恢复决定：本体侧退出已随旧 EVO 退出的提交保护且不重建；Ellamaka 同步服务（`wopal space sync`）中仍实际存在的同步保护代码不在本决策范围内，另行协调 Ellamaka 清理，清理前 `DESIGN-assembly.md` 如实描述其遗留同步行为。
- [`df-proposal`](../../../../skills/df-proposal/SKILL.md) 与 [`dev-doc-master`](../../../../skills/dev-doc-master/SKILL.md) 建立了目标方案/现状设计分离、五点契约覆盖、GLOSSARY、评审、提案迁移与冻结归档标准；本决策只改变与统一门禁和生命周期冲突的部分，不重建这些能力。

## Decision

### Proposal admission

每次开始实施前，Agent 必须核查相关现行设计、已有决策、当前授权与真实代码。唯一的判断原则是本次实施是否能够完全遵循已经确定的设计决定。普通项目使用同一设计变更判定原则，不按任务规模、文件数或用户措辞决定是否需要提案。本体 bug fix 与进化是明确的特殊入口：一律通过本体 Proposal，不使用 Issue；纯同步、装配等维护沿用已有授权机制。

| 情况 | 行为 |
|---|---|
| 普通项目在已确定的行为、责任、接口与约束内修复或实现 | 按明确授权实施，不强制提案；必要时修正文档事实 |
| 本体 bug fix 或能力进化 | 统一通过本体 Proposal，独立评审与用户批准后实施；不使用 Issue |
| 目标要求新增或调整现行设计决定 | 新建 Proposal，确定目标方案、独立评审、用户批准后实施 |
| 尚不能确认已有设计是否授权目标 | 调查、讨论并确定设计，不擅自开工 |
| 实施中发现必须调整已获批但尚未验收的方案 | 停止受影响的实施，取得用户明确调整授权并维护当前 Proposal，重新核验相关证据 |
| 已实施的设计需要改变 | 统一创建新 Proposal，不提前改写旧决定 |

项目级提案只针对一个项目，拥有该项目内的目标设计、授权范围及验收，不将其他项目的生产变更写入其实施范围。涉及多个项目的目标由产品级 Proposal 协调，各项目分别编写子提案；引用其他项目的契约或依赖不构成修改权限。当本体能力更名导致其他仓库的既有机械引用（如项目 `docs/AGENTS.md` 中的技能名称或校验脚本路径）失效时，引用同步属于目标仓库的事实同步，不纳入本体提案实施范围，而在本体更名正式落地后由空间主控按目标仓库适用规则另行协调授权执行；只处理受更名直接影响的引用与校验入口，不修改其他项目的业务设计或代码，冻结历史不追溯修改。

此原则替换按少于 10 个文件、是否专门验证等判断正式提案的旧规则，以及本体 defect/进化可绕过 Proposal 的 instant 入口。稀疏安全 commit 仍可用于实施和既有授权的纯维护，不构成 bug fix/进化免提案的授权。观察与归纳继续由本体进化管理，形成正式设计前遵循用户确认要求；不向本体 fork 或 upstream 自动创建 Issue。

### A single proposal specification

`dev-proposal` 更名为 `df-proposal`；项目与本体的正式 Proposal 沿用其最新文档结构、类别、批准字段及 proposed / approved / implemented / rejected 生命周期；archived 是冻结位置而非新状态。Proposal 不保存 Task、逐任务 Done、工作树及实施 Stage。保留本体必要的能力归属、Assembly Intent 等领域设计内容，定义于目标设计而非另一套模板。独立方案评审按目标 Proposal 模式进行，不将本体 Proposal 当 Plan 审查。

本体的 Proposal 随本体仓库版本控制保留，不混入空间运行态 Graph。新本体提案统一使用本体仓库 `docs/proposals/{lifecycle}/{class}/yyyy-mm-dd-<slug>.md`；同步 `df-proposal` 路径及格式契约、Maka 权限、稀疏范围和装配引用。Proposal 查询由 CLI 0.4.0 的 `wopal space proposal list/view` 提供，来源为版本化文档，不要求已有 Flow Node。既有冻结归档原样保留，不批量迁移，不恢复 archived 为现行权威。新 Proposal 查询只支持新格式，旧历史直接查阅原始文档。

### Post-acceptance consolidation

所有设计变更先创建新的目标 Proposal，实施前不判断是否应该更新既有 implemented 文件。只有整个批准范围完成、独立评审与用户验收通过之后，在正式交付的设计文档收尾中，`df-proposal` 进行迁移与合并判断。

默认新 Proposal 迁入 implemented 并与既有受影响记录建立准确的替代/保留关系。主控认为合并能让一份已有 active implemented Proposal 更好承担长期设计知识时，提出具体合并对象和保留内容，获得用户明确确认后实施；无确认不合并。合并保留仍生效的决定、必要理由、剩余风险和代价，修复所有受影响入链，在正式交付提交说明或既有交付证据中明确吸收来源 Proposal 身份、用户批准/验收依据与对应 Git 版本，可追溯合并前后内容；复用现有 Git 历史与证据，不另设审计账本；现有校验器覆盖本体新路径及受影响的入链。旧记录不能在批准或部分交付时改写；已冻结归档永不编辑。被吸收的记录只有获准删除且独特内容完整保留、入链修复后才删除，否则按现有适用规则保留或归档。新旧记录不同时声称矛盾的决定仍有效。

`dev-doc-master` 负责依据验证结果更新现状 DESIGN 与 GLOSSARY；在相关设计句子后以相对链接关联最终 implemented 决策文档，禁止预链接尚未实施或被拒绝的 Proposal。实施评审核查授权到真实结果到现状文档的一致性；同交付完成收尾，禁止通过文档修改扩大已批准设计。验收通过后的最终文档收尾仅限于已批准和已验收范围内的纯文档定稿（Proposal 迁移/获准合并、现状 DESIGN 与 GLOSSARY 同步、入链修复）。正式合并或收尾落定前，主控须完成三项收尾复核：（1）核对收尾提交相对已评审/已验收 `reviewCommit` 的实际 diff，确认仅包含纯文档收尾，无代码或行为变更、无超出已批准设计的扩写；（2）若涉及 Proposal 合并或吸收，确认仍生效的决定、必要理由、剩余风险/代价与来源追溯完整保留且新旧记录无矛盾宣称；（3）运行适用文档门禁（`verify-proposals.py`、`verify-docset.py` 及适用规则校验），确认受影响链接与格式全部通过。纯文档收尾通过复核与门禁后不重复完整实施评审；若收尾中发现需要实质性变更（代码/行为调整或已批准设计决定变更），须停止合并，按原授权与评审规则回到实施、重新评审与验收流程。没有设计变更的事实同步仍按既定规范处理。用户明确放弃整项未交付 Proposal 时迁入 rejected；仅放弃某个 Flow Node 不自动拒绝整个 Proposal，已正式交付部分的真实决策与证据必须保全，过程产物由用户与 Agent 商议处理，不自动回滚或删除。

### Formal review writeback

正式 Proposal 的方案评审、实施评审及其复评，每轮由实际评审者本人写回并验证，`PASS`、`REVISE`、`BLOCK` 一视同仁；受派评审即包含记录写回职责，不另请授权。方案评审只维护头部 `Review` 行和 `## Review`；实施评审只维护 `## Review and Verification`，保留方案评审记录。评审者不代作者或实施者修改目标设计、代码、测试或验收条件，不代用户批准或验收。审计、途中检查及无 Proposal 的评审不因此新增写回要求。

主控提供可写的正式提案路径和受检版本；使用固定快照取证时，两者分别指明。若实际权限不足、版本不匹配或存在并发冲突，说明写回未完成；主控解决阻碍，评审者本人继续写回，主控不代填。C2C 正式评审以原提案回写为完成条件，会话报告只是补充。统一评审技能及其生命周期参考、Rook 角色、C2C 委派协议和相关现状 DESIGN，不改变 Graph、Git 或其他项目的流程。

### Evolution delivery

本体正式 Proposal 以注册空间分支为批准和交付基线。主 Agent 加载 `dev-flow` 公共实施 SOP，调用 `wopal space df create/update/remove/status` 记录 Graph 四状态及事实，`df-implement` 专注实施质量，`df-implement-review` 独立评审。CLI 不控制流程，不推进 Proposal 状态。默认隔离，仅在用户明确授权时才直接在注册空间分支执行非隔离 Direct 实施；Direct 不等于默认改注册分支。验收与集成的先后由主控按 SOP 与用户授权处理；当前切换覆盖本体 Direct（含默认隔离与经授权的非隔离 Direct），Plan 路径在子提案 7 完成后启用。

本体仓库的 Git 写操作由主 Agent 在本决策交付的技能指导与脚本下用原生 Git 完成，不依赖任何 service 或 CLI 写命令。装配选择继续由现有 `wopal space capability add/remove` 承担。本体隔离交付在用户验收通过后、正式合入注册空间分支之前，先由 `df-proposal` 与 `dev-doc-master` 在隔离源分支完成最终文档收尾并提交，经主控完成上述收尾 diff 复核、追溯核查与适用文档门禁后，再执行合并；随后补齐 Graph 的 `delivery.landedCommit` 并更新 `done`，Graph 更新失败先核对真实 Git/文档再补记录。

经用户明确授权的非隔离 Direct 直接在本体注册目录 `.wopal` 与当前注册空间分支上实施：同样经 `wopal space df create/update/remove/status` 走完 `pending` → `implementing` → `validating` → `done` 四状态闭环，不跳过独立实施评审（`df-implement-review`）、用户验收或最终文档收尾与门禁复核；按已交付 SDK/CLI 契约，Graph 的 `worktree` 如实记录 `relativePath` 为 `.wopal`、当前注册空间分支与实施前起始 `baseCommit`，绝不虚构隔离工作树；`reviewCommit` 锚定工作提交，验收与收尾复核通过后按注册分支上的真实落地提交记录 `delivery` 并更新 `done`。

Fork 和 Clone 都可本地进化、提交并合入注册空间分支，并经独立授权同步至本地 Ontology main；Clone 不向上游贡献、不自动向 origin push，保留本地独有成果；Fork 继续使用既有同步及独立授权的贡献 PR 机制。保持 remote 拓扑、装配范围与私有内容保护；不为本体创建 Issue，不自动同步或贡献。

### Ontology Git operation guidance

本体仓库的稀疏检出、隔离工作树、提交、验证视图切换、合并与回退不再由 service 或 CLI 命令执行，而是由 `ontology-evolution` 的操作指导与一个只建隔离工作树的脚本承担。指导写在 `references/ontology-git.md`，按需读取；脚本放在 `scripts/ontology-worktree.sh`，与技能同目录装配。

只把「建工作树」做成脚本，因为这一步没有判断空间：必须从注册空间分支切、必须继承当前稀疏范围、必须落在约定目录、必须能自检；写错一条命令就可能让 Agent 拿到空壳目录或把范围搞坏。合并与冲突依赖真实历史形状，需要 Agent 看情况并由用户拍板，程序化封装无法穷举合法分支。确定性的创建与自检交给脚本，需要判断的部分只给原则。

脚本 `scripts/ontology-worktree.sh` 只做创建与自检：`create <slug> [--reuse [--base-commit <sha>]]` 从当前注册空间分支 HEAD 创建 `ontology/<space>/<slug>` 分支与 `.worktrees/ontology-<slug>` 工作树，继承当前稀疏范围并打印实际身份（branch、baseCommit 及证据来源、worktree 路径、稀疏范围条目数，以及注册空间分支当前 HEAD 与辅助 `merge-base`）；脚本不做提交、不做合并、不解决冲突、不切换 `.wopal` 当前分支、不删除任何分支或工作树、不读写 `space-meta.json`、不触碰其他 worktree。`<slug>` 沿用 1–24 字符小写 `[a-z0-9-]` 约束且首尾为 `[a-z0-9]`、禁止 `--`，超限或非法直接拒绝，不截断。

冲突防护、复用基线校验与部分失败恢复契约：

- **无 `--reuse` 冲突拒绝**：创建前检查目标分支 `ontology/<space>/<slug>` 是否已存在、是否已被其他工作树占用、目标目录 `.worktrees/ontology-<slug>` 是否已存在；命中任一条件直接拒绝且不做任何写入，不覆盖、不静默复用。
- **`--reuse` 归属与真实基线校验**：仅用于重新挂载已存在且归属已核实的隔离分支。先确认目标分支存在、未被任何工作树占用且目标目录未被占用；`merge-base` 仅用于辅助核查，不能单独证明原始创建基线（例如隔离分支的部分提交经 fast-forward 进入注册分支后，即使全程无 merge commit，`merge-base` 也会前移）。原始 `baseCommit` 只接受两类可信现有证据，不新建状态账本：（1）优先使用已有 Flow Node 记录的 `baseCommit`（由主控读取并通过 `--base-commit <sha>` 传入），脚本校验该提交对象真实存在且为目标隔离分支的祖先；（2）无已有 Flow Node 时，仅当该分支的原生 Git 创建 reflog 完整可核实（首条 reflog 记录明确为 `branch: Created from ...`，指向的创建提交真实存在且为目标隔离分支的祖先），才据此确认原始 `baseCommit`。若上述两类证据均缺失、不可核实，或与辅助 `merge-base` / 祖先检查矛盾，则直接拒绝复用并报告原因，绝不猜测基线、绝不把 `merge-base` 或推进后的注册分支 HEAD 冒充为原 `baseCommit`。复用成功时同时打印当前注册分支 HEAD 与辅助 `merge-base`。
- **部分失败现场保留与安全重试**：若创建分支、挂载工作树、写入稀疏范围或物化自检在任意中间步骤失败，脚本以非零退出码立即终止，不自动删除分支、不自动删除或重置工作树目录、不静默覆盖或回滚，并明确输出已完成步骤、失败步骤与原因、以及当前残留的分支和目录路径。主控先检查现场并按 `references/ontology-git.md` 安全处置（确认无独有/未保存内容后，仅剩分支且归属已核实时可用 `--reuse` 挂载，否则手工清理残留后再重跑），不依赖脚本自动清理重试。

指导 `references/ontology-git.md` 按五块组织，不写命令流水线：

1. **禁区**：列出在本体仓库上绝对不执行的命令及其原因与替代做法。至少覆盖 `git add -A` / `git add .`（稀疏范围关闭时会把磁盘上不存在的跟踪文件当删除提交）、`git reset --hard`、`git clean -fd`、`git checkout -- .`、`git stash`（会连带收走他人未提交工作）、`git add --sparse` 当作扩宽范围（下次范围重算会把文件扫出磁盘）、以及在共享本体仓库上未经用户授权的 `push` / `commit --amend` / 历史改写。
2. **每步前置检查**：包括当前分支与目标 ref 是否就是预期那个、目标分支顶端是否有他人新提交、工作区与 index 是否有脏改动、稀疏范围与 index 是否一致、是否处于未完成的 merge/rebase/cherry-pick 状态。验证视图切换与工作树释放另有专门前置检查，`git status` 默认看不到被忽略文件，不足以证明可以安全释放。历史私有资产不得进入共享提交：新版装配模型不再有持久化 `private` 选择，但存量空间可能仍保留该类记录（`space-meta.json` 的遗留条目）。提交前若发现本次写集包含这些私有选择对应的路径，或某内容的共享归属尚未确认，停止涉及这些内容的提交并报告用户，不因文件属于本次任务写集就默认它可以进入共享本体 Git 历史；不恢复 `private` 功能、不建设兼容层、不自动迁移或清理历史状态。不满足即停下汇报，不自行变通。
3. **每步事后验证**：「没有报错」不等于成功。要求核对实际 ref 位置、`git status` 结果、稀疏范围与磁盘文件是否仍然一致。合并结果按实际内容验证：squash 合并后目标分支不包含原始提交 SHA，不能据此判定失败；只有保留历史的合并才用提交祖先关系作为证据。反过来也不能仅凭命令成功就删除源分支，须先确认交付内容与授权范围一致。
4. **必须停下来问用户的情形**：出现合并冲突、出现预期之外的提交或分支推进、稀疏状态看起来不一致、需要删除分支或工作树、需要丢弃未合并提交、需要动共享本体仓库、需要 push 或贡献。冲突处理只写原则：先看清两边各自改了什么并报告，由用户决定保留哪边，不自动选边、不自动 `--ours` / `--theirs`。
5. **本体专有注意事项**：
   - **稀疏 pattern 分两类**：目录 pattern 必须恰好一个尾斜杠（`/skills/x//` 不报错但匹配不到任何文件）；文件 pattern 不带尾斜杠（如 `/.gitignore`、`/assembly/archetypes/coding.yaml`）。继承范围时保持原始语义，不把文件 pattern 改成目录 pattern，也不给文件 pattern 加尾斜杠。
   - **强制物化内容必须实际存在**：`.gitignore` 等被稀疏范围覆盖的必需文件在目标工作树中必须真实存在，不能因为提交成功就假定已物化。
   - **退出旧的 Protected Paths 防删与自动恢复机制（区分本体提交侧与同步服务侧）**：本体技能、脚本与规则中不以新的脚本、硬编码路径集合、特殊规则或专项验收门禁重新实现固定路径防删/自动恢复。合法的已授权装配重构允许修改、删除或重命名相关装配定义或根文件；误删、越权与功能破坏依靠 Proposal 授权、原生 Git 安全规范、独立实施评审及实际装配引用完整性验证保障。同时按代码事实区分两处实现入口：（1）原 EVO 提交侧的保护已随旧 EVO 命令退出，`docs/DESIGN-assembly.md` 及本体规则中关于 EVO 写入命令自动恢复受保护路径的描述已清理；（2）Ellamaka 同步服务（`wopal space sync` 对应的 `assembly-ops.ts`、`sync.ts`）中目前仍存在受保护路径恢复代码，须另行协调 Ellamaka 单独完成代码清理——在 Ellamaka 清理落地前，`DESIGN-assembly.md` 继续如实标注该遗留同步行为，待 Ellamaka 清理交付时再同步移除。其余稀疏检出与工作现场保护（如 `.gitignore` 等必需文件实际物化核对、稀疏范围安全、未跟踪/忽略文件保护）保持有效。
   - **新能力先扩宽范围再按名暂存**：扩宽稀疏范围后按名暂存，不使用 `-A`；`git add --sparse` 不等于扩宽范围。
   - **装配引用完整性**：删除或重命名完整资产（例如技能更名）时，必须检查完整 Git 树中全部适用装配单的引用仍然可解析，不能只扫描当前稀疏目录下看得见的装配单。漏改某个类型的装配单会让 Git 提交与合并照常成功、当前空间照常工作，但其他空间装配该能力时失败。
   - **正式合并后核对实际物化**：合并成功不等于新能力已正确物化与加载，须核对目标工作树的实际装配范围与磁盘内容；需要改变装配选择时继续使用现有 `wopal space capability add/remove`，不手工改 `space-meta.json`；完成实际装配验证后才记录 Graph 的 `done`。
   - **验证视图切换前先让新能力真正物化**：把 `.wopal` 切到隔离分支给用户验证之前，先根据目标分支实际需要的路径计算稀疏范围，与当前范围取安全并集后扩宽，再切换；切换后确认待验证的新增能力（例如新技能目录）确实出现在磁盘上并能被运行时加载，才邀请用户验证。只切换分支不扩宽范围，会让新增能力停留在范围外、磁盘上看不见。
   - **验证视图切换与工作树清理**：Git 不允许同一分支同时在两个工作树检出，切换前必须先安全释放隔离工作树的分支占用。释放前检查 tracked、staged、untracked、ignored 与子仓库独有内容（须用能看到 ignored 的状态查询，普通 `git status` 不足以证明）；发现独有内容即保留现场并停下，不清理。切换前核对目标树与本地文件的覆盖冲突，并确认该隔离分支当前未被其他工作树占用。验证结束后回到注册分支，重新核对稀疏范围与工作现场。切换期间不合并、不同步、不贡献。

指导与脚本共同保证：Agent 不会在稀疏检出状态下产出「提交成功但运行时看不见」的文件，不会把范围外的文件当删除提交，不会漏改其他类型的装配单导致其他空间装配失败，不会在切换验证视图时丢失被忽略或子仓库的本地内容，也不会绕过用户授权改动共享本体。合并结果是否正确由 Agent 报告事实、用户拍板，不由程序静默决定。

本决策只修改本体内技能、规则、模板、校验、角色权限及相应现状设计。业务实现由[子提案 4（Ellamaka）](../../../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-12-02-unify-development-flow.md)负责，CLI 适配、旧 EVO 命令及独立 CLI Capability Protocol 退出由[子提案 5（CLI）](../../../../../projects/wopal-cli/docs/proposals/implemented/architecture/2026-12-02-integrate-development-flow-sdk.md)负责。存量旧格式提案由 Agent 手工整理，保留原始记录和工作成果，不双写、不开发转换或兼容功能。历史及失败现场保留。

### Skills and assembly

沿用既有空间装配设计，不按 Coding/非 Coding 隔离、复制或拆分工程技能，不新增统一装配机制或强制固定技能清单，也不新增独立技能承载本体 Git 操作。保持所有现行空间类型默认可进行本体进化；在现有 archetype（包括 Content）中补齐统一流程真实依赖的公共技能（`df-proposal`、`dev-flow`、`df-proposal-review`、`df-implement`、`df-implement-review` 及其实际必需依赖），不额外装配无关 Coding 规则或复制技能。用户按需要灵活装配技能，显式移除依赖时提示补齐，不绕过流程与权限门禁；工程技能的触发由真实工作对象、授权和阶段决定。直接将 `dev-proposal` 更名为 `df-proposal` 并更新本体仓库内全部默认装配单、技能引用、角色权限、命令、脚本、校验器和现状设计，保证本体完整 Git 树内全部引用可解析；不为技能更名开发兼容别名、兼容层或自动迁移机制，也不增加专项迁移门禁，如其他用户空间在本地个性化配置（`include`/`exclude`）中仍引用旧技能名，仅提醒其自行按需调整（尤其 `exclude` 中的技能名）。本体仓库之外、本空间内受更名直接影响的外部机械引用（如各项目 `docs/AGENTS.md` 中的技能名与 `verify-proposals.py` 路径）不纳入本决策的本体实施范围，在本体更名正式落地后由主控按各目标仓库适用规则另行协调授权完成事实同步；仅更新受更名直接影响的引用与校验入口，不改动其他项目的业务设计或代码，冻结历史不追溯。复用 `dev-doc-master`、`df-proposal-review`、`df-implement`、`df-implement-review`；`ontology-evolution` 保留本体专业职责（观察、归纳、能力归属、装配、稀疏安全、同步、贡献）并使用 `references/ontology-git.md` 与 `scripts/ontology-worktree.sh`，不维护另一套实施状态机。`git-worktrees` 技能不改动：它只服务 `projects/` 下的普通项目，不承担本体稀疏检出与空间分支语义。不因统一流程而调整角色体系或无关专业规则。保留 `dev-flow`，公共 SOP 的本体 Direct 接入属于本决策；普通项目 Issue/Proposal/Plan 实施、Plan 创建组织、项目级 Issue 管理及旧 Python 状态机退出属于子提案 7，不新增 `df-plan`、`df-issue`。真实旧 CLI JSON 消费者与命令引用改用子提案 5 的普通 JSON 契约（或 SDK），不残留旧 `--api-version`/独立机器协议；普通项目未切换的旧流程暂缓，7 再退出，不维护兼容分支。

## Design Decisions

- **只把创建隔离工作树交给脚本**：合并、冲突与回退依赖真实历史形状，需要看情况并由用户拍板，程序化封装无法穷举合法分支；固定的创建与自检（继承稀疏范围、身份校验、冲突拒绝、失败现场保留）没有判断空间，值得脚本化。把需要判断的部分留给 Agent 与用户，比写一套自动合并状态机更可靠也更简单。
- **正式评审记录由评审者本人写回**：记录写回是评审的一部分，受派评审即包含该职责；主控只提供可写的正式提案路径与受检版本，不转录会话报告、不代填。会话报告仍可作为补充，但不能冒充记录。
- **不为 `dev-proposal` 更名做兼容别名或自动迁移**：保留旧技能名等于长期维护双份身份，文档、装配单和校验入口会持续分叉；硬切换能让失效的引用立刻暴露并集中修复，代价是需要一次性清理本体树内全部引用。
- **Direct 不降低评审与验收**：非隔离实施只是省去工作树隔离，独立实施评审、用户验收、文档收尾复核与门禁照常执行；Graph 记录真实的 `.wopal` 路径和起始基线，不虚构隔离工作树。

## Consequences

- Ellamaka 同步服务 `wopal space sync` 仍保留 Protected Paths 的同步侧恢复代码，本决策不覆盖该代码；在 Ellamaka 单独清理前，`docs/DESIGN-assembly.md` 继续如实描述该遗留同步行为，正文不得提前删除。
- 本体仓库之外其他项目的 `docs/AGENTS.md`、校验入口等机械引用不随本体更名同步修改，正式落地后需由主控按各目标仓库规则另行授权同步；在此之前这些仓库中的旧技能名引用不可用。
- 旧格式 `docs/evolutions/` 记录已随目录移除，历史保留于 Git，不做批量迁移、兼容别名或双写；存量还需要继续的工作必须由 Agent 手工核对授权、进度与证据后再登记。
- `scripts/ontology-worktree.sh` 失败时不自动清理或回滚现场，残留的分支与目录需要主控核对归属后手工处置，可能留下需要额外确认的中间现场。
- `verify-proposals.py` 只做单快照静态检查；归档正文篡改、把 `implemented/` 原地改写成不同决定等跨历史变化仍依赖 Agent 规则与独立评审，不由脚本证明。
- 评审记录写回只由校验器检查段名与结论行，写回者身份由流程与评审者纪律约束，不能通过工具自动证明。
