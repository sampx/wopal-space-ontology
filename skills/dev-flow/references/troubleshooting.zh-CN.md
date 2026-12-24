# 故障与恢复

查询、Flow Graph 写入、Plan 校验、Git 步骤或 Issue 更新失败或状态看起来不一致时使用本指南。先保留真实现场并停止受影响工作；不伪造成功、不重放已落地的合并、不手改 Graph 状态。

## Flow Graph 操作

| 失败 | 处理 |
|---|---|
| `DF_CONFIRM_REQUIRED` | 在 CLI 调用中加上显式 `--confirm` 写入请求，并说清要写入什么。`--confirm` 不是用户批准。 |
| `DF_REVISION_CONFLICT` | 先重读 `wopal space df status --json`，核对真实 Git/文档状态，再用最新 `revision` 只重试尚未生效的变更；不要盲重发。 |
| `DF_TRANSITION_INVALID` | 核对四状态合同（`pending → implementing → validating → done`，`validating` 退回 `implementing` 须同时清空旧 `reviewResult`/`userAcceptance`）及必填字段（如 `targetBranch`、完整 `worktree`、Plan 模式的 `planIds`、进入 `done` 前的 `delivery`）。 |
| `DF_DEPENDENCY_UNSATISFIED` | 进入 `implementing` 前所有入边前置节点必须 `done`；仍有出边的未完成节点不能移除。先与用户决定边或下游处置，绝不用删节点自动放行。 |
| `DF_REFERENCE_INVALID` | 修正 `projectId`、规范 `source.locator` 或工作区路径到真实注册身份；不要改写 `source` 拼接不同授权。 |
| `DF_WORKTREE_CONFLICT` | 两个未完成节点指向同一真实目录或互相包含，或占用同项目相同 branch；先解决真实工作区归属再继续。 |
| `DF_NODE_CONFLICT` | 同 ID 已存在且不可变身份（`projectId`、`workflowMode`、`source`）不同；复用原节点或使用新的不复用 ID。 |
| `DF_LOCK_BUSY` | Graph 文件锁被占用；等待后重读再重试。不强占或手改锁与失败残留。 |
| `DF_GRAPH_INVALID` / `DF_WRITE_FAILED` | Graph 文件损坏/不支持或写入失败。保留原字节与失败现场，先检查真实 Git/文档并上报，不盲目重建。 |
| `DF_NODE_NOT_FOUND` | 重复 remove 没找到节点；不要据此推断过去完成，重读 `status` 核对真实交付证据。 |
| 写入成功但响应丢失 | 重读 `status` 核对事实；相同不可变身份的 `create` 返回既有节点（`alreadyExists: true`），不覆盖。 |

Git 已成功而 Graph 写入失败时，先核对实际提交、文档和证据，再补记录，不重复合并。Graph 缺失时 `revision: null` 只表示没有快照；带旧 `revision` 的更新不能把它当成全新初始化。

## Plan 校验与查询

| 失败 | 处理 |
|---|---|
| `PLAN_FORMAT_INVALID` | 修正 `wopal-plan/v1` 头部/Task 语法：`Format`/`Project ID`/`Source`/`Design Source` 各一，`Project ID` 匹配目录推导项目（本体为 `.wopal`），合法 `Source`（本体禁止 Issue 来源），Task ID 唯一，每个 Task 至多一行 `- [ ] Done`/`- [x] Done`。 |
| `PLAN_LEGACY_FORMAT_UNSUPPORTED` | 缺少 `- **Format**: wopal-plan/v1`，属于旧格式，列表会跳过。保留历史、不批量迁移；新 Plan 必须用 v1 格式。 |
| `PLAN_FORMAT_UNSUPPORTED` | 未知 `Format` 值；确认文档确实是当前 Plan 后改回 `wopal-plan/v1`。 |
| `PLAN_SCOPE_INVALID` / `PLAN_NOT_FOUND` / `PLAN_AMBIGUOUS` | 确认 Plan 位于 `.wopal-space/plans/<project>/`（或其 `done/`）且 planName 合法；用 `wopal space plan list` 定位、`wopal space plan view <planName> --project <id>` 查看。重复身份按歧义报告，不默默择一。 |
| `PLAN_DOCUMENT_INVALID`（校验器） | 清理成品 Plan 中残留的模板提示：HTML 注释和模板占位文本；或按提示修正 `Status`（`proposed / approved / done`）、`Verification` 及可选 `Review` 的缺项、重复、非法值或日期（未做开工前评审直接省略 `Review`；`--require-review-fields` 下不写 `PENDING`/`SKIPPED`）、含混或重复的 `- **Verdict**:` 行、`done` Plan 仍保留的 `BLOCK` / `REVISE` 结论，以及头部与保留详情的对应关系。`--require-review-fields` 对新稿要求 `Status` 与 `Verification` 必填、`Review` 可选；旧稿在默认扫描下继续兼容。 |
| `REVIEW_FIELD_*`（提案校验器） | 修正对应提案的 `Verification` / 可选 `Review` 头部字段：`--require-review-fields <提案路径>` 下缺 `Verification` 报 `REVIEW_FIELD_MISSING`（显式指名的 rejected 文件同样检查），重复报 `_DUPLICATE`，非法值/日期（或严格模式下 `Review` 写 `PENDING`/`SKIPPED`）报 `_INVALID`，头部与详情不符、严格模式下有 `## Review` 却缺头部 `Review`、`implemented/` 仍带 `BLOCK` / `REVISE`，或 `proposed`/`approved` 上未处置的 `BLOCK`/`REVISE` 缺详情时报 `_MISMATCH`；分批交付的局部详情把 `- **Scope**: partial — <覆盖范围>` 写在 Verdict 行紧接的下一行，整份头部 `Verification` 保持 `PENDING`。 |
| 查询返回 `graphStatus: "corrupted"` 或 `failures[]` | 文档/Issue 本身仍可读，关联状态单独失败。报告 `graphError`/failures，检查真实 Graph 状态，修复前不要依赖 `activeDeliveries`。 |

## Git、工作树与恢复

| 情况 | 处理 |
|---|---|
| 合并冲突 | 停下并汇报双方内容与保留选择，由用户拍板；不自动选 `--ours`/`--theirs`。 |
| 预期之外的提交或分支推进 | 检查真实 refs/status 并汇报；不 reset 或覆盖他人工作。 |
| 需要丢弃未合并提交、删除分支/工作树、动共享仓库或推送 | 先停下取得用户明确授权。 |
| 工作区有无关脏改动 | 不 stash/reset/clean。只动本次相关的文件（验收期阻塞小修就在当前 worktree 里修），文件冲突时停下。 |
| 工作树清理被阻止 | 已有跟踪修改、未忽略的未跟踪文件或子仓库本地独有工作可能是唯一副本时清理会停下。保存或发布报告的本地工作后再重试；被忽略的缓存/构建产物不阻塞清理。 |
| squash 交付核对 | 核对落地内容、授权差异与证据；squash 不依赖提交祖先关系，合并成功也不授权删除源分支。 |
| 先合并后验收 | 合并是普通 Git 提交，日常同步不区分是否验收，同步前先问用户。 |

## Issue 维护失败

- 权限、网络、限流、歧义或非 GitHub 仓库错误：报告解析出的仓库身份、实际 Git 与 Graph 状态和错误；停止写入该仓库，绝不回退空间根仓库。
- Git 集成与 Graph 更新已成功后重试 Issue 操作，不得重复集成或改写已记录的交付事实。
- 部分交付、失败或尚有剩余范围时，不关闭 Issue；获授权后如实更新。
