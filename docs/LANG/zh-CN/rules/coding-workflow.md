---
trigger: model_decision
description: 在 coding 空间开展产品/项目研发、编写或审查文档、处理提案与 Plan、维护项目规范，或协调 dev-doc-master、space-master、df-proposal、dev-flow 与实施/评审技能时遵循此规则。
keywords:
  - 'coding workflow'
  - 'dev-doc-master'
  - 'space-master'
  - 'df-proposal'
  - 'dev-flow'
  - 'df-implement'
  - 'df-implement-review'
  - 'df-proposal-review'
  - 'proposal'
  - 'DESIGN'
  - 'PRD'
  - 'AGENTS.md'
  - 'cupdate-design'
  - 'cupdate-prd'
  - 'cupdate-proposal'
  - 'cupdate-agent-rules'
  - '开发流程'
  - '现状设计'
  - '设计文档'
  - '提案'
  - '工作流规则'
---

# Coding 空间技能协作与调用规则

本规则为多产品、多项目工程空间提供统一的元协作路由：不绑定单一技术栈或固定仓库路径，而是明确能力底座与流程技能的职责边界及按需调用方式，驱动任意项目建立严谨的提案、分片现状 DESIGN、分级 `AGENTS.md`、自动化测试与独立评审体系。

## 开发流程与技能分层

### 端到端开发流程（`dev-flow` 为可选中间层）

```text
PRD（产品目标，dev-doc-master）
    ├─ Issue（既有设计内的问题/任务） ───────────────┐
    └─ Proposal（设计决定有变，或本体修复/进化，df-proposal）        │
           └─ 方案评审（df-proposal-review）→ 用户批准 ┤
                                                     ▼
                          ┌──── 直接交付（本体由 dev-flow 编排）────┐
                          │                                              ▼
                          └─ 明确采用 Plan 的 Issue 或获批 Delivery: plan 提案（dev-flow + Graph）
                                                                         │
                                                                         ▼
                                     df-implement（代码与测试 → 现状 DESIGN → 各受影响层级规约）
                                                                         │
                                                                         ▼
                                 df-implement-review（独立评审：提案目标、代码/测试、DESIGN、规约）
                                                                         │
                                                                         ▼
                                                        用户验证 → 授权交付
```

### 技能分层与按需调用关系

```text
能力底座（单一规则真相源，按需调用，不重复抄写）：
  • dev-doc-master   ── 产品 PRD、产品 DESIGN、项目/模块现状 DESIGN（写作、防并行分片、实测取证、Slop Checklist）
  • space-master     ── 空间治理、项目/目录 AGENTS.md（三级归属、门禁实证、Rule Audit）与项目 README.md
  • rules/testing.md ── 通用测试与验证原则、分层及 TDD 决策规则

流程技能（只管阶段推进与质量门禁，需要写/改/审文档或规范时显式调用底座）：
  • df-proposal ──▶ df-proposal-review ──▶ [本体 Direct: dev-flow] ──▶ df-implement ──▶ df-implement-review
        │                                                            │    │               │
        └─ 正文表达参照 dev-doc-master（不动现状 DESIGN）              │    │               └─ 文档与流水账审查参照 dev-doc-master
                                                                     │    └─ 长期工程约束变更 → 调用 space-master
                                                                     └─ 对外行为/契约变化 → 调用 dev-doc-master 同步模块子 DESIGN
```

## 按场景路由与禁止越界

| 任务场景 | 首选入口 | 关键边界与排除项 |
|---|---|---|
| 编写、更新、按模块拆分或校验产品 PRD / 产品 DESIGN / 项目或模块现状 DESIGN | `dev-doc-master`（`/cupdate-prd`、`/cupdate-design`） | 项目/模块 DESIGN 仅写核实已落地的现状；产品 DESIGN 负责前瞻架构与能力图；不抢 `/cupdate-agent-rules` 或 `/cupdate-readme` |
| 创建、维护或审查业务/产品 Proposal 生命周期（`proposals/{proposed,implemented,rejected,archived}/{class}/`） | `df-proposal`（`/cupdate-proposal`） | 管批准的目标、设计决定、范围、验收与 `Delivery: direct \| plan`；用户明确授权的调整在验收前融入当前提案；普通项目在既定设计内按明确授权实施，本体修复与进化必有本体 Proposal |
| 独立方案 / Proposal / Plan 评审 | `df-proposal-review` | 按该技能审查决策、可行性、范围覆盖与文档质量；业务 Proposal 的评审者记录结论，不代作者修订方案或代用户批准 |
| Issue 管理（创建、查询、编辑、合并、关闭） | `dev-flow` | Issue 管理不启动 Plan 生命周期。 |
| 既定设计内明确采用 Plan 的 Issue，或已批准且 `Delivery: plan` 的 Proposal；以及这些 Plan 的生命周期 | `dev-flow` | 仅这两种 Plan 入口。本体 Direct 使用 dev-flow 公共 SOP；单独写提案或独立评审不触发 dev-flow。复杂程度或并行需求本身不构成 Plan 授权。 |
| 具体代码实现、测试验证与交付同步 | `df-implement` + `rules/testing.md` | 遵守授权目标；`direct` 默认隔离工作树，用户或主控另有指定除外。按 `df-implement` 实施并验证代码，调用 `dev-doc-master` 同步受影响现状 DESIGN，再调用 `space-master` 审查和同步各受影响层级规约；执行适用交付门禁 |
| 实施完成后的独立评审和验证 | `df-implement-review` | 按该技能核查完整交付；提案驱动的交付由实际评审者记录验证和结论，不修改交付成果 |
| 创建、审计或维护空间/项目/文档/模块 `AGENTS.md`、项目 `README.md`，或装删外部技能 | `space-master`（`/cupdate-agent-rules`、`/cupdate-readme`） | 生成由 Harness 自动注入、不可绕过的分级 `AGENTS.md`（接通 `Doc sync` 与现状 `DESIGN` 同步的项目根规范、轻量 `docs/AGENTS.md` 护栏卡、按需模块子目录规范）；遵循父子不重复、机械门禁非空正反实证、历史 `BUSINESS_RULES.md` 只读兼容；不负责编写 PRD/DESIGN |
| 修改本体能力资产（技能、规则、Agent、命令、插件、装配） | `ontology-evolution` | 本体修复与进化必须先走 `df-proposal` 并通过评审与用户批准，再走 `dev-flow` 本体 Direct；`ontology-evolution` 负责本体领域操作，不使用 Issue。纯维护按已有授权 |

## 跨层硬约束

1. **按需加载，禁止复制规则**：流程技能在需要写/改/审文档或工程规范时显式调用 `dev-doc-master`、`space-master` 与 `rules/testing.md`，绝不在流程技能内抄写模板、写作细则或审计清单。
2. **一类事实一个权威归属**：PRD 管产品目标，Proposal 管授权实施目标、设计决定、范围、验收及生命周期，Issue 管既定设计内的缺陷与任务，可选 `dev-flow`/Plan 管复杂实施拆分，Graph 管跨 Plan 依赖，项目/模块 DESIGN 管已交付现状与生效业务规则，各适用层级规约管长期工作约束与门禁。Proposal 部分交付不冒充全部实现，单个 Plan 完成不自动将 Proposal 标记为 `implemented`。
3. **多 Agent 并行文档防冲突**：所有主 `DESIGN.md`（产品与项目）均不在头部枚举 `Sub-DESIGNs`；项目主 `DESIGN.md` 压薄为地图并默认按模块拆 `DESIGN-<module>.md`；日常模块改动与修 Bug 仅改写集内所属子文档，发现授权写集外漂移只上报主控协调，严禁越界修改共享文档；不手抄易变代码清单，以真实源码、测试与实跑结果为准，未实测项显式标明。
