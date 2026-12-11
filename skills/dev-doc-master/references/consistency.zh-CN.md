# 文档集一致性 — 通用规则

这些规则适用于产品与项目文档集中的每一份文档：PRD、产品 DESIGN、项目主/子现状 DESIGN、领域术语表，以及它们与 Proposal、AGENTS.md 的分工。目标是让每份文档保持单归属、可核实、低冲突、易读懂，并将维护成本控制到最低。

## 不编号章节

标题通过 Markdown 标题层级表达结构，而非数字。写 `## Capability Scope`，绝不写 `## 1. Capability Scope`。章节编号迫使每次插入、移动或删除都要重编号；纯标题层级天然承受结构编辑。适用于每一份生成或更新的文档。

## 现状准确性（项目/子 DESIGN）与过程禁语

**项目与子模块 DESIGN 是现状文档**：它们只描述当前在代码中已落地、可核实存在与运行的系统行为、接口契约、生效业务规则与失败边界。未实施的未来提案、待开发计划、构想态接口归 **Proposal**，绝不预先冒充为已支持功能。

**产品 PRD 与产品 DESIGN** 承载产品方向、系统分层与能力图，允许陈述已确认的产品意图，但仍必须区分真实实现与方向目标，具体路径/配置事实不得与仓库现实相矛盾。

所有设计文档**禁止过程态迁移碎语**：不写 "deprecated"、"legacy"、"moved from X"、"old path"、"migration"、"已废弃"、"已放弃"、"不再执行"、"历史机制" 之类叙事。当职责归他处所有时，直接陈述当前归属，不写演变流水账。

## 写作风格

准确内容只完成一半工作；另一半是人能读懂。以下规则适用于文档集中每份文档的每一句话。

### 自然语言

写得像工程师向首次接手的同事清楚解释一件事。大声朗读句子——如果像模板拼装或机器套话，立即重写。优先用朴素动词与具体名词，避免抽象名词堆砌和无意义修饰语。

### 一句一个想法

保持句子简短，每句只承担一个核心断言。一句含两个独立论断时拆成两句，避免把契约条件埋进长复合句里。

### 肯定与归属优于否定排除

先正面说明组件实际做什么、拥有什么、谁负责什么，再明确必要限制。边界陈述尽量同时点明两侧各自所有者，例如 `"X handles request routing; Y owns session persistence"`，而非通篇罗列 `"X does not do ..."`。但对于关键失败边界、禁止动作（`must not`）与不可达状态，必须正面且精确地写出禁止条件及触发后果，不可因“肯定优先”而漏掉失败保证。

## 只用相对链接

所有文档链接必须相对于仓库根目录或当前文档所在目录（如 `./DESIGN-auth.md`、`../proposals/implemented/architecture/2026-11-20-oauth.md`）。绝对路径（`/Users/...`、`/Volumes/...`、`file:///...`）一律禁止，确保文档提交进 git 后跨环境依然有效。

## 头部 = 必须，末尾 = 外部参考（可选）

每份文档有两个职责不同的链接区：

- **头部**（标题后的元数据块）：只放**必须遵循**的依赖文档——父文档或受约束的兄弟文档（例如 PRD 的 `Related DESIGN`、子 DESIGN 的 `Parent: ./DESIGN.md`、项目 DESIGN 的 `Parent Architecture` / `Parent Product`、产品 DESIGN 的 `Sibling DESIGNs`）。
- **末尾**（`## References`，**可选**）：只放**项目外的参考资料**（外部协议/规范、上游开源项目、或其他仓库的参考设计）；若没有外部资料，**直接省略整个章节**，不要为凑数而建空表。严禁在此处列举本项目自己的 `DESIGN*.md`、`PRD*.md`、`AGENTS.md`、`proposals/`、源码或测试文件——项目内关联在正文说到时顺手链接。已实施提案（`proposals/implemented/` 或封存 `proposals/archived/`）在解释该行为的那句话处内联挂链接，绝不放进决策清单章节，因为 DESIGN 不承载决策理由。严禁在 DESIGN/PRD 任何位置链接 `proposals/proposed/` 或 `proposals/rejected/`。

一份文档非此即彼，绝不同时出现在头部与末尾 `## References` 中，否则读者无法区分强制约束与背景阅读。

### 义务测试

当不确定外部资料该放哪里时，问“读者是否必须先理解并受限于该文档才能评估本设计”：

- **必须遵循** → 放在头部（跨仓库或不同命名都不削弱依赖义务）。
- **仅作背景参考的外部资料** → 放在末尾 `## References`；若为本项目内文档，直接在正文相关处内联引用，不放末尾。

## 语言

无论正文使用何种语言，每份文档的**章节标题**与**头部字段名**始终保持英文（如 `## Module Architecture`、`> **Status**:`）。质量门脚本按字面匹配这些令牌，稳定词表也保证文档跨项目可比。

正文内容与头部字段值的解释文字跟随用户偏好语言。用户使用中文时，正文与字段解释使用自然流畅的中文；标题与头部字段名保留英文。

## 防并行冲突与单事实单所有者

多 Agent 并行交付时，文档合并冲突几乎全部源于“集中索引文件”和“人人可改共享总文档”。遵循以下结构纪律消除冲突源：

1. **单事实单所有者**：每个核心事实只在所属文档阐述一遍，不跨层级（主 DESIGN ↔ 子 DESIGN ↔ Proposal ↔ AGENTS.md）复制粘贴。
2. **薄主 `DESIGN.md` 地图 + 默认按模块拆分子文档**：多模块项目默认将主 `DESIGN.md` 压薄为系统定位、核心流转与模块地图表，各模块内部架构、接口契约、生效规则与失败边界下沉至 `DESIGN-<module>.md`（不等到 500 行才拆）。紧密耦合的小型单模块项目保留单份 `DESIGN.md`。
3. **全面取消主文档头部 `Sub-DESIGNs` 枚举**：所有主 `DESIGN.md`（含产品 DESIGN 与项目主 DESIGN）均不在头部罗列全部 `DESIGN-*.md` 子文档，凭 `DESIGN-*.md` 文件命名与正文对应章节/模块地图链接识别，并由每个子文档头部通过 `Parent: ./DESIGN.md` 单向挂回主文档。这样多分支并行增改子文档时彻底不碰撞主文档头部。
4. **并行不越界与单模块静默规则**：日常单模块开发或修 Bug 不修改主 `DESIGN.md`。并行任务期间，各执行者只能编辑授权写集内的模块 `DESIGN-<module>.md`；发现主文档或他人模块文档存在漂移时，**只向主控报告漂移，严禁越界修改共享文档**。
5. **不手抄易变代码清单**：严禁把源码目录树、完整 CLI 参数表、全量 API 字段表或函数列表搬进 DESIGN；只写架构边界、行为契约并链接到源码。

## 伴随文档 vs 子 DESIGN

支持性文档按**内容职责**分类，而非按原文件名猜测：

- **子 DESIGN**（`DESIGN-<module>.md` 或 `DESIGN-<topic>.md`）：分解主 DESIGN 中某独立模块或架构关注点的正式架构/契约文档。头部携带 `Parent: ./DESIGN.md`，由主文档正文模块地图或章节链接引用，不出现在末尾 `## References` 中。
- **伴随文档**（如 `BRANDING.md`、`API-CONTRACT.md`、`GLOSSARY.md`）：属于文档集、跨切面复用但并非主 DESIGN 某模块分解的单一真相源。保持原文件名，不强改 `DESIGN-*.md`，在主文档头部 `Companion Documents` 或文档关系表中声明。

若一份原本使用临时名称（如 `AUTH-PROTOCOL.md`）的文件实际承担某个模块或架构子系统的完整契约，应分类并重命名为 `DESIGN-<module>.md`，加上 `Parent: ./DESIGN.md`，并纳入主文档地图。

领域 `GLOSSARY.md` 在产品或项目范围内拥有标准术语定义，按 `references/glossary.md` 编写，由所属主 DESIGN 或 PRD 在 `Companion Documents` 声明。项目引用已有产品级定义，不重复维护。尚待交付的新概念或定义变化归 Proposal，术语表不承担行为契约或架构设计。

## 文档生命周期：草稿与生效

| 状态 | 含义 | 说明 |
|---|---|---|
| `Draft` | 草稿 | 新建或正在补充中的文档，尚未完成实证与评审 |
| `Proposed` | 待审 | 已撰写完毕等待确认，尚未正式生效 |
| `Active` | 生效 | 当前运行契约已核实且正式生效（现状 DESIGN 的常态） |

设计文档没有 `"Completed"` 状态：实施进展或交付任务属于 Proposal 或可选 Plan，不属于 DESIGN 状态值。项目现状 DESIGN 随着系统演化就地同步并维持 `Active`。

## 头部字段集

每份文档头部字段名必须来自以下固定英文词表（不自行发明新字段名）：

| 字段 | 适用于 | 含义 |
|---|---|---|
| `Status` | 每份文档 | 生命周期状态：`Draft`、`Proposed`、`Active` |
| `Updated` | 每份文档 | 最后更新日期，`YYYY-MM-DD`，每次编辑刷新 |
| `Parent Architecture` | 项目 DESIGN、子 DESIGN | 本文档遵循的上层产品架构 DESIGN；独立项目为 `N/A` |
| `Parent Product` | 项目 DESIGN、子 DESIGN | 本文档遵循的产品 PRD；无关联产品为 `N/A` |
| `Parent` | 子文档（子 PRD / 子 DESIGN） | 当前目录树中的直接父文档，如 `./DESIGN.md` |
| `Product Intent` | 产品 DESIGN | 该产品 DESIGN 遵循的产品 PRD |
| `Sibling DESIGNs` | 产品 DESIGN | 本产品核心子系统的项目 DESIGN；其契约约束本设计 |
| `Sub-DESIGNs` | 历史兼容 | 仅用于容忍存量未改老文档不报未知字段错；所有产品与项目主 `DESIGN.md` 均不再在头部枚举子文档 |
| `Sub-PRDs` | 主 PRD | 主 PRD 下每个 `PRD-<topic>.md` 枚举 |
| `Companion Documents` | 主 DESIGN / PRD | 跨切面伴随真相源（如 `BRANDING.md`、`API-CONTRACT.md`、`GLOSSARY.md`） |
| `Scope` | 任何文档 | 标题本身存在歧义时用一行收窄本文档覆盖范围 |

三条约束：

- 不使用与当前文档无关的字段（例如子 DESIGN 不写 `Sibling DESIGNs`）。
- `Parent` 与 `Parent Architecture` 是相互独立的两行，不可合并：`Parent` 指向本目录主文档（`./DESIGN.md`），`Parent Architecture` 指向项目之上的产品架构 DESIGN。
- `verify-docset.py` 将上述规范字段与一组历史兼容字段（`Sub-DESIGNs`、`Sub-PRs`、`Design Source`、`Companion`、`Product PRD`、`Product DESIGN`、`Phase ID`、`Product`）分开管理，后者仅用于容忍未改动的存量老文档；新建或重写文档一律只使用规范字段。

## 强制质量门

每次创建或更新文档集收尾时，先完成语义审查，再运行确定性脚本（不可用脚本替代语义审查，也不可跳过脚本检查）：

1. **语义审查（必查）**：依据 `references/design-project-guide.md` 完成文字质量与防漂移审查；**五项必填覆盖要素**用于实际存在的行为契约，不要求术语定义描述行为流程；术语表按 `references/glossary.md` 核查（其中语言自然清晰、单归属与 **Slop Checklist** 适用于全部文档；**“必须已交付并经代码/运行实测核实”仅约束项目与模块现状 DESIGN**，产品 PRD 与产品 DESIGN 含产品子 DESIGN 允许并应该先于项目实施规划目标架构与未来演进）。
2. **机械门禁（必过）**：运行 `python3 scripts/verify-docset.py <docs-dir> --main DESIGN.md --strict`（代码与文档联动交付时加 `--check-sync [--base <git-ref>]`；PRD 使用 `--main PRD.md`）。输出分三级：`FAIL` 默认阻断（exit 1），`WARN` 在 `--strict` 下阻断，`WARN (advisory)` 永不阻断。验证：
   - 扫描磁盘发现 `DESIGN-*.md` 子文档并确认每个子文档头部带有 `Parent: ./DESIGN.md` 指回（**全面取消所有主文档的 `Sub-DESIGNs` 头部枚举检查**；存量历史文档保留该字段亦不报未知字段错），且均在主文档正文除 `References` 外被链接（零孤立子文档）
   - 零绝对路径（`/Users/...`、`/Volumes/...`、`file:///...`）
   - 相对 Markdown 链接与头部 `./`、`../` 反引号路径均能解析到存在的文件（`FAIL`），`#anchor` 锚点在目标文档中存在对应标题（`WARN`）
   - 末尾 `## References`（存在时）不重复头部链接（`FAIL`），也不列出本项目自己的 `DESIGN*.md`/`PRD*.md`、`AGENTS.md` 或 `proposals/`（`WARN`）
   - 按需存在的本地 `GLOSSARY.md` 在所属主 DESIGN 或 PRD 的 `Companion Documents` 头部登记，并参与通用结构检查；不存在时不强制创建
   - 零未替换模板占位符与空表格骨架行
   - 所有 `##` 章节非空、章节标题全英文且无章节编号，且项目主/生效模块子文档必备 `## Overview and Scope` / `## Business Rules and Failure Boundaries`
   - 严禁链接或引用临时态提案（`proposals/proposed/`、`proposals/rejected/`）及任何临时/非设计文档（`TODO.md`、`PLAN-*.md`、`GAPS.md`、`.tmp/...`）（`FAIL`）
   - 代码块与行内代码之外的正文无过程态/状态泄漏禁语（`deprecated`、`moved from`、`no longer`、`WIP`、`TBD`、`TODO`、`open issue`、`已废弃`、`已放弃`、`不再执行`、`历史机制`、`待修` 等），头部含合法 `> **Updated**: YYYY-MM-DD` 日期、合法英文头部字段与有效 `Status`（`Draft` / `Proposed` / `Active`）
   - 主文档 `## Module Architecture` 声明的 `Source Carrier` 路径与正文中反引号包裹的仓库相对源码路径在磁盘上真实存在（`WARN`）
   - 可选 `--check-sync`：依 `## Module Architecture` 的 `Source Carrier` 将非测试代码改动映射到所属 `DESIGN-<module>.md`，要求同步更新或显式声明 `--pure-refactor "<原因>"` 交评审复核；单篇 `DESIGN*.md` 净删减 `>= 40%` 且 `>= 50` 行时输出 `WARN` 触发契约保留自检

## 文档集一致性与变更联动

修改一份文档时检查受影响的关联文档，但严格遵守并行边界与职责分离：

| 变更类型 | 必须联动检查的文档 | 注意事项 |
|---|---|---|
| PRD 变更 | 产品 DESIGN、受影响项目现状 DESIGN 边界 | 若为未实施能力，走 Proposal 而非预写进现状 DESIGN |
| 产品 DESIGN 变更 | 关联子系统现状 DESIGN（是否产生漂移或需发起 Proposal） | 保持原有产品架构与能力图结构 |
| 代码/功能/Bug 交付 | 受影响模块的 `DESIGN-<module>.md`（+ 必要时薄主 `DESIGN.md`）、受影响的术语表定义及对应 Proposal | 纯内部重构不动 DESIGN；并行期写集外漂移只上报主控 |
| 项目主 `DESIGN.md` | 下属受影响子 `DESIGN-*.md`、关联产品架构边界 | 保持主文档为薄地图，不堆入模块实现细节 |
| 模块子 `DESIGN-<module>.md` | 主 `DESIGN.md` 模块地图中对应一行定位描述 | 仅当模块增删或职责改名时才更新主地图 |
| `GLOSSARY.md` | 所属 DESIGN / PRD、继承术语及使用受影响术语的文档 | 现有含义可直接澄清；领域含义变化须经设计授权及交付核实 |
| `AGENTS.md` | 对应项目/模块现状 DESIGN 与实际命令/测试结果 | 长期工程约束变更交 `space-master` 维护 |

## 文档角色：什么内容归哪里

每个重要事实在工作空间中只有一个权威归属：

| 文档载体 | 承载的内容 | 不承载的内容 |
|---|---|---|
| **PRD** | 产品意图、用户问题、价值主张、产品范围与边界 | 内部架构、模块布局、技术选型、验收代码详情 |
| **Proposal**（`proposals/{proposed,implemented,rejected,archived}/{class}/...`） | 确定的目标设计与重要决策理由（`proposed/`）、最终决策与后果（`implemented/`）、否决防错理由（`rejected/`） | 充当日常系统说明书；记录细粒度代码任务进度 |
| **Product DESIGN** | 产品系统分层、子系统边界、运行时模型、端到端流程、能力路线图 | 单项目内部实现、未交付过程台账 |
| **Project / Sub DESIGN**（现状文档） | **已落地可核实的**项目/模块能力（用户优先）、组件协作、接口与状态契约、**生效业务规则**、异常与完整失败边界 | 未实施蓝图、思考过程、手抄文件树/全量参数表、测试步骤 |
| **GLOSSARY.md**（可选伴随文档） | 标准领域术语、含义、概念关系及范围 | 行为规则、接口契约、实现细节、尚未交付的新定义 |
| **Plan**（可选，复杂实施使用） | 复杂跨模块/跨项目的 Task 拆分、并行写集划分、验证与交付编排 | 替代 Proposal 做架构审批，或替代 DESIGN 成为长期系统说明 |
| **AGENTS.md** | Agent 操作命令、门禁检查、编码约定、分支/测试要求（由 `space-master` 维护） | 系统架构叙事、业务规则讲解、方案对比 |

**历史兼容与临时/非设计文档边界**：项目不再新建独立 `BUSINESS_RULES.md`（亦不使用 `Phase` / `GAPS.md` 跟踪进度）；已生效的业务规则与失败边界直接并入所属主/子 `DESIGN` 契约，待决规则变更归 Proposal。若仓库存有历史 `BUSINESS_RULES.md`，仅作只读历史参考，新规则与失效更新不再写入其中。临时或非设计文档（如 `TODO.md`、`PLAN-*.md`、`GAPS.md` 或 `.tmp/` 下的临时文件）**不属于设计文档体系**——不纳入现态文档集检查，且**绝对禁止在任何设计体系文档（`DESIGN*.md`、`PRD*.md`、`GLOSSARY.md`）中链接或引用**；`verify-docset.py` 会对此类引用直接判 `FAIL`。

**同一事实的两面各自归位**：部署/构建机制 *是什么*（结构、文件分布、回滚语义）写入 DESIGN；Agent 必须 *执行什么命令/门禁* 写入 `AGENTS.md`。双方互链，绝不整段互抄。

## 对齐过程的边界纪律

执行文档整理或一致性对齐时，只修正规则管辖范围内的问题，绝不越权制造决策：

- **修复规则管辖的事**：头部词汇、相对链接、去绝对路径、移除过程态碎语、拆薄主文档地图、清除 AI 流水账与无依据断言。
- **不发明未定决策**：若发现文档描述的产品边界模棱两可、代码与设计发生方向性冲突，记录现象交用户或主控定案。
- **先从代码与运行结果取证**：凡能直接读源码、跑命令或看测试得到答案的事实，直接取证核实，不把机械问题抛给用户反问。
- **报告写集外漂移，不越界修改**：发现与当前任务无关或属于并行他人的文档漂移时，修好自身写集内的事实，在汇报中点明写集外漂移由主控统一协调。
