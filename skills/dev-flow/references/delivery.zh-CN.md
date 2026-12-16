# 公共交付 SOP

主控依次管授权、工作身份、实施验证、独立评审、用户验收、正式交付及记录。当前接入本体 Direct；普通项目及 Plan 不使用本入口。Flow Graph 只记录事实，不运行 Git、不替人批准、不改 Proposal。

## 接单与记录

1. 确认已通过独立方案评审、用户批准的 `Delivery: direct` Proposal、范围和真实目标分支。缺少所需技能时提示按空间规则装配，不跳门禁。启用前按真实 Git common dir 核对共享本体各空间入口，停止旧写入口；不同仓库可分别切换。验证空间根 `.gitignore` 覆盖 `.wopal-space/flow-graph.json` 与 `.wopal-space/flow-graph.json.*`，且两者都未跟踪。旧流程运行态保留，存量需续办时人工核对授权、refs 和证据，不双写、不迁移冻结档案。
2. 取 `wopal space df status --json` 的真实快照及 `revision`；`wopal space df create --input-json - --confirm --json` 登记 `pending`，输入含稳定、不复用的 UUID、`projectId`、标题、`workflowMode: "direct"`、`source`、`planIds: []`、`expectedRevision`（新 Graph 显式 `null`）。`source` 用 `kind: "proposal"` 和 `proposal:<projectId>:<basename-without-.md>` locator。本体用 `.wopal`，不虚构 Issue、Plan 或 Task。已存在节点先核对不可变身份、分支、基线与真实现场，勿当成新任务。
3. 在集成分支单独提交批准文件作为基线，然后准备工作区。确认身份后用 `wopal space df update --input-json - --confirm --json` 登记 `targetBranch`、真实 `worktree: {relativePath, branch, baseCommit}` 和 `status: "implementing"`。更新输入用最新 `expectedRevision` 及 `changes: [{op:"node.patch",id,patch}]`。Graph 的 `--confirm` 是明确写入请求，不是用户批准凭证。

## 验证、评审和验收

1. 用 `df-implement` 实施、同步已验证现状 DESIGN/GLOSSARY 与受影响规约，运行适用门禁。主控检查提交和完整基线证据，记录候选 `reviewCommit`，更新 `validating`。让独立 `df-implement-review` 核对同一候选；只有真实 PASS 才记 `reviewResult: {status:"passed"}`，然后请用户验收。只有用户实际确认才记 `userAcceptance: {status:"passed"}`，可用 `note` 指向真实证据。
2. 评审或验收失败如实记结论；返工回 `implementing` 并将 `reviewResult`、`userAcceptance` 同次置空。候选提交、目标分支、实施范围或工作身份变化使旧结论失效，清空并重新核对。若超出现有设计授权，先停止受影响工作，取得用户明确调整授权并按 `df-proposal` 维护原提案；需要独立目标就先走新的 Proposal 授权。
3. 验收后，完整批准范围由 `df-proposal` 和 `dev-doc-master` 完成纯文档收尾，部分交付保持 `approved` 并只记录已交付事实。正式合入或收尾落定前由主控按 `df-proposal` 生命周期逐项复核：`reviewCommit` 到收尾提交实际 diff、有效决定与来源追溯、适用文档及规约门禁。纯文档复核通过不重跑完整评审；实质变化停止并重新实施、评审、验收。

## 本体 Direct

- `ontology-evolution` 提供本体专业入口；先读其 `references/ontology-git.md`。目标取 `.wopal-space/STRUCTURE.md` 注册 `space/<name>` 分支。隔离为默认：从空间根调用 `ontology-worktree.sh`，Graph 记实际 `.worktrees/ontology-<slug>`、工作分支及真实原始基线。已有节点复用时使用该节点实际的 `baseCommit`，不把推进后的 HEAD 或 merge-base 当基线。
- 仅用户明确授权非隔离时，在注册 `.wopal` 和注册分支直接实施，记录 `relativePath: ".wopal"`、真实注册分支、实施前起始 `baseCommit`。不虚构隔离路径，`reviewCommit` 锚定实际工作提交，独立评审、验收与收尾复核全部照走。验收前产生的提交不自动授权同步、贡献或 push。
- 默认在隔离树验收；若实际需要临时 `.wopal` 视图，按本体 Git 指导扩宽/核对物化、释放占用、安全切换并及时回注册分支。隔离模式在源分支提交最终文档收尾，门禁和用户验收/合入授权齐备后才能本地合入注册分支。默认 squash，保留历史须明确授权；核对实际内容及物化，再记真实落地 SHA。非隔离模式不做虚构合并：验收与收尾复核后取注册分支的真实落地提交，同用 `delivery.outcome: "merged"`、`landedCommit`。同步与贡献各自授权，Clone 只保留本地成果，不向上游贡献或自动 push。

## 完成、移除与恢复

确认正式交付、实际装配物化以及必要文档收尾皆完成，再用原子 patch 写 `delivery` 与 `status: "done"`。只在核对真实完成后用 `wopal space df remove <id> --revision <rev> --reason completed --confirm --json` 移除已完成节点。用户明确放弃未完成节点用 `--reason abandoned`；仍有依赖就先由用户决定依赖或下游，不通过删记录暗中放行，不自动拒绝整项 Proposal、回滚或删除 Git 现场。只有用户明确放弃整项未交付 Proposal 才按 `df-proposal` 生命周期迁入 `rejected/`。

版本冲突、结果不明或写失败时先用 `status` 重读当前 Graph，核对真实 Git、文档、独立评审和用户决定，再补记录；若 Git 已合入，不重复合并。锁和失败现场不强占或手改。Graph 不提供 Git 事务，清理工作树/分支需单独核对独有内容和授权。
