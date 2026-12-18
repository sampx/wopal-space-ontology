# {plan_name}

- **Format**: wopal-plan/v1
- **Project ID**: {project_id}
- **Source**: {source_locator}
- **Design Source**: {design_source}
- **Status**: proposed
- **Review**: PENDING
- **Verification**: PENDING

<!-- Review 与 Verification 从创建到收尾保留：真实裁决由评审者写 PASS / REVISE / BLOCK — YYYY-MM-DD，只有开工前 Review 可经用户授权记 SKIPPED — YYYY-MM-DD 并留下依据；走 Plan 的工作必须独立实施评审，处理 Blocker 和 Warning 后由主控记最终通过；新稿及已批准、尚待验证时没有当前阶段结论均保持 PENDING。首次批准时删 Review 详情；用户授权收尾时删 Review and Verification 详情，并保留两项头部结果。普通项目小修无需创建 Plan；如附带编辑本文档，不要求独立评审，也不改字段校验规则。一份 Plan 属于一次交付；分批交付的局部范围只在分批的 Proposal 详情中标注，不写进 Plan。使用前删掉模板提示。 -->

## Goal

<本项目本次要做成什么>

## Context

<实施必须知道的背景，引用提案或既定设计，不抄写设计>

## Interfaces

<本次影响的共享或对外接口；无则写 N/A>

## Constraints

<没有在设计中写过的实施约束；无则写 N/A>

## Verification

- <这次交付共同要验什么、谁验、用什么办法、怎样算过>

## Implementation

### Task T1: <任务标题>

**Design Source**: <这一任务落实的提案条款或现状设计章节>

**Behavior**:
- <能看到的结果>
- <重要失败或边界结果>

**Pre-read**: <实施前需要阅读的材料；无则写 N/A>

**Interface**: <仅记录本任务特有的接口变化；可省略>

**Constraints**: <仅记录本任务特有的约束；可省略>

**TDD**: <true 或 false，后者说明原因>

**Verify**: <命令或可判断的通过标准>

**Done**:
Actually touched files: <主控核对任务通过后填写>
- [ ] Done

## Order and Parallel Write Sets

<!-- 多个任务或并行时使用，写清前置任务和各自能改的文件。 -->

| Wave | Task | Agent | Dependencies | Write Set | Rationale |
|---|---|---|---|---|---|
| 1 | T1 | <负责人> | None | <路径> | <安排理由> |
