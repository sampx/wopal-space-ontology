---
name: ontology-evolution
description: 本体能力进化 — 持续观察、汇总、提案与落地与稀疏 Git 安全
maintenance: 仅在代码、测试或设计无法承载长期约束时维护。只记录会改变未来 Agent 决策的规则；不写一次性任务、实现事实或可从代码直接获得的信息。每次更改同步更新 AGENTS.md，标题与规则一致。
---

# Agent Development Rules

## Canonical References

- 父规约：`.wopal/AGENTS.md`
- 现状设计：`docs/DESIGN-evolution.md`
- 操作指导：`references/ontology-git.md`

## Implementation Rules

`dev-flow` 负责公共交付，`df-proposal` 负责提案；修改本技能时不得另设状态机或另存实施进度。`scripts/ontology-worktree.sh` 只创建/重新挂载并自检；测试必须使用临时 Git 仓库验证真实隔离、复用和部分失败，不能接触活动空间。同步、贡献与删除须各自取得用户授权。

## User-Supplied Rules

（无）
