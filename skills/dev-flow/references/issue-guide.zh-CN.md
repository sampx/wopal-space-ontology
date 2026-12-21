# Issue 编写指南

Issue 记录既定设计内的问题或任务。Issue 归属目标普通项目自身的 GitHub 仓库，不在空间根仓库集中管理，也不按 `project/*` 标签路由。本体不使用 Issue；按 `ontology-evolution` 区分既定设计内的直接实施与需获批提案的设计变更。

Issue 本身不能授权设计变更。需要新增、调整或推翻设计决定时返回 `df-proposal`。用户明确授权后，既定设计内可以直接实施；用户明确选择 Plan 时才创建 Plan。Issue 管理不自动启动 Plan。

## 项目归属与仓库身份

1. 先解析注册项目、实际 Git remote 与完整仓库身份（`host/owner/repo`）。普通项目身份用空间注册的项目 ID（如 `projects/app`）。
2. 多 remote 产生歧义、不是 GitHub 仓库、权限不足时，报告实际解析结果与失败原因并停止写入。**不得回退到空间根仓库，也不得猜测仓库。**
3. 跨项目同号 Issue 不混淆：所有定位与记录都使用完整 `host/owner/repo` + number；两者合起来才是唯一身份。Plan 的 `Source` 与 Flow Graph 的 `source.locator` 都写 `issue:<host>/<owner>/<repo>#<number>`，关联只指向真实 Issue，不复制其权威状态。
4. 旧空间根仓库中的 Issue 保留原身份与追溯链接。默认不自动转移、不重新编号、不删除、不关闭；需要迁移时须另行明确授权，并核对 GitHub 实际结果。

## 查询

查询使用只读 CLI（以实际版本 `--help` 为准）：

```bash
wopal space issue list --project projects/app --state open
wopal space issue list --repository github.com/owner/repo --state all --json
wopal space issue view 42 --project projects/app --json
wopal space issue view 42 --repository github.com/owner/repo
```

- `--project` 按注册项目过滤，`--repository` 按完整仓库身份过滤；两者同时给出时必须一致。
- 结果区分仓库身份与项目关联，跨仓库同号不会合并。`activeDeliveries` 只显示未 `done` 的关联交付节点；Graph 缺失或损坏时文档/Issue 仍可读，并单独报告关联状态。
- 性能差或字段不足时，用原生 `gh` 按显式 `--repo` 只读查询也可，但不得以此替代仓库身份解析；不要直接查空间根仓库。

## 创建、编辑、关闭、合并整理与删除

创建、编辑、关闭、合并整理及经授权删除由 Agent 按本指南调用原生 `gh`（显式 `--repo`），不建设重复 CLI/SDK 写操作。命令示例以实际 `gh` 版本为准：

```bash
gh issue create --repo owner/repo --title "add skills remove command" --body-file - --label "type/feature"
gh issue edit 42 --repo owner/repo --add-label "type/bug"
gh issue comment 42 --repo owner/repo --body-file -
gh issue close 42 --repo owner/repo --reason completed
```

- 写入前先确认 `--repo` 就是第 1 步解析出的目标仓库，并说明要修改的 Issue 身份。
- 标签只表示该仓库自身的语义；不依赖 `project/*` 标签路由或迁移。
- **合并整理**：多个 Issue 实际描述同一份实施时，用原生 `gh` 在保留的 Issue 中记录被合并来源（链接/编号），在被归并 Issue 中写明 `Merged into: #N`，移除活动标签并以 `not planned` 关闭。重复执行保持幂等；已经归并到别处的 Issue 不再重复改写。
- **删除**：仅用于创建错误的 Issue。删除前须取得用户明确授权；可用 `gh issue delete` 等原生能力执行并核对 GitHub 实际结果。不要用 close 代替删除垃圾记录。
- 创建、编辑、关闭、归并和删除统一遵守现有标题、类型、内容与管理规范（见下文）；不新增第二套格式。

## 标题与类型

Issue 标题是自由文本，允许可选的宽松 type 前缀：

```text
<自由描述>
<type>: <描述>
<type>(<scope>): <描述>
```

- `type` 若存在必须合法；`scope` 可选；`description` 使用英文祈使句，≤ 70 chars（量的是 type 前缀之后文本），整行 ≤ 100 chars。
- 标题使用英文；body 内容使用用户偏好语言。
- 类型标签映射沿用目标仓库的语义：

| type | 用途 |
|---|---|
| `feature` | 新功能 |
| `fix` | Bug 修复 |
| `perf` | 性能优化 |
| `refactor` | 重构 |
| `docs` | 文档更新 |
| `test` | 测试相关 |
| `chore` | 工具 / 构建 |
| `enhance` | 功能增强 |

示例：`add skills remove command`、`fix: handle expired tokens`、`perf(sync): reduce issue body rewrite cost`。

## Issue body 五段结构

所有 Issue body 按顺序使用以下五段：

| 段落 | 标题 | 用途 |
|---|---|---|
| 1 | `## Goal` | 一句话目标 |
| 2 | `## Context` | 背景、研究发现、决策依据、参考资料 |
| 3 | `## Scope` | `### In` + `### Out`，明确范围边界 |
| 4 | `## Acceptance Criteria` | 可验证的完成条件；采用 Plan 时再细化 Task |
| 5 | `## Related Resources` | 关联文档（Plan、Proposal、PRD 等）表格 |

Roadmap 生成的 Issue 可在 `## Goal` 之前保留 `- **Product**` / `- **Phase**` 元信息行；Slice Issue 可保留 `## Depends on` 与 `## Demo`。同步或编辑时保留这些既有内容，不重写、不规范化无关段落。

## 与 Plan、Proposal 的关系

| 场景 | 流程 |
|---|---|
| 既定设计内的 Issue，用户明确选择 Plan | 新建同项目 Plan，`Source` 写 `issue:<host>/<owner>/<repo>#<number>`，`planIds` 关联该 Plan |
| 既定设计内的 Issue，用户明确授权直接实施 | Direct 实施；Flow Node 的 `source.kind` 为 `"issue"`，locator 同上；不创建 Plan |
| Issue 需要改变设计 | 返回 `df-proposal`；获批后按 Proposal 的 `Delivery` 进入 Direct 或 Plan |
| 多个 Issue 实际是一份实施 | 先按上文合并整理，再建一个 Plan 或一次 Direct |

明确授权实施的 Issue Direct 默认登记 Flow Graph 节点，不新建 Proposal 或 Plan；用户明确暂缓时不登记。按 [dev-flow 正式交付检查](../SKILL.zh-CN.md#正式交付检查)核对授权、登记、送审和收尾。Issue Direct 和其他正式交付一样须独立实施评审、验收及合入验证；评审报告和处置证据由主控按交付指南记入 Graph。

同一个交付节点关联多个 Plan 时，这些 Plan 必须属于同一项目、具有相同的规范 `Source`（与节点 `source` 一致），并共享工作区、评审、用户验收和正式交付。不同 Issue 或 Proposal 的 Plan 分别建节点，不混入同一节点。Plan 文档自身保存 Task 定义与 `- [ ] Done` / `- [x] Done` 勾选进度；Issue 不复制 Task 进度，Plan 也不拥有节点状态。

## 交付后更新与失败处理

- 实际交付并达到用户确认的结果后，按用户授权与既有约定用原生 `gh` 更新或关闭 Issue；写入前核对仓库与 Issue 身份。
- 部分交付、失败或尚有剩余范围时，不误关闭 Issue；更新时如实说明已交付部分与剩余范围。
- 只有整项 Proposal 已获完整交付和用户验收，才由 `df-proposal` 迁移到 `implemented/`；单个 Plan 或 Task 完成不自动关闭其他来源或整项 Proposal。
- Issue 维护失败（权限、网络、歧义、限流等）时，报告实际 Git 与 Flow Graph 状态以及失败结果；重试 Issue 操作不重复集成 Git，也不重复写 Graph 已记录的完成事实。
