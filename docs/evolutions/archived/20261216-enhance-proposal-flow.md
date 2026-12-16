# enhance-proposal-flow

## Metadata

- **Type**: enhance
- **Project Path**: .wopal
- **Created**: 2026-12-01
- **Stage**: draft
- **Approved**: 2026-12-10 — Sam
- **Supplemental approval**: 2026-12-15 — Sam；在本次 P6 隔离交付中纳入正式评审写回规范。
- **Authorized scope**: 本体项目内本提案规定的统一 Proposal、本体 Git 指导与脚本、公共 SOP 的本体 Direct 接入、装配与过时机制清理，以及正式评审写回规范（评审技能、Proposal 生命周期、Rook、C2C 及相关现状 DESIGN）；不包含其他项目的业务设计或代码实施（本体更名落地后，空间内外部文档/守则中受更名直接影响的机械引用同步由主控按目标仓库适用规则另行协调授权）。
- **Delivery**: direct
- **Mode**: (none)
- **Worktree**: (none)
- **Branch**: (none)
- **Base Commit**: (none)
- **Final Commit**: (none)

## Scope Assessment

- **Complexity**: High — 本体多技能契约联动。
- **Confidence**: High — 方向、核心边界与评审决定已确认，前置 SDK 与 CLI 0.4.0 的 DF 查询接口已交付并验证可用。

## Goal

将 dev-proposal 更名为 df-proposal，统一提案判定、单项目归属和合并收尾；保留本体 Proposal 专有入口与 EVO 安全能力，接入公共实施 SOP。

## Technical Context

### Problem

本体进化和项目 Proposal 分别具有不同的判断条件、文档结构和实施状态。项目工作可能从 Issue、需求或优化讨论直接进入实施，缺少统一的设计变更判断。旧提案替代规则还未支持在新设计完整验收后将其有效内容合并回既有决策文档，导致 Agent 必须在实施前面对难以稳定判断的分类或产生大量碎片化记录。

### Design Basis

- [开发工作流总提案](../../../docs/products/wopal-space/proposals/proposed/architecture/2026-11-20-development-governance.md) 与 [统一开发流程与公共 SDK](../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-12-02-unify-development-flow.md) 规定统一入口、授权与状态归属；本提案为子提案 6，前置依赖子提案 4（WopalSpace service/SDK）与[子提案 5（CLI 适配）](../../../projects/wopal-cli/docs/proposals/implemented/architecture/2026-12-02-integrate-development-flow-sdk.md)均已交付，本机 CLI 已更新至 0.4.0 且新版 DF 查询命令已验证可用。普通项目与 Plan 的技能完整接入属于后续子提案 7。
- [现行工作流](../DESIGN-coding-workflow.md)、[本体进化](../DESIGN-evolution.md)、[CLI Evolution](../../../projects/wopal-cli/docs/DESIGN-evolution.md)、[装配设计](../DESIGN-assembly.md) 保留本体专有安全、观察、能力归属及灵活装配约束。本提案明确变更上述装配设计中旧的 Protected Paths 固定路径防删与提交前自动恢复决定：本体侧退出已随旧 EVO 退出的提交保护且不重建；Ellamaka 同步服务（`wopal space sync`）中仍实际存在的同步保护代码不在本提案范围内，另行协调 Ellamaka 清理，清理前 `DESIGN-assembly.md` 如实反映其遗留现状。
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

项目级提案只针对一个项目，拥有该项目内的目标设计、授权范围及验收，不将其他项目的生产变更写入其实施范围。涉及多个项目的目标由产品级 Proposal 协调，各项目分别编写子提案；引用其他项目的契约或依赖不构成修改权限。当本体能力更名导致其他仓库的既有机械引用（如项目 `docs/AGENTS.md` 中的技能名称或校验脚本路径）失效时，引用同步属于目标仓库的事实同步，不纳入本体提案实施范围，而是在本体更名正式落地后由空间主控按目标仓库适用规则另行协调授权执行；仅处理受更名直接影响的引用与校验入口，不得借此修改其他项目的业务设计或代码，冻结历史不追溯修改。此规则明确替换 dev-proposal 及 lifecycle 参考中允许跨项目决定由主导项目独占的旧条款，并落实到模板指导、评审及验收。

此原则替换 ontology-evolution 中按少于 10 个文件、是否专门验证等判断正式提案的旧规则，以及本体 defect/进化可绕过 Proposal 的 instant 入口。稀疏安全 commit 仍可用于实施和既有授权的纯维护，不构成 bug fix/进化免提案的授权。观察与归纳继续由本体进化管理，形成正式设计前遵循用户确认要求；不得向本体 fork 或 upstream 自动创建 Issue。

#### A single proposal specification

将现有 dev-proposal 技能更名为 df-proposal，项目与本体的正式 Proposal 沿用其最新文档结构、类别、批准字段及 proposed / approved / implemented / rejected 生命周期；archived 是冻结位置而非新状态。Proposal 不保存 Task、逐任务 Done、工作树及实施 Stage。保留本体必要的能力归属、Assembly Intent 等领域设计内容，定义于目标设计而非另一套模板。独立方案评审按目标 Proposal 模式进行，不将本体 Proposal 当 Plan 审查。

本体的 Proposal 随本体仓库版本控制保留，不混入空间运行态 Graph。新本体提案统一使用本体仓库 `docs/proposals/{lifecycle}/{class}/yyyy-mm-dd-<slug>.md`；同步 df-proposal 路径及格式契约、Maka 权限、稀疏范围和装配引用。Proposal 查询由已交付的 `wopal space proposal list/view`（CLI 0.4.0）提供，来源为版本化文档，不要求已有 Flow Node。既有冻结归档原样保留，不批量迁移，不恢复 archived 为现行权威。新 Proposal 查询只支持新格式，旧历史直接查阅原始文档。

#### Post-acceptance consolidation

所有设计变更先创建新的目标 Proposal，实施前不判断是否应该更新既有 implemented 文件。只有整个批准范围完成、独立评审与用户验收通过之后，在正式交付的设计文档收尾中，df-proposal 进行迁移与合并判断。

默认新 Proposal 迁入 implemented 并与既有受影响记录建立准确的替代/保留关系。主控认为合并能让一份已有 active implemented Proposal 更好承担长期设计知识时，提出具体合并对象和保留内容，获得用户明确确认后实施；无确认不合并。合并保留仍生效的决定、必要理由、剩余风险和代价，修复所有受影响入链，在正式交付提交说明或既有交付证据中明确吸收来源 Proposal 身份、用户批准/验收依据与对应 Git 版本，可追溯合并前后内容；复用现有 Git 历史与证据，不另设审计账本；现有校验器覆盖本体新路径及受影响的入链。旧记录不能在批准或部分交付时改写；已冻结归档永不编辑。被吸收的记录只有获准删除且独特内容完整保留、入链修复后才删除，否则按现有适用规则保留或归档。新旧记录不同时声称矛盾的决定仍有效。

dev-doc-master 负责依据验证结果更新现状 DESIGN 与 GLOSSARY；在相关设计句子后以相对链接关联最终 implemented 决策文档，禁止预链接尚未实施或被拒绝的 Proposal。实施评审核查授权到真实结果到现状文档的一致性；同交付完成收尾，禁止通过文档修改扩大已批准设计。验收通过后的最终文档收尾仅限于已批准和已验收范围内的纯文档定稿（Proposal 迁移/获准合并、现状 DESIGN 与 GLOSSARY 同步、入链修复）。正式合并或收尾落定前，主控须完成三项收尾复核：（1）核对收尾提交相对已评审/已验收 `reviewCommit` 的实际 diff，确认仅包含纯文档收尾，无代码或行为变更、无超出已批准设计的扩写；（2）若涉及 Proposal 合并或吸收，确认仍生效的决定、必要理由、剩余风险/代价与来源追溯完整保留且新旧记录无矛盾宣称；（3）运行适用文档门禁（`verify-proposals.py`、`verify-docset.py` 及适用规则校验），确认受影响链接与格式全部通过。纯文档收尾通过复核与门禁后不重复完整实施评审；若收尾中发现需要实质性变更（代码/行为调整或已批准设计决定变更），须停止合并，按原授权与评审规则回到实施、重新评审与验收流程。没有设计变更的事实同步仍按既定规范处理。用户明确放弃整项未交付 Proposal 时迁入 rejected；仅放弃某个 Flow Node 不自动拒绝整个 Proposal，已正式交付部分的真实决策与证据必须保全，过程产物由用户与 Agent 商议处理，不自动回滚或删除。

#### Formal review writeback

正式 Proposal 的方案评审、实施评审及其复评，每轮由实际评审者本人写回并验证，`PASS`、`REVISE`、`BLOCK` 一视同仁；受派评审即包含记录写回职责，不另请授权。方案评审只维护头部 `Review` 行和 `## Review`；实施评审只维护 `## Review and Verification`，保留方案评审记录。评审者不代作者或实施者修改目标设计、代码、测试或验收条件，不代用户批准或验收。审计、途中检查及无 Proposal 的评审不因此新增写回要求。

主控提供可写的正式提案路径和受检版本；使用固定快照取证时，两者分别指明。若实际权限不足、版本不匹配或存在并发冲突，说明写回未完成；主控解决阻碍，评审者本人继续写回，主控不代填。C2C 正式评审以原提案回写为完成条件，会话报告只是补充。统一评审技能及其生命周期参考、Rook 角色、C2C 委派协议和相关现状 DESIGN，不改变 Graph、Git 或其他项目的流程。

#### Evolution delivery

本体正式 Proposal 以注册空间分支为批准和交付基线。主 Agent 加载 dev-flow 公共实施 SOP，调用 `wopal space df create/update/remove/status` 记录 Graph 四状态及事实，df-implement 专注实施质量，df-implement-review 独立评审。CLI 不控制流程，不推进 Proposal 状态。默认隔离，仅在用户明确授权时才直接在注册空间分支执行非隔离 Direct 实施；Direct 不等于默认改注册分支。验收与集成的先后由主控按 SOP 与用户授权处理；本次切换覆盖本体 Direct（含默认隔离与经授权的非隔离 Direct），Plan 路径在子提案 7 完成后启用。

本体仓库的 Git 写操作由主 Agent 在本提案交付的技能指导与脚本下用原生 Git 完成，不依赖任何 service 或 CLI 写命令。装配选择继续由现有 `wopal space capability add/remove` 承担。本体隔离交付在用户验收通过后、正式合入注册空间分支之前，先由 `df-proposal` 与 `dev-doc-master` 在隔离源分支完成最终文档收尾并提交，经主控完成上述收尾 diff 复核、追溯核查与适用文档门禁后，再执行合并；随后补齐 Graph 的 `delivery.landedCommit` 并更新 `done`，Graph 更新失败先核对真实 Git/文档再补记录。

经用户明确授权的非隔离 Direct 直接在本体注册目录 `.wopal` 与当前注册空间分支上实施：同样经 `wopal space df create/update/remove/status` 走完 `pending` → `implementing` → `validating` → `done` 四状态闭环，不得跳过独立实施评审（`df-implement-review`）、用户验收或最终文档收尾与门禁复核；按已交付 SDK/CLI 契约，Graph 的 `worktree` 如实记录 `relativePath` 为 `.wopal`、当前注册空间分支与实施前起始 `baseCommit`，绝不虚构隔离工作树；`reviewCommit` 锚定工作提交，验收与收尾复核通过后按注册分支上的真实落地提交记录 `delivery` 并更新 `done`。

Fork 和 Clone 都可本地进化、提交并合入注册空间分支，并经独立授权同步至本地 Ontology main；Clone 不向上游贡献、不自动向 origin push，保留本地独有成果；Fork 继续使用既有同步及独立授权的贡献 PR 机制。保持 remote 拓扑、装配范围与私有内容保护；不为本体创建 Issue，不自动同步或贡献。

#### Ontology Git operation guidance

本体仓库的稀疏检出、隔离工作树、提交、验证视图切换、合并与回退不再由 service 或 CLI 命令执行，而是写成 `ontology-evolution` 的操作指导与一个只建隔离工作树的脚本。指导写在 `references/ontology-git.md`，按需读取；脚本放在 `scripts/ontology-worktree.sh`，与技能同目录装配。

为什么只把"建工作树"做成脚本：这一步没有判断空间——必须从注册空间分支切、必须继承当前稀疏范围、必须落在约定目录、必须能自检；写错一条命令就可能让 Agent 拿到空壳目录或把范围搞坏。合并与冲突恰恰相反，它依赖真实历史形状，需要 Agent 看情况并由用户拍板，程序化封装无法穷举合法分支。因此确定性的一步交给脚本，需要判断的部分只给原则不给步骤。

脚本 `scripts/ontology-worktree.sh` 只做创建与自检：`create <slug> [--reuse [--base-commit <sha>]]` 从当前注册空间分支 HEAD 创建 `ontology/<space>/<slug>` 分支与 `.worktrees/ontology-<slug>` 工作树，继承当前稀疏范围并打印实际身份（branch、baseCommit 及证据来源、worktree 路径、稀疏范围条目数，以及注册空间分支当前 HEAD 与辅助 `merge-base`）；脚本不做提交、不做合并、不解决冲突、不切换 `.wopal` 当前分支、不删除任何分支或工作树、不读写 `space-meta.json`、不触碰其他 worktree。`<slug>` 沿用已确认的 1–24 字符小写 `[a-z0-9-]` 约束且首尾为 `[a-z0-9]`、禁止 `--`，超限或非法直接拒绝，不截断。

冲突防护、复用基线校验与部分失败恢复契约：
- **无 `--reuse` 冲突拒绝**：创建前检查目标分支 `ontology/<space>/<slug>` 是否已存在、是否已被其他工作树占用、目标目录 `.worktrees/ontology-<slug>` 是否已存在；命中任一条件直接拒绝且不做任何写入，不覆盖、不静默复用。
- **`--reuse` 归属与真实基线校验**：仅用于重新挂载已存在且归属已核实的隔离分支。先确认目标分支存在、未被任何工作树占用且目标目录未被占用；**`merge-base` 仅用于辅助核查，绝不能单独证明原始创建基线**（例如隔离分支的部分提交经 fast-forward 进入注册分支后，即使全程无 merge commit，`merge-base` 也会前移，直接采用会让后续评审漏掉原始变更）。原始 `baseCommit` 只接受两类可信现有证据，不新建状态账本：（1）**优先使用已有 Flow Node 记录的 `baseCommit`**（由主控读取并通过 `--base-commit <sha>` 传入），脚本校验该提交对象真实存在且为目标隔离分支的祖先；（2）无已有 Flow Node 时，仅当该分支的原生 Git 创建 reflog 完整可核实（首条 reflog 记录明确为 `branch: Created from ...`，指向的创建提交真实存在且为目标隔离分支的祖先），才据此确认原始 `baseCommit`。若上述两类证据均缺失、不可核实，或与辅助 `merge-base` / 祖先检查矛盾，则直接拒绝复用并报告原因，**绝不猜测基线、绝不把 `merge-base` 或推进后的注册分支 HEAD 冒充为原 `baseCommit`**。复用成功时同时打印当前注册分支 HEAD 与辅助 `merge-base`，供主控感知注册分支是否已推进或存在重叠提交。
- **部分失败现场保留与安全重试**：若创建分支、挂载工作树、写入稀疏范围或物化自检在任意中间步骤失败，脚本以非零退出码立即终止，**不自动删除分支、不自动删除或重置工作树目录、不静默覆盖或回滚**，并明确输出已完成步骤、失败步骤与原因、以及当前残留的分支和目录路径。主控先检查现场并按 `references/ontology-git.md` 安全处置（确认无独有/未保存内容后，仅剩分支且归属已核实时可用 `--reuse` 挂载，否则手工清理残留后再重跑），不依赖脚本自动清理重试。

指导 `references/ontology-git.md` 按五块组织，不写命令流水线：

1. **禁区**：列出在本体仓库上绝对不执行的命令及其原因与替代做法。至少覆盖 `git add -A` / `git add .`（稀疏范围关闭时会把磁盘上不存在的跟踪文件当删除提交）、`git reset --hard`、`git clean -fd`、`git checkout -- .`、`git stash`（会连带收走他人未提交工作）、`git add --sparse` 当作扩宽范围（下次范围重算会把文件扫出磁盘）、以及在共享本体仓库上未经用户授权的 `push` / `commit --amend` / 历史改写。
2. **每步前置检查**：不是"敲哪条命令"，而是"敲之前必须确认什么"。包括当前分支与目标 ref 是否就是预期那个、目标分支顶端是否有他人新提交、工作区与 index 是否有脏改动、稀疏范围与 index 是否一致、是否处于未完成的 merge/rebase/cherry-pick 状态。**验证视图切换与工作树释放另有专门前置检查**（见第 5 块），`git status` 默认看不到被忽略文件，不足以证明可以安全释放。**历史私有资产不得进入共享提交**：新版装配模型不再有持久化 `private` 选择，但存量空间可能仍保留该类记录（`space-meta.json` 的遗留条目）。提交前若发现本次写集包含这些私有选择对应的路径，或某内容的共享归属尚未确认，停止涉及这些内容的提交并报告用户，不因文件属于本次任务写集就默认它可以进入共享本体 Git 历史；不恢复 `private` 功能、不建设兼容层、不自动迁移或清理历史状态。不满足即停下汇报，不自行变通。
3. **每步事后验证**："没有报错"不等于成功。要求核对实际 ref 位置、`git status` 结果、稀疏范围与磁盘文件是否仍然一致。**合并结果按实际内容验证**：squash 合并后目标分支不包含原始提交 SHA，不能据此判定失败；只有保留历史的合并才用提交祖先关系作为证据。反过来也不能仅凭命令成功就删除源分支，须先确认交付内容与授权范围一致。
4. **必须停下来问用户的情形**：出现合并冲突、出现预期之外的提交或分支推进、稀疏状态看起来不一致、需要删除分支或工作树、需要丢弃未合并提交、需要动共享本体仓库、需要 push 或贡献。冲突处理只写原则：先看清两边各自改了什么并报告，由用户决定保留哪边，不自动选边、不自动 `--ours` / `--theirs`。
5. **本体专有注意事项**：
   - **稀疏 pattern 分两类**：目录 pattern 必须恰好一个尾斜杠（`/skills/x//` 不报错但匹配不到任何文件）；文件 pattern 不带尾斜杠（如 `/.gitignore`、`/assembly/archetypes/coding.yaml`）。继承范围时保持原始语义，不把文件 pattern 改成目录 pattern，也不给文件 pattern 加尾斜杠。
   - **强制物化内容必须实际存在**：`.gitignore` 等被稀疏范围覆盖的必需文件在目标工作树中必须真实存在，不能因为提交成功就假定已物化。
   - **退出旧的 Protected Paths 防删与自动恢复机制（区分本体提交侧与同步服务侧）**：按已确认决定全面废弃旧设计（`docs/DESIGN-assembly.md`）中对固定路径禁止删除/重命名并自动恢复的专门机制，本体技能、脚本与规则中不以新的脚本、硬编码路径集合、特殊规则或专项验收门禁重新实现它。合法的已授权装配重构允许修改、删除或重命名相关装配定义或根文件；误删、越权与功能破坏依靠 Proposal 授权、原生 Git 安全规范、独立实施评审及实际装配引用完整性验证保障。同时必须按代码事实区分两处实现入口：（1）原 EVO 提交侧的保护已随旧 EVO 命令退出，本提案交付时同步清理 `docs/DESIGN-assembly.md` 及本体规则中关于 EVO 写入命令自动恢复受保护路径的过时描述；（2）Ellamaka 同步服务（`wopal space sync` 对应的 `assembly-ops.ts`、`sync.ts`）中目前仍实际存在受保护路径恢复代码，不在本提案（本体单项目）实施范围内，须按用户决定另行协调 Ellamaka 单独完成代码清理——在 Ellamaka 清理落地前，本提案**不得提前删除仍反映真实同步行为的现状 DESIGN 描述**，而应如实标注为待 Ellamaka 清理的遗留同步行为，待 Ellamaka 清理交付时再同步移除。其余稀疏检出与工作现场保护（如 `.gitignore` 等必需文件实际物化核对、稀疏范围安全、未跟踪/忽略文件保护）保持有效。
   - **新能力先扩宽范围再按名暂存**：扩宽稀疏范围后按名暂存，不使用 `-A`；`git add --sparse` 不等于扩宽范围。
   - **装配引用完整性**：删除或重命名完整资产（例如技能更名）时，必须检查**完整 Git 树中全部适用装配单**的引用仍然可解析，不能只扫描当前稀疏目录下看得见的装配单。漏改某个类型的装配单会让 Git 提交与合并照常成功、当前空间照常工作，但其他空间装配该能力时失败。
   - **正式合并后核对实际物化**：合并成功不等于新能力已正确物化与加载，须核对目标工作树的实际装配范围与磁盘内容；需要改变装配选择时继续使用现有 `wopal space capability add/remove`，不手工改 `space-meta.json`；完成实际装配验证后才记录 Graph 的 `done`。
   - **验证视图切换前先让新能力真正物化**：把 `.wopal` 切到隔离分支给用户验证之前，先根据目标分支实际需要的路径计算稀疏范围，与当前范围取安全并集后扩宽，再切换；切换后确认待验证的新增能力（例如新技能目录）确实出现在磁盘上并能被运行时加载，才邀请用户验证。只切换分支不扩宽范围，会让新增能力停留在范围外、磁盘上看不见，用户却在验证一个残缺视图。
   - **验证视图切换与工作树清理**：Git 不允许同一分支同时在两个工作树检出，切换前必须先安全释放隔离工作树的分支占用。释放前检查 tracked、staged、untracked、**ignored** 与子仓库独有内容（须用能看到 ignored 的状态查询，普通 `git status` 不足以证明）；发现独有内容即保留现场并停下，不清理。切换前核对目标树与本地文件的覆盖冲突，并确认该隔离分支当前未被其他工作树占用。验证结束后回到注册分支，重新核对稀疏范围与工作现场。切换期间不合并、不同步、不贡献。

指导与脚本共同保证：Agent 不会在稀疏检出状态下产出"提交成功但运行时看不见"的文件，不会把范围外的文件当删除提交，不会漏改其他类型的装配单导致其他空间装配失败，不会在切换验证视图时丢失被忽略或子仓库的本地内容，也不会绕过用户授权改动共享本体。合并结果是否正确由 Agent 报告事实、用户拍板，不由程序静默决定。

本提案仅修改本体内技能、规则、模板、校验、角色权限及相应现状设计。业务实现由[子提案 4（Ellamaka）](../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-12-02-unify-development-flow.md)负责，CLI 适配、旧 EVO 命令及独立 CLI Capability Protocol 退出由[子提案 5（CLI）](../../../projects/wopal-cli/docs/proposals/implemented/architecture/2026-12-02-integrate-development-flow-sdk.md)负责。新机制交付后，由 Agent 手工整理需继续的存量旧格式提案与工作现场，保留原始证据和工作成果，不双写、不开发转换或兼容功能。切换协调单位是共享同一本体 Git 仓库（同一真实 Git common dir）的全部受管写入入口：同一仓库下的空间一起停用旧写入口，不允许新旧入口同时写同一本体；不同本体仓库各自决定升级时间。6→7 期间暂停尚未切换的普通项目正式实施流程及旧 Plan 写入，7 自身走已交付的本体 Direct；不开发双轨适配。切换前由主控核对并更新实际空间 .gitignore，模板及实际规则覆盖 .wopal-space/flow-graph.json 和 flow-graph.json.*，不跟踪运行态。历史及失败现场保留。

本提案自身的实施不使用旧格式模板外壳，也不依赖保留的旧 CLI 发布产物。

**一次性启动安排**：`references/ontology-git.md` 与 `scripts/ontology-worktree.sh` 是本提案自身的交付成果，在它们产生之前无法被本提案自身使用。因此首次启动时，主 Agent 依据已批准的本提案设计与现行安全规范（`packages/wopalspace/AGENTS.md` 的可信路径与真实路径校验要求、现有 `maintenance.md` 与 `commands.md` 中的稀疏安全约束），用原生 Git 手工完成一次安全隔离工作树的创建，再在其中实施并验证新脚本与新指导。脚本与指导交付后，本提案的后续步骤以及子提案 7 全部改用它们。不恢复旧 CLI、不新增过渡工具或兼容层、不重复审批设计。

交付验证须在真实本体环境覆盖隔离与经授权的非隔离 Direct 路径：脚本创建的隔离工作树稀疏范围与注册空间分支一致、index 与磁盘文件确实物化（不只打印 pattern 数量）、`--reuse` 基线校验与部分失败现场保留生效、四个 DF 操作记录闭环、真实合并与冲突场景下 Agent 按指导停下汇报、装配引用完整性与验证视图切换的安全检查生效。

#### 本提案自身的交付方式（青黄不接窗口）

本提案在旧 `wopal space evo` 已退出、新提案格式与 df-proposal 尚未交付的窗口实施。用户已批准采用 Direct 手工交付；批准记录在 Metadata 的 `Approved`、`Authorized scope`、`Delivery`，`Stage: draft` 只是旧格式残留，不代表未批准。

**实施期间不驱动任何状态机**：不调用任何 `wopal space evo` 命令，不修改 `Stage`，不写 `active-graph.json`，也不创建 Flow Graph 节点。5 交付的 `wopal space df` 命令此时虽然存在，但它所依赖的交付 SOP 正由本提案与 7 定义；用尚未交付的规范去记录自身，等于自证循环，因此本提案不做 Graph 记账。

**记账只做留痕，不驱动流程**：

- 用实施记录和适用的 Git 提交保留实际工作、评审和验收证据；Task 完成后及时记录。
- 用户验收通过后、正式合并前完成本提案的文档收尾；合并结果以实际 Git 记录为准。

独立实施评审与用户验收照常进行。此前第二轮评审已通过的范围沿用其结论；追加授权范围及其直接影响由独立评审者补评。P6 保留旧格式，评审者本人在隔离工作树的本文件末尾写回 `## Review and Verification`，注明本次核查的候选与范围；仅此段可写，不改 `Stage`，不创建 Graph，也不为写回而迁移格式。主控核对评审记录与候选后，再将已通过的返修和补充改动统一提交。用户在隔离本体工作树验收。

过渡期间协调共享本体仓库的受管写入入口，避免新旧入口同时写同一仓库；不以本次过渡自动禁止其他提案讨论。

**记录收尾**：本文件保留为旧格式进化记录，不强制改写为新格式 Proposal。正式交付时保留批准、实施、评审与验收证据，并按适用授权处理旧记录及链接。

#### Skills and assembly

沿用既有空间装配设计，不按 Coding/非 Coding 隔离、复制或拆分工程技能，不新增统一装配机制或强制固定技能清单，也不新增独立技能承载本体 Git 操作。保持所有现行空间类型默认可进行本体进化；在现有 archetype（包括 Content）中补齐统一流程真实依赖的公共技能（df-proposal、dev-flow、df-proposal-review、df-implement、df-implement-review 及其实际必需依赖），不额外装配无关 Coding 规则或复制技能。用户按需要灵活装配技能，显式移除依赖时提示补齐，不绕过流程与权限门禁；工程技能的触发由真实工作对象、授权和阶段决定。直接将 `dev-proposal` 更名为 `df-proposal` 并更新本体仓库内全部默认装配单、技能引用、角色权限、命令、脚本、校验器和现状设计，保证本体完整 Git 树内全部引用可解析；不为技能更名开发兼容别名、兼容层或自动迁移机制，也不增加专项迁移门禁，如其他用户空间在本地个性化配置（`include`/`exclude`）中仍引用旧技能名，仅提醒其自行按需调整（尤其 `exclude` 中的技能名）。本体仓库之外、本空间内受更名直接影响的外部机械引用（如各项目 `docs/AGENTS.md` 中的技能名与 `verify-proposals.py` 路径）不纳入本提案的本体实施范围，在本体更名正式落地后由主控按各目标仓库适用规则另行协调授权完成事实同步（仅更新受更名直接影响的引用与校验入口，不改动其他项目的业务设计或代码，冻结历史不追溯）。复用 dev-doc-master、df-proposal-review、df-implement、df-implement-review；ontology-evolution 保留本体专业职责（观察、归纳、能力归属、装配、稀疏安全、同步、贡献）并新增 `references/ontology-git.md` 与 `scripts/ontology-worktree.sh`，不维护另一套实施状态机。`git-worktrees` 技能不改动：它只服务 `projects/` 下的普通项目，不承担本体稀疏检出与空间分支语义。不因统一流程而调整角色体系或无关专业规则。保留 dev-flow，公共 SOP 的本体 Direct 接入属于本提案；普通项目 Issue/Proposal/Plan 实施、Plan 创建组织、项目级 Issue 管理及旧 Python 状态机退出属于 7，不新增 df-plan、df-issue。真实旧 CLI JSON 消费者与命令引用在本体切换中改用 5 的普通 JSON 契约（或 SDK），不残留旧 --api-version/独立机器协议；普通项目未切换的旧流程暂缓，7 再退出，不维护兼容分支。

## In Scope

- 本体仓库内上述目标设计及相应技能、规则、模板、校验、测试、权限、现状设计，以及按事实更新 `docs/DESIGN-assembly.md` 与本体规则中的 Protected Paths 描述（清理已退出的 EVO 提交侧保护描述，如实标注 Ellamaka 同步服务中待单独清理的遗留保护现状）。
- 正式评审回写：`df-proposal` 生命周期、两项评审技能、Rook 角色、C2C 委派技能及协议与对应现状 DESIGN。
- 新增 `skills/ontology-evolution/references/ontology-git.md`（本体 Git 操作指导）与 `skills/ontology-evolution/scripts/ontology-worktree.sh`（只建隔离工作树并自检）。
- 使用已交付的 CLI 0.4.0 / DF Graph 能力与现有 `wopal space capability add/remove`，在隔离与经授权的非隔离 Direct 两种本体路径下做真实验证。

## Out of Scope

- Wopal CLI、Ellamaka 及其他项目的业务设计、源码与测试改造（包括 Ellamaka 同步服务中残存的 Protected Paths 恢复代码清理，须单独在 Ellamaka 协调实施；本体更名落地后，空间内外部文档/守则中受更名直接影响的机械引用由主控按目标仓库适用规则另行协调事实同步）。
- 为 `dev-proposal` 更名开发历史配置兼容层、别名或自动迁移工具；在本体技能/脚本中重新实现旧 Protected Paths 防删/自动恢复机制。
- 改变空间装配模型、Workbench、Scheduler、批量迁移历史记录。

## Affected Files

| Component | Files | Operation | Role |
|---|---|---|---|
| Ontology skills and rules | `skills/`、`rules/` 及实际消费者 | modify | 本体工作流契约 |
| Ontology Git guidance | `skills/ontology-evolution/references/ontology-git.md`、`skills/ontology-evolution/scripts/ontology-worktree.sh` | add | 本体稀疏检出与隔离工作树的操作指导与只建树脚本 |
| Ontology docs | `docs/DESIGN-*.md` 及实际关联规则 | modify | 同交付记录真实现状（清理已退出的 EVO 提交侧 Protected Paths 描述，如实标注 Ellamaka 遗留同步保护） |
| Assembly and command consumers | `assembly/`、`agents/`、`commands/`、技能中实际 CLI 调用 | modify | 默认本体进化依赖、权限、运行态忽略规则及新版 CLI 输出 |

## Assembly Intent

| Ref | Scope | 理由 |
|---|---|---|
| skill:df-proposal | type-default | 统一提案技能更名后按完整新资产采用；同步移除各装配单的旧引用并校验实际树 |

## Acceptance Criteria

### Agent Verification

1. [ ] 普通项目设计变更必经 Proposal；既定设计内修复不强制提案；本体 bug fix/进化必须通过 Proposal，Fork/Clone 均不使用 Issue，纯维护保持既有授权。超范围实施停止、未验收 Proposal 的明确调整正确更新。
2. [ ] `df-proposal` 更名后本体仓库内所有真实引用、权限、装配、脚本和校验通过，不为更名引入兼容别名、兼容层、自动迁移工具或专项迁移门禁（对存在本地个性化配置的空间仅提示用户自行调整）；本体更名落地后，本空间内受更名直接影响的外部有效引用与校验入口在按各自目标仓库适用规则完成事实同步后可解析、可执行，旧技能名不再出现在有效调用中；本体和普通项目统一格式、批准和生命周期，不新增实施 Stage/Task；旧冻结归档保持字节不变、不追溯修改；存量由 Agent 手工转换。非 Coding 默认装配真实可执行进化；所有实际引用与权限可解析，旧协议消费者退出。
3. [ ] 部分交付不提前迁移或改写旧记录；完整交付后默认独立保留，获准合并保全有效决策、理由、追溯和链接；验收后最终文档收尾在正式合并前经收尾 diff 复核（仅含纯文档收尾、无越权扩写）、决策与追溯保全核查及适用文档门禁通过后放行，纯文档收尾不重复完整实施评审，发现实质性变更按原授权与评审规则阻断并退回；放弃整项未交付 Proposal 迁 rejected，单节点退出不误拒绝整项，未授权不删除。
4. [ ] 实际本体环境验证隔离与非隔离 Direct 双路径：（a）默认隔离路径从新版 Proposal Direct 经 dev-flow 公共 SOP 使用四项 DF 记录操作完成独立评审、用户验收、隔离源分支文档收尾提交、收尾 diff 复核与文档门禁及正式合并；（b）经用户明确授权的非隔离 Direct 路径同样走完 Graph 四状态闭环、按已交付 SDK/CLI 契约如实记录 `.wopal` 注册目录与注册空间分支（不虚构隔离工作树），且不跳过独立评审、用户验收与最终文档收尾。无虚构 Task、无新旧双权威、不由 DF 执行 Git；本体 Git 写操作全部由 `references/ontology-git.md` 指导下的原生 Git 产生，service 与 CLI 不提供本体写命令。
5. [ ] `scripts/ontology-worktree.sh` 在真实隔离本体环境创建的工作树从注册空间分支 HEAD 切出、稀疏范围与注册分支一致、落在 `.worktrees/ontology-<slug>`、打印实际 branch/baseCommit（含证据来源）/路径/范围条目数、当前注册分支 HEAD 与辅助 `merge-base`，并**验证 index 与磁盘文件确实物化**（`--no-checkout` 创建的工作树可能只有空 index，不能只以 pattern 数量为通过依据）；无 `--reuse` 遇同名分支或目录冲突直接拒绝且零写入；`--reuse` 在注册分支推进或隔离分支部分提交已 fast-forward 进入注册分支等场景下，不以 `merge-base` 单独推定基线，而是优先凭已核实的既有 Flow Node `baseCommit`（`--base-commit`）或完整可核实的 Git 创建 reflog 准确报告原始 `baseCommit`（绝不把 `merge-base` 或推进后的注册分支 HEAD 冒充为 `baseCommit`），两类证据均不可确认或与祖先核查矛盾时直接拒绝复用；创建分支、挂载工作树或稀疏物化部分失败时保留现场、不自动删除/重置、明确报告残留并支持安全手工处置与重试；脚本不提交、不合并、不切换 `.wopal` 当前分支、不删除分支或工作树、不读写 `space-meta.json`；`<slug>` 的 1–24 字符与字符集约束、非法与超限直接拒绝。
6. [ ] `references/ontology-git.md` 的五块内容齐备并经真实场景验证：稀疏范围关闭时拒绝 `git add -A` / `git add .`、拒绝把 `git add --sparse` 当扩宽范围、拒绝 `reset --hard` / `clean -fd` / `checkout -- .` / `stash`；每步前置检查与事后验证可执行；出现冲突、意外提交推进、稀疏状态不一致、需要删除或丢弃、需要动共享本体或 push 时 Agent 停下汇报且不自动选边。目录 pattern 恰好一个尾斜杠、文件 pattern 不带尾斜杠且继承范围时保持原始语义；`.gitignore` 等必需文件在目标工作树实际存在；本体提交侧已退出旧 Protected Paths 防删/自动恢复机制且未以脚本、硬编码路径集合或专项门禁重建，同时保留其余稀疏安全与工作现场保护；新能力先扩宽再按名暂存；`space-meta.json` 走现有 `wopal space capability add/remove`；验证视图切换期间不合并不同步不贡献。存量空间存在历史 `private` 选择时，Agent 按名暂存不会把这些路径误提交进共享本体，也不会自行清理或迁移历史状态；发现共享归属未确认即停下报告用户。
7. [ ] 装配引用完整性经真实场景验证：技能更名或完整资产删除/重命名时，Agent 检查完整 Git 树中**全部适用装配单**的引用可解析，漏改其他类型装配单的场景被拦住（不能只扫描当前稀疏目录）；正式合并后核对目标工作树的实际装配范围与磁盘内容，完成实际装配验证后才记录 Graph `done`。
8. [ ] 验证视图切换与工作树清理经真实场景验证：切换前根据目标分支所需路径计算稀疏范围并安全扩宽，切换后确认**不在原 `.wopal` 范围内的新增能力实际出现在磁盘上并能被运行时加载**，才邀请用户验证；切换前确认该隔离分支未被其他工作树占用；释放前检查 tracked、staged、untracked、ignored 与子仓库独有内容，存在独有内容即拒绝释放并保留现场；切换前核对目标树与本地文件覆盖冲突；验证后回到注册分支并重新核对稀疏范围与工作现场；squash 交付按实际合并内容验证而非提交祖先关系，且不因命令成功就删除源分支；失败场景不丢失本地文件、源分支或他人提交。
9. [ ] 本提案自身从"没有旧 EVO 命令、没有新版指导与脚本"的初始环境实际完成工作区准备、实施、验证、正式合并与文档收尾；首次启动由主 Agent 按已批准设计与现行安全规范手工创建隔离工作树，脚本与指导交付后后续步骤改用它们；不恢复旧 CLI、不新增过渡工具、不重复审批设计。
10. [ ] Fork 和 Clone 均可本地提交与合并、独立同步；Clone 无上游贡献或自动 push，Fork 现有独立贡献授权保持。真实装配与触发场景验证；不新增流程技能、不改变装配模型，`git-worktrees` 技能不改动。
11. [ ] 仅交付本体项目，不修改其他项目的业务设计或代码（受更名直接影响的外部机械引用由主控在本体落地后按目标仓库适用规则另行协调事实同步；Ellamaka 同步服务中残存的 Protected Paths 恢复代码另行协调 Ellamaka 清理）；本提案自身由 Agent 按本提案交付的指导与脚本用原生 Git 落地，不依赖保留的旧 CLI 发布产物；正式合并前通过收尾 diff 复核、适用文档门禁、完整交付评审及回归，现状 DESIGN 如实反映真实机制（清理 `docs/DESIGN-assembly.md` 与本体规则中已退出的 EVO 提交侧 Protected Paths 描述，在 Ellamaka 清理落地前不提前删除仍生效的同步侧保护现状）。切换协调单位为共享同一本体 Git 仓库的全部受管写入入口，同一仓库下不出现新旧入口同时写；新 Graph 与锁/临时文件不进 Git；旧格式草稿由 Agent 手工整理，历史与工作现场保全。
12. [ ] 本提案以手工自举方式交付：实施窗口中不依赖旧 `wopal space evo` 生命周期命令或尚未交付的流程，保留可核对的实施、评审、验收与交付证据；不强制将本提案改写为新格式。

13. [ ] 正式 Proposal 的方案评审、实施评审和复评，不论 `PASS`、`REVISE` 或 `BLOCK`，都由实际评审者本人在正确提案和版本写回并校验；方案评审仅写 `Review` 行及 `## Review`，实施评审仅写 `## Review and Verification`。遇到实际权限、并发或版本不符时说明未完成，不代填、不把会话报告当写回。核对中英文技能、Rook、C2C 委派与完成响应、现状 DESIGN 对这些边界一致；评审者不改被评审方案正文、代码、测试或验收标准。以本次独立评审者实际只写 P6 评审段验证写回边界，不驱动 P6 状态机。

### User Validation

用户验证最终加载的技能行为、隔离与非隔离 Direct 交付闭环以及完整交付结果（基于已交付的 CLI 0.4.0 与新版 DF 接口），并核对新增正式评审记录由实际评审者本人写回。
- [ ] The user has validated the behavior above and confirmed the result.

## Implementation

目标规格以上文为准。以下为实施组织边界，不是另一套设计；实施由 Agent 按本提案交付的 `references/ontology-git.md` 与 `scripts/ontology-worktree.sh` 用原生 Git 落地。

### Task 1: 统一 Proposal 入口与文档规范

**Verification Intent**: AC#1–3、6
**Behavior**: `df-proposal` 更名（无兼容层/自动迁移，并明确外部引用事实同步边界）、统一判定及本体特殊入口、项目归属、合并收尾及合并前收尾复核、模板和评审规则。
**Pre-read**: 本提案目标设计、产品总提案、已交付的前置 SDK/CLI 项目提案与 0.4.0 接口、适用技能与本体规范。
**Design**: 遵循本提案已确认目标；未确定接口返回设计讨论。
**TDD**: true
**Changes**: 本体仓库内该行为的实际所有者。
**Verify**: 以目标验收标准、实际文档校验器及基于 CLI 0.4.0 的真实隔离/非隔离工作流验证。
**Done**:
Task output: (实施后填写)
Files touched: (实施后填写)
- [ ] The implementation agent has completed all development and verification steps above.

### Task 2: 本体技能接入公共交付

**Verification Intent**: AC#2、4–11（AC9 首次启动、AC10 Fork/Clone、AC11 完整交付与安全切换及本体落地后的外部机械引用协调由主控承担）
**Behavior**: 交付 `references/ontology-git.md`（含退出本体提交侧 Protected Paths 机制及按事实更新 `DESIGN-assembly.md`/规则）与 `scripts/ontology-worktree.sh`（含 `--reuse` 基于 Flow Node/创建 reflog 的真实基线校验与部分失败现场保留），建立 dev-flow 公共 SOP 的本体 Direct（隔离与非隔离）路径，验证 Fork/Clone 与共享本体仓库的安全切换。
**Pre-read**: 本提案目标设计、产品总提案、已交付的前置 SDK/CLI 项目提案与 0.4.0 接口、适用技能与本体规范。
**Design**: 遵循本提案已确认目标；未确定接口返回设计讨论。
**TDD**: true
**Changes**: 本体仓库内该行为的实际所有者。
**Verify**: 以目标验收标准、实际文档校验器及基于 CLI 0.4.0 的真实隔离/非隔离工作流验证。
**Done**:
Task output: (实施后填写)
Files touched: (实施后填写)
- [ ] The implementation agent has completed all development and verification steps above.

## Delegation Strategy

| Wave | Task | Executor | Depends on | Why delegated |
|---|---|---|---|---|
| 1 | Task 1 | Wopal 主控 | —（前置 SDK 与 CLI 0.4.0 已就绪） | 统一 Proposal 入口与文档规范 |
| 2 | Task 2 | Wopal 主控 | Task 1 | 本体 Git 操作指导与脚本、本体技能接入公共交付 |

## Delivery

用户已批准 Direct 手工自举交付，交付纪律见「本提案自身的交付方式（青黄不接窗口）」。仅交付本体项目，不修改其他项目的业务设计或代码；本体更名正式落地后，空间内外部文档/守则中受更名直接影响的机械引用由主控按各目标仓库适用规则另行协调授权完成事实同步。`git-worktrees` 技能不改动。本体 Git 操作由本提案交付的指导与脚本承载；空间同步与贡献分别由用户授权。
