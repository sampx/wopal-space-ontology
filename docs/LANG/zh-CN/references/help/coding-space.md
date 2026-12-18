# 空间使用指南 — Coding 类型参考

本文档只包含 coding 类型空间相对通用的增量内容。通用内容见通用参考。

---

## 这个空间适合做什么

本空间面向软件开发。主要工作目录是 `projects/`，代码仓库放这里。大部分任务会涉及阅读、编写、审查或管理代码。

---

## 开发工作流程

日常工作走统一的 `dev-flow` 入口，按真实授权来源分流：

- **Direct** — 既定设计内、经你明确授权的工作，或 `Delivery` 为 `direct` 的获批 Proposal。不创建 Plan/Task。
- **Plan** — `Delivery` 为 `plan` 的获批 Proposal，或你明确选择用 Plan 处理的普通项目 Issue。Task 与 `- [ ] Done` 勾选都在 Plan 文档自身；Plan 须由你批准实施安排，状态为 `proposed / approved / done`；实施进度由 Graph 记录。
- **Proposal** — 新增、调整或推翻设计决定。Issue 不能授权设计变更。
- **Issue** — 在目标项目自己的 GitHub 仓库记录既定设计内的缺陷或任务；本体不使用 Issue。

走 Proposal 或 Plan 的工作，进度记录在 Flow Graph：每个节点记录目标分支、工作区、实施评审结果、用户验收与正式交付。主控在关键里程碑提交 Graph 与 Plan，移除已完成节点前保存完整交付记录。用户直接交办的小修和 Issue 修复无需为此创建交付节点。

- **获批 Proposal 和 Plan 的交付必须独立实施评审和验证**；是否安排开工前评审和请谁评审由你确认
- **即时优化、小修和用户直接委托修复的普通项目 Issue** 不强制评审，仍要完成受影响的检查
- **简单改动**落在既定设计内，经你明确授权即可走 Direct
- 仅凭复杂程度或并行需求不会创建 Plan

你不需要掌握完整的流程。告诉我需要做什么，我来分流推进。

---

## 项目级规则

`projects/` 下的每个项目都可以有自己的 `AGENTS.md`，定义项目专属的开发规范：

- 语言和框架约定
- 测试要求
- 提交风格
- Agent 在该项目中的行为

**在某个项目开工前，先看项目的 `AGENTS.md`。** 空间规则是基线，项目规则更具体，冲突时以项目规则为准。

---

## Coding 空间常用命令和技能

| 命令/技能 | 为什么这里更常用 |
|-----------|----------------|
| `dev-flow` | Direct、Proposal、Issue、Plan 的统一入口：场景路由、Plan/Issue 编写与公共交付 SOP；自动加载 |
| `df-implement` | 实施质量：代码、测试、现状 DESIGN 与规约同步 |
| `df-implement-review` | 对完整交付做独立实施评审与验证 |
| `agents-collab` | 子代理协作协议（Wopal→Fae→Rook） |
| `/review` | 所有非 trivial 代码都要经过审查 |
| `/commit` | 确保提交信息遵循规范 |

**编码任务的协作方式：**

1. Wopal 核对授权来源，按 `dev-flow` 分流（Direct 或 Plan），把交付节点记录到 Flow Graph
2. Fae 按 `df-implement` 实现、测试，并同步文档与规约
3. 实施和检查完成后，Wopal 报出候选版本和验证结果，请你确认独立评审者（Rook 是可选人选），按 `df-implement-review` 完成评审（力求两轮内收敛）
4. 发现问题 → Fae 返工 → 经你确认后由原评审者或指定评审者复验
5. 评审通过 → 你验收交付 → Wopal 完成正式交付与收尾

你不需要管理这个流程——告诉我需要做什么就行。
