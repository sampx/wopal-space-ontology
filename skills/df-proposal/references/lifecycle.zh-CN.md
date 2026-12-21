# Proposal 生命周期与字段契约

技能入口文件给出状态机骨架；本文件补齐每一步的完整字段、迁移清单与判定细则。需要具体操作时读这里。

## 1. 根目录与归属

Proposal 属于**一个**归属地，二选一：

| 归属 | 根目录 | 适用 |
|---|---|---|
| 产品级 | `docs/products/{product}/proposals/` | 决定影响整个产品的定位、能力边界或多项目共同约定 |
| 项目级 | `projects/{project}/docs/proposals/` | 决定只影响单个项目或其中若干模块 |

本体也是独立项目，其根为 `.wopal/docs/proposals/`。项目级提案只设计、授权和验收一个项目；跨项目目标由产品级提案协调，各项目独立编写、批准子提案。依赖链接不授权修改其他项目。

### 跨项目链接怎么写

把目标锚定到**空间根**，再沿空间自己的目录名往下走，这样检出在「仓库根」与「worktree 根」之间搬家时链接依然有效：

```text
# 从 projects/wopal-gateway/docs/proposals/implemented/feature/x.md 出发
../../../../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-11-27-y.md
#  ^ 先爬到空间根          ^ 再沿空间一级目录名往下
```

用 `../` 爬出仓库后，下一段必须是空间一级目录——`projects/`、`docs/`、`labs/` 或 `scripts/`，绝不要一步直接跳到兄弟仓库名。`../../../../../ellamaka/...` 与 `../../../../../../ellamaka/...` 是同一种错误：它们假定仓库到空间之间有某个固定层数，而 worktree 检出会改变这个层数。空间根之所以稳定，是因为它始终是含 `.wopal-space/` 的那个目录，而 worktree 根本身就是仓库根。

爬进空间再往下走的链接始终可验证；一步跳到兄弟仓库名的链接则不行。脚本强制锚定形式：逃出本仓的相对目标，只有「先爬到空间根、再沿真实的空间一级目录名往下」才被接受，否则报 `LINK_UNANCHORED_CROSS_PROJECT`。报错会写明该爬几层，修起来是机械动作。即使某个兄弟路径恰好在当前位置解析得通，也优先用锚定写法。

从本体仓库发出的跨仓库链接，以注册位置 `.wopal` 的层数锚定；同一个 Git common dir 的隔离树校验时仍用该层数，不把 `.worktrees/<name>` 多出来的一层写入文档。本体的旧 `docs/evolutions/` 记录只保留在 Git 历史中，不作为新格式输入。恢复有长期价值的旧提案时，按新格式保留设计和理由，注明可核实的历史来源，不补造批准或评审。

## 2. 路径

```text
<proposals-root>/{lifecycle}/{class}/yyyy-mm-dd-<slug>.md
```

- `lifecycle ∈ {proposed, implemented, rejected, archived}`
- `class ∈ {feature, bug-fix, simplification, architecture, process, testing}` — feature 新能力；bug-fix 缺陷修复；simplification 精简功能或结构；architecture 运行结构及职责决策；process 工具、政策或流程；testing 测试基础设施和策略。
- 日期取**首次提出日**，迁移与归档都不改文件名。
- slug 小写 kebab-case，2–4 个词，描述决定本身而不是文件类型。
- 文件名不允许带状态或版本后缀（`-v2`、`-approved`、`-final` 都不行）。

### 禁止项

| 禁止 | 原因 |
|---|---|
| 单数 `proposal/` 目录 | 与 `proposals/` 并存会造成两个真相源 |
| 未知分类目录（`refactor/`、`misc/`、`other/`） | 分类靠闭集强制，自创分类让检索失效 |
| 集中 `INDEX.md` | 它与路径重复，且所有无关改动争抢同一文件 |
| 中英 `.i18n.yaml` 三元组配对 | 本空间不做双语配对；一份决定一种语言 |
| `archived/implemented/` 深层 | 只有已实施记录能归档，层级已隐含 |

## 3. 文件头

```markdown
# <标题>

Status: proposed

- **Class**: architecture
- **Created**: 2026-11-22
```

`Status` 必须在第一处正文之前单独成行，前缀就是 `Status: `，且一个文件只能有一条：两条状态行是对同一份记录的两个互斥主张，校验器直接拒绝。校验器按这一行判定生命周期与目录是否一致。`Class` 与 `Created` 是每个格式化文件的必填身份字段——没有 `Class`，「分类与目录是否一致」就无从比较；`Created` 是这个主题首次提出的日期。

### 各状态允许的取值

| 目录 | 允许的 `Status` |
|---|---|
| `proposed/` | `proposed`、`approved` |
| `implemented/` | `implemented` |
| `rejected/` | `rejected — <一行理由>` |
| `archived/` | `implemented`（另需 `Archived: YYYY-MM-DD`） |

`archived/` 中的记录**不要求**重写为 `Status: archived`：归档只加一行日期，正文与状态原样冻结。

### 批准字段

`Status: approved` 的文件必须有下面三条，缺一条就是未授权：

```markdown
- **Approved**: 2026-11-22 — <批准人>
- **Authorized scope**: <批准范围，含明确排除项>
- **Delivery**: direct
```

- `Approved`：日期 + 批准人，写作 `YYYY-MM-DD — <批准人>`，写清是谁拍的板。像日期但不是真实日历日期的值，或者没有署名的批准，都过不了检查。
- `Authorized scope`：一句话，能回答"批准了什么、没批准什么"。写"全部"而没有边界，等于没有范围。
- `Delivery`：只能取 `direct` 或 `plan`，且必须是用户的选择。

脚本能校验这三条存在且格式正确，但**校验通过不等于有人真的批准过**。批准是用户的决定，记录是 Agent 的工作：用户拍板后由 Agent 写入这三行，Agent 不能替用户做批准这个决定。

### 两类评审字段

`- **Review**: ...` 记开工前评审；`- **Verification**: ...` 记实施结果的评审和验证。两项从创建到收尾都保留，键和值统一用英文：

- `PENDING`：还没有当前阶段适用的结论；新稿和等待用户回复时保持 `PENDING`，批准时实施项尚无结论也保持 `PENDING`。这只记录实际状态，不表示允许跳过评审；`SKIPPED` 只能用于用户明确授权跳过的开工前评审。
- `PASS / REVISE / BLOCK — YYYY-MM-DD`：实际评审者写入，并在对应详情写明结论和依据；实施评审还要写明核对的版本、验证结果及未验证项。
- `SKIPPED — YYYY-MM-DD`：仅用于用户明确授权跳过的开工前 `Review`，记录授权对象、范围和依据。走 Proposal 或 Plan 必须独立实施评审，`Verification` 只取 `PENDING` 或真实裁决。普通项目无 Proposal 或 Issue 来源的直接交办小修不要求评审，也不需要为它新建提案或记录一项评审结论。

部分交付在详情的 `- **Verdict**:` 行紧接下一行标注 `- **Scope**: partial — <覆盖范围>`，不能作为整份提案的最终 `Verification: PASS`；头部 `Verification` 提前只保持 `PENDING`。详情首行只写一个 `- **Verdict**: PASS`、`REVISE` 或 `BLOCK`，不写其他内容；已批准或已实施记录出现失败裁决时必须保留对应详情，也不能据此把已完成记录当成通过。头部结果在批准和收尾后保留，用户验收是另一项事实。旧文档不批量补填，也不根据缺栏推断实际结论。

### 归档字段

```markdown
Status: implemented
Archived: 2026-11-22
```

`Archived` 紧贴 `Status: implemented` 的下一行，格式固定 `YYYY-MM-DD`。这是归档时唯一允许写入的内容。

走 Proposal 或 Plan 的工作必须独立实施评审和验证，改几行说明、文档或测试也不例外。无 Proposal 或 Issue 来源的普通项目既定设计内直接交办，按实际授权实施、验证和同步即可，不要求独立评审、提案或 Plan。获授权的 Issue Direct 按 `dev-flow` 正式交付规则评审和登记，不造 Proposal 或 Plan。

## 4. 正文骨架

### `proposed/`（含 `approved`）— 目标态

固定入口与出口，`Design Decisions` 按需保留：

```markdown
## Problem
## Design Basis
## Proposal
…（0..N 个专属设计章节）…
## Design Decisions
## Acceptance criteria
```

- `## Problem`：为什么现在要做这件事。要能脱离方案独立成立——读者看完就知道痛点，不必先读 `## Proposal`。
- `## Design Basis`：适用的设计依据、继承约束和明确要调整的既有设计。
- `## Proposal`：按 `specification.md` 写确定、完整的目标设计；专属章节按领域组织。
- `## Design Decisions`（可选）：只写理由。仅当改变该选择代价高、读者不看理由会觉得奇怪、且当时确有备选时才写，用一两句说明背景、选择与原因。不要复述 `## Proposal` 已写明的行为，方案本体归它所有。风险控制写进目标契约。
- `## Acceptance criteria`：覆盖重要契约，第三方可判定。

### 临时评审记录

开工前独立评审由主控先请用户确认要不要评审、由谁评审；没有回复就等待，不自动送审，也不视为同意跳过。安排评审时，评审者本人只在本次指定的业务 Proposal 里写自己的记录；实施者不自评，主控不代填。记录放在文末（有 `## References` 时放在其前），对应章节只保留一份，第一行只写一个 `- **Verdict**: PASS`、`REVISE` 或 `BLOCK`；部分交付把 `- **Scope**: partial — <覆盖范围>` 写在紧接的下一行，随后写本轮意见和证据。不记评审人、日期或轮次历史。记录不改变 `Status`，也不代替批准或验收。方案评审结论同时写进文件头的 `Review` 行；实施评审更新 `Verification` 和自己的章节，不覆盖 `Review`。证据位置使用仓库相对路径，写回后执行本技能的提案校验；阶段结束移除对应详情。用户在批准后明确安排设计复审时，允许暂时保留本轮 `## Review`，完成复审安排后删除详情。

- `Status: proposed`：方案评审者写 `## Review`，结论只适用于实际审过的方案。实质修改后，旧结论不能用作当前方案通过的证据；是否复审由用户确认，复审后由评审者覆盖记录和头部结论行。用户明确授权跳过开工前评审时，由主控写头部 `Review: SKIPPED — YYYY-MM-DD` 并记录授权对象、范围和依据，不写 `## Review` 详情，仍须用户批准提案。
- `Status: approved`：评审者写 `## Review and Verification`，记录所核查的交付版本、实际验证、发现和未验证项。获批提案必须独立实施评审；主控报告候选版本和证据并由用户确认评审者后交接。评审后的发现处置、候选变更和针对性复审按 `dev-flow` 的交付规则执行；已评审交付中小调整免复审不改变已完成评审的事实。

开工前评审发现均处置且必要验证通过后，主控在批准时将 `Review` 定为 `PASS`，或保留明确授权的 `SKIPPED`，同时删除文末 `## Review` 详情并保留可查依据。批准后可按用户确认的安排在原状态复审，复审和换人由用户确认；只有用户明确要求才退回 `proposed`。

每轮正式评审由用户确认的评审者本人写回，主控与评审者按 [dev-flow 评审记录归属](../../dev-flow/references/delivery.zh-CN.md#评审记录归属)确定并核对正式提案所在的工作区、分支、路径及受检版本。写回前同时核对提案阶段；目标不符或无法写回时按该规则处理，不代填。

### `implemented/` — 现在时

固定入口与出口，`Design Decisions` 按需保留：

```markdown
## Problem
## Design Basis
## Decision
…（0..N 个专属章节）…
## Design Decisions
## Consequences
```

禁用章节（出现即为格式错误）：

- `## Proposal`
- `## Plan`
- `## Migration plan`
- `## Acceptance criteria`

已实施记录描述已交付的决定。保留设计依据和重要决策理由。`## Consequences` 只写仍约束将来工作的实质性遗留风险与代价；它不是验收流水账，不抄测试或门禁结果，也不复述交付内容。

### `## References`（参考信息，可选，各生命周期通用）

只记录本项目之外的参考来源，每条附一句说明参考了什么：

- 外部协议规范、标准与厂商公开 API 文档。
- 调研或借鉴过的外部开源项目与资料。
- 空间内其他仓库的设计或参考资料。

以下两类不要放在这里：

- 本项目自己的 DESIGN 文档与提案——它们归 `## Design Basis`（或正文内联），禁止文末再列一遍。
- 本项目内的源代码、测试文件、符号、提交、Issue、Plan 或文件清单——这些路径会随重构和日常调优变化，每改一次代码就会破坏或迫使回改冻结的历史记录。

以上三类都没有用到时，整节省略，不留空壳。

### `rejected/`

保留提议期的章节结构（可以有 `## Acceptance criteria`、`## Plan`），结论只写在状态行。若这份否决理由要长期留存，正文应说明"当初为什么诱人、为什么最终不成立"。

### `archived/`

保留归档那一刻的正文与章节，只加 `Archived` 行。冻结之后不再要求满足任何活跃骨架规则，也不再抽查它的出链。

## 5. 迁移清单

### `proposed` → `approved`

1. 按讨论指南确认目标契约及验收已定稿，无实质未决问题；确认用户已明确批准及范围。跳过评审不豁免规格就绪要求。
2. 确认要批准的正文就是当前 `## Review` 结论覆盖的版本；或用户明确授权跳过开工前评审，且头部 `Review: SKIPPED` 已记录授权对象、范围和依据。实质修改后，旧结论不能证明当前版本：是否复审、由谁复审或经用户明确批准跳过并由主控记录依据，都由用户决定；跳过之后仍须用户批准。批准后的调整按用户决定处理。
3. 按 `dev-flow` 的 Git 保存规则先保全本轮真实评审详情及处置依据，再追加 `Approved`、`Authorized scope`、`Delivery`。
4. `Status` 改为 `approved`，同一次改动删除文末 `## Review` 详情段；头部 `Review` 保留处置后的 `PASS` 或明确授权的 `SKIPPED` 及跳过依据。
5. **文件位置不变**，仍在 `proposed/<class>/`。
6. **批准时即提交已批准的 Proposal**：在所属集成分支上提交，让它进入后续交付基线，不等到创建交付分支或工作树。获准入队时另按交付指南保存 Graph。

### `approved` → `proposed`（用户要求重新评审）

只有用户明确要求退回时才执行本清单；单独要求补评不等于撤回原批准：

1. `Status` 退回 `proposed`。
2. 删除 `Approved`、`Authorized scope`、`Delivery` 三行。
3. 批准时已删除 `## Review` 详情，旧结论不再覆盖当前正文，不能把过期裁决留在头部充数。头部 `Review` 改为 `PENDING`，并移除不再适用的 `## Review` / `## Review and Verification` 详情；旧裁决和证据保留在 Git 历史及交付记录里，不恢复过期的 `## Review`。如果用户要求保持 `approved` 只做补评，按上文批准后复审规则处理，不退回。
4. `Status` 为 `proposed` 期间 `Verification` 必须为 `PENDING`；旧结果留在交付记录，移除不再适用的详情。按本清单退回的文档应通过适用的严格校验，不需要恢复过期裁决，也不自动送审。
5. 文件位置不变。

退回期间该提案不再授权实施。评审通过或用户明确跳过并记录依据后，由用户再次批准，按上面的 `proposed` → `approved` 清单走一遍。这是正常往返，不是异常状态。

留在 `proposed/` 是刻意的：实施期内 Plan 与其他关联提案都指向原路径，搬走就会断链。注意：现状 `DESIGN.md` / `DESIGN-<module>.md`（含 `## References`）严禁在 `proposed/` 或 `rejected/` 期间反向链接该提案——只有迁入 `implemented/`（或封存 `archived/`）后才由现状 DESIGN 链接。

### 验收前维护 `approved` 提案

以 SKILL.md 的验收前维护规则为准。用户明确授权的新决定优先在代码调整前融入当前提案；同步授权范围、设计依据、目标设计、验收标准及受影响的决策理由和剩余风险，保持路径、状态、基线不变。原地替换失效内容，不追加过程记录。自动实施不得自行改变授权。

### `approved` → `implemented`

前提：批准范围**全部**交付，且用户已验收并明确授权收尾。

1. 移动到 `implemented/<class>/`，文件名不变。
2. `Status` 改为 `implemented`。
3. 同一次改动内改写骨架：`## Proposal` → `## Decision`；实质性遗留风险与代价写入 `## Consequences`，删除计划期标题，保留设计依据和重要决策。最终验证及验收通过后，在这次迁移中删除 `## Review and Verification`，保留 `Review` 的最终结果，将通过的 `Verification` 定为 `PASS`，保留评审处置及开工前跳过依据；部分交付或等待验收不提前清理。
4. 正文转现在时，删掉"计划""待定""v1 先这样"这类计划期表述。
5. 同交付同步受影响的现状 DESIGN（`DESIGN.md` / `DESIGN-<module>.md`），在解释该行为的那句话处内联挂上相对链接。DESIGN 不设决策清单章节。
6. 修好所有指向旧路径的入链。

部分交付不执行本迁移：留在 `proposed/`，`Status: approved`，用交付证据说明已完成哪部分。

### 验收后正式收尾复核

完整范围经独立实施评审和用户验收通过后，默认迁移为独立记录。仅在用户明确确认合并对象和保留内容后，才吸收到一份现行 implemented 记录，冻结历史不动。隔离交付在源分支提交收尾；非隔离交付留在注册分支。主控在正式合入或收尾落定前逐项核对：

1. 比较实际 `reviewCommit` 至收尾提交的 diff。仅允许 Proposal 迁移/获准合并、现状 DESIGN、GLOSSARY 与受影响入链等纯文档定稿，且不得超出批准与验收范围。
2. 涉及合并时，核对仍生效的决定、必要理由、剩余风险和代价全部保留，新旧来源无矛盾，并在提交说明或既有交付证据中记录来源提案身份、批准/验收依据和对应 Git 版本。
3. 使用 `verify-proposals.py`（含入链范围）、`verify-docset.py` 与适用规则校验。全通过才放行，纯文档收尾不重复完整实施评审。出现实质性代码、行为或设计变更时停止，重新实施、评审和验收。

### `proposed` / `approved` → `rejected`

用户明确放弃整项未交付 Proposal 时，迁入 `rejected/<class>/`，保留提案身份，写明 `Status: rejected — <一行理由>`，并修复入链。只移除一个 Flow Node 不拒绝整项 Proposal；已正式交付的决定与验证证据必须保留，不自动回滚或清理过程产物。

删除记录或过程产物另行取得授权，并核对内容保全及入链。删除不是拒绝迁移的替代路径。

### `implemented` → `archived`

前提：已完成使命，且不再指导日常工作。

1. 移动到 `archived/<class>/`（不再有 `implemented` 层）。
2. `Status: implemented` 下一行插入 `Archived: YYYY-MM-DD`。
3. 除此之外**不改正文**：不翻译、不重排、不更新事实、不修出链。
4. 修复或删除活跃文档中指向它的入链。活跃文本可以有意引用归档记录作为历史背景，但不要把归档当现状权威。

归档只用于已被替代或不再生效的决定，须用户明确授权。归档与删除是不同决定，均不自动执行。

### `implemented` → 删除

仅当整个决定已被新提案完全吸收，且所有独特理由、备选方案、代价、验证方式与遗留缺口都已迁入新提案、所有入链已修好时执行。删除前逐项核对，不要以"Git 历史还有"作为唯一备份。

## 6. 入链维护

每次移动、改名、删除都要扫入链：

```bash
rg -n "<旧文件名或旧路径片段>" <文档根目录>

# 再让校验器把这些引用文件一起检查
python3 scripts/verify-proposals.py <proposals-root> --link-scope <文档根目录>
```

处置三种情况：

1. 指向现状文档的链接——改到新路径；
2. 指向历史引用的链接——改到 `archived/` 路径，或删掉；
3. 指向 Proposal 内部互链的——同批修复。

校验器会扫描非冻结目录内的相对出链与本目录内的本地入链。传 `--link-scope <docs-dir>` 可把引用 Proposal 的外部文档一并纳入检查，可重复传多个目录；这样移动或删除文件时，断链在调用方就会被发现，而不是等人偶然读到。归档记录双向都不查出链。本体受检时，Proposal 正文和外部文档指向注册 `.wopal` 的链接都按同一受检版本验证；目标在该版本中缺失即报错。其他跨仓链接仍须锚定空间根，已正确锚定但当前布局不可见的目标记为警告，由人工核对。不在 Git 仓库内的相对链接仍按严格规则处理。

## 7. 校验器边界

`scripts/verify-proposals.py` 只做**单快照静态确定性检查**：

- 目录与六类闭集、路径命名（日期须为真实日历日期）、禁 `proposal/` 与 `INDEX.md`；
- 从父目录入口调用时，同时拒绝与 `proposals/` 并存的单数 `proposal/`；
- 路径 `{lifecycle}` 与文件头 `Status` 一致，且文件头只有一条状态行；
- 每个格式化文件的身份字段（`Class`、`Created`）及其取值；
- 骨架必填章节与禁用章节；
- 评审字段与临时评审记录：新写提案的 `Review`、`Verification` 在 `--require-review-fields` 下必须齐全、唯一且合法（`PENDING`、`PASS / REVISE / BLOCK — YYYY-MM-DD`，仅 `Review` 还允许 `SKIPPED — YYYY-MM-DD`，日期为真实日历日期）；头部结果须与阶段及保留的详情相符（`PENDING`/`SKIPPED` 不配详情，裁决与详情 Verdict 一致，部分交付详情须有 `- **Scope**: partial — ...` 且不能支撑整份提案的 `Verification: PASS`）。旧文档缺字段时兼容，但已出现的字段照常校验。临时评审记录的阶段标记：未批准只许 `## Review`，已批准只许 `## Review and Verification`（批准后复审可暂时保留 `## Review` 且须在其前），`implemented/` 两者皆禁，且首行为 `- **Verdict**: PASS | REVISE | BLOCK`；默认树扫描不查 `rejected/` 与 `archived/`；用 `--require-review-fields` 显式指名的 `rejected/` 文件仍按严格字段检查（缺项或非法报 `REVIEW_FIELD_*`），`archived/` 不能作为严格目标；
- `Status: approved` 的三条授权字段、`Approved` 的真实日期与批准人、`Delivery` 取值；
- `archived/` 的 `Status: implemented` 与紧贴其下一行的 `Archived: YYYY-MM-DD`，不查其出链；
- 非冻结目录的相对出链可达、无本地绝对路径（HTTP(S) URL 里的路径段不算本地路径）、本地入链不断链。逃出引用文件所在 Git 仓库且在当前布局中不存在的目标记为 `LINK_OUTSIDE_REPOSITORY` 警告；警告会打印并计数，但不改变结论。

它**不**做：历史数据库、冻结内容哈希清单、Git 历史回退比对、跨仓库全量扫描。跨提交的状态回退（例如曾为 `implemented/` 的文件被移回 `proposed/`）与归档正文篡改，靠 Agent 规则与正常评审把关。

文件名 slug 词数与章节顺序属于写作约定，不是结构不变量：脚本只查章节是否存在，不查形状。

所有 Markdown 记录均须遵循当前生命周期及类别目录规范，具备必填头部字段。根目录游离文档、位置错误或元数据缺失均校验失败。
