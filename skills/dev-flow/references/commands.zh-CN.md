# 命令与操作参考

可用入口是只读查询/记录 CLI、Plan 校验器和原生 Git/gh；下面补充使用模式与边界，具体参数以已安装版本的实际 `--help` 为准。

## CLI 入口

| 用途 | 入口 |
|---|---|
| Flow Graph 交付节点 | `wopal space df status\|create\|update\|remove` |
| Issue 只读查询 | `wopal space issue list\|view` |
| Plan 只读查询 | `wopal space plan list\|view` |
| Proposal 只读查询 | `wopal space proposal list\|view` |
| 正式交付检查 | `python3 .wopal/skills/dev-flow/scripts/verify-flow.py <目标> [--project <id>] [--authorized-direct] [--deferred] [--requires <nodeId>]...` |
| Plan 机械校验 | `python3 .wopal/skills/dev-flow/scripts/verify-plan.py <Plan 路径> [--project <id>] [--require-review-fields]` |
| Issue 写入 | Agent 按 `issue-guide.zh-CN.md` 用原生 `gh`（显式 `--repo`） |
| Git 与工作树 | 原生 Git、`git-worktrees`（普通项目）；`ontology-evolution` 指导与 `ontology-worktree.sh`（本体） |

CLI 不编排流程、不执行 Git、不写 Issue/Plan/Proposal。用 `--help` 确认参数。

## Flow Graph 操作

```bash
wopal space df status --json
wopal space df status --project projects/app --status implementing --json

wopal space df create --input-json - --confirm --json <<'JSON'
{"id":"<uuid>","projectId":"projects/app","title":"<title>","workflowMode":"direct",
 "source":{"kind":"proposal","locator":"proposal:projects/app:2026-12-16-demo"},"planIds":[],"expectedRevision":null}
JSON

wopal space df update --input-json - --confirm --json <<'JSON'
{"expectedRevision":"<rev>","changes":[{"op":"node.patch","id":"<uuid>","patch":{
 "targetBranch":"main","worktree":{"relativePath":".worktrees/<slug>","branch":"<branch>","baseCommit":"<40-sha>"},
 "status":"implementing"}}]}
JSON

wopal space df remove <id> --revision <rev> --reason completed --confirm --json
```

- Graph 写入不等于 Git 提交；主控按[交付指南](delivery.zh-CN.md#交付记录的-git-保存)在里程碑保存，移除节点前必须确认完整记录已提交。
- `--confirm` 是明确写入请求，不代替用户批准；失败返回稳定错误码（如 `DF_REVISION_CONFLICT`、`DF_TRANSITION_INVALID`、`DF_DEPENDENCY_UNSATISFIED` 等），先重读 `status` 再核对事实。
- 在动手更新前核对相应的授权和证据。只有用户明确确认本次验收并授权收尾，才把节点记为 `done`。
- 状态仅 `pending → implementing → validating → done`；`validating` 可退回 `implementing` 并清除旧 `reviewResult` / `userAcceptance`。
- 交付范围或工作身份变化（`reviewCommit`、`targetBranch`、`planIds` 集合增删、`worktree` 的 branch/baseCommit/relativePath）必须同次清除旧评审与验收结论；只有顺序变化不失效。验收期间在同树单独提交、且不改已审功能或契约的开发脚本/工具小修，无需改动 `reviewCommit` 或清空已通过的评审结论。
- 本节点 `source`、`projectId`、`workflowMode` 创建后不可改；节点移除后 ID 不重用。
- 记录契约、恢复与验收步骤见 `delivery.zh-CN.md`。

## 查询操作

```bash
wopal space issue list --project projects/app --state open --json
wopal space issue view 42 --repository github.com/owner/repo --json
wopal space plan list --project projects/app --source proposal:projects/app:2026-12-16-demo --json
wopal space plan view my-plan --project projects/app --json
wopal space proposal list --project .wopal --lifecycle proposed --json
wopal space proposal view 2026-12-16-demo --project .wopal --json
```

示例参数仅示意；实际可用项目、planName、proposalName 与状态以当前 Space 为准。查询返回的 `activeDeliveries` 只列出未 `done` 的节点，`graphStatus` 单独报告 Graph 缺失或损坏。

## 正式交付检查

从空间根执行；目标为 Proposal/Plan 文件路径（空间相对或绝对）、规范 Issue 定位串或交付节点 UUID。若多个交付无法唯一定位，改用节点 UUID。

- `--project` 只用于 Issue 定位串，多项目关联时必须指定。仅在已有明确 Issue Direct 实施授权时传 `--authorized-direct`；这不是授权凭证。
- `--deferred` 表示用户明确暂缓或放弃未登记的交付；已有节点时核对安排，不自动撤销。`--requires <nodeId>` 可重复，只传约定且仍在 Graph 的前置节点。
- 首行是 `<目标> | <状态> | <结果>`：`OK` 与 `WAIT` 退出 0，`INCOMPLETE` 退出 1，`UNKNOWN` 退出 2。OK 只表示本次可检查记录没有遗漏；WAIT 是正常等待。INCOMPLETE 修复明确缺项后复查；UNKNOWN 先核实必要事实。没有自动写入或执行建议。

## Plan 文档校验

```bash
python3 .wopal/skills/dev-flow/scripts/verify-plan.py .wopal-space/plans/app/my-plan.md --require-review-fields
```

只读校验 `wopal-plan/v1` 格式、头部元数据唯一性、`Project ID` 与 `Source` 合法性、Task ID 唯一性与 Done 勾选语法，并拒绝模板/HTML 注释残留。`--require-review-fields` 检查新写 Plan 的 `Status` 和 `Verification` 齐全、唯一、合法且与保留详情相符，并校验可选 `Review`（存在时拒绝 `PENDING`/`SKIPPED`）；旧文档在默认扫描下继续兼容、不批量补填，脚本通过不代表有人批准或授权。CLI 查询不替代此检查。它不判断设计依据或 Task 质量；方案质量评审走 `df-proposal-review` 的 Plan 模式。Plan 与 Proposal 文档由 Agent 直接编辑，CLI 没有写操作。

Proposal 评审字段校验由 `df-proposal/SKILL.md` 所列的 `verify-proposals.py <root> --require-review-fields <从 cwd 解析的提案文件路径>` 负责。

## Issue 写入（原生 gh）

以显式 `--repo` 操作目标项目仓库，仓库身份先按 `issue-guide.zh-CN.md` 解析：

```bash
gh issue create --repo owner/repo --title "add skills remove command" --body-file - --label "type/feature"
gh issue edit 42 --repo owner/repo --add-label "type/bug"
gh issue close 42 --repo owner/repo --reason completed
gh issue delete 42 --repo owner/repo   # 仅创建错误且经用户明确授权
```

查询优先用 `wopal space issue list/view`；不要回退空间根仓库。

## Git 与工作树

- 公共 Git 纪律、禁区和停下条件见 `delivery.zh-CN.md`，不在此重复。
- 普通项目：默认隔离工作树，沿用 `git-worktrees` 与原生 Git；squash 为默认，保留历史、PR、主分支直改或已有工作树复用需用户明确选择。
- 本体：先读 `ontology-evolution` 的 `references/ontology-git.md`，用 `ontology-worktree.sh` 建隔离树，其他 Git 写入用原生 Git。
