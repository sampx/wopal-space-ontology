---
name: dev-flow AGENT RULES
description: 组织开发和校验 Plan 的模块守则
maintenance: 只保留本目录独有的长期约束。维护本文件必须遵循 space-master 的守则维护规范。 Maintaining this file must follow the agent-rules maintenance specification in space-master.
---

# Agent Rules — dev-flow

继承 [本体守则](../../AGENTS.md)。

## Scope and Owning Design

- 本目录维护开发流程、操作参考、Plan 模板和文档校验。[所属设计](../../docs/DESIGN-coding-workflow.md)。

## Local Constraints and Traps

- `verify-plan.py` 只读单个 Plan。不查 Graph、不调用 CLI、不改文件、不推进状态。文档格式合格不是批准或任务完成证据。
- Python 校验与 SDK 查询对共享字段的解释一致。仅用于文档门禁的检查留在技能内，不为查询另造质量门禁。

## Local Verification

- 修改 Plan 校验时运行 `python3 -m pytest skills/dev-flow/tests/python/ -v`，检查通过和拒绝样本；校验边界变化同时核对所属设计。

## User-Supplied Rules

(None)
