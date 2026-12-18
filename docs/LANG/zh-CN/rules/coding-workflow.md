---
trigger: model_decision
description: 组织开发主流程，或分辨开发、文档和空间治理分别该用哪个技能时遵循此规则。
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


# 开发技能怎么协作

## 主控与专业角色

收到功能、Bug、重构、提案、Plan 或交付请求，主控先用 `dev-flow` 判断该从哪一步开始。需要改设计时进入提案；普通项目在既定设计内按明确授权处理，本体缺陷和能力进化只从本体提案开始。用户提出的即时优化、小修，或在既定设计内直接实施的普通项目 Issue，不要求独立实施评审。安排评审时由用户确认评审者；主控组织适用的验证和收尾。单独受命的角色只做负责的那一段。

| 事情 | 用哪个技能 |
|---|---|
| 讨论设计、写提案和验证方案、维护决定 | `df-proposal` |
| 独立评审提案、Plan 或设计文档 | `df-proposal-review` |
| 按授权实施、测试、同步受影响文档与规约 | `df-implement` |
| 检查实际改动、验证覆盖和证据 | `df-implement-review` |
| PRD、DESIGN、术语的写法和校验 | `dev-doc-master` |
| 空间治理、各级守则、README、外部技能 | `space-master` |
| 本体观察、专业操作、装配、同步及贡献 | `ontology-evolution` |

## 每件事只认一个来源

- 提案记录设计和两项评审字段；Plan 记录开工批准、两项评审字段及任务。提案或 Plan 驱动的交付必须经过独立实施评审和验证；只有开工前 `Review` 可经用户授权记 `SKIPPED`。新稿及已批准、尚待验证的文档，两项都从 `PENDING` 开始；记录真实评审裁决及最终阶段结果。两者都不另记工作区与实施进度。
- Flow Graph 记录获准安排的实际交付：待开工、实施中、验证中、已收尾。未批准的提案和 Plan 不登记。普通项目 Issue 认自己的 GitHub 仓库；本体没有 Issue 开工路径。
- 用户决定批准、验收、合入和收尾，并确认是否评审、由谁评审。是否独立评审不决定是否必须验证：即时小修也要验证受影响范围，Agent 执行检查并提供证据。`rules/testing.md` 定验证原则，各项目设计和守则定具体办法。合入后验证通过且用户明确许可，才记完成、归档 Plan 或清理。发版上线另按项目办理。
- 现状 DESIGN 只写已实现的事实。写设计和守则时用各自技能，不复制模板与细则。并行只改自己的范围，跨范围的共享文档由主控协调。
