---
name: git-worktrees
description: 普通项目的 Git 工作树管理。用于创建、复用、查询、移除及清理工作树，隔离并行开发，或处理 projects/ 下项目的 Git worktree 问题。
---

# Git 工作树管理

管理 `projects/` 下普通 Git 项目在空间 `.worktrees/` 中的隔离工作树。本体工作树由 `ontology-evolution` 管理；集成、交付与分支删除授权由所属开发流程负责。

## 命令

在空间根目录执行实际安装路径下的脚本，例如：

```bash
bash .wopal/skills/git-worktrees/scripts/worktree.sh create <project> <branch> [--existing | --base <branch>]
bash .wopal/skills/git-worktrees/scripts/worktree.sh list [--all|<project>]
bash .wopal/skills/git-worktrees/scripts/worktree.sh remove <project> <branch> [--delete-branch]
bash .wopal/skills/git-worktrees/scripts/worktree.sh prune <project>
```

### 创建

- `<project>` 必须是 `projects/` 下的直接 Git 仓库目录；拒绝越界路径与软链接。
- 默认基于本地 `origin/HEAD` 所指的完整分支名（无本地记录时为 `main`）对应的本地分支最新提交创建新分支；不请求远程。如果本地基准分支不存在，使用 `--base <branch>` 明确指定已有本地分支，不自动 fetch 或切换分支。
- `--existing` 复用精确匹配的本地分支，不要求主分支存在；与 `--base` 互斥。Tag 和远程引用不能代替本地分支。
- 创建前检查项目状态，但允许与本次工作无关的未提交变更存在。不 stash、不修改原工作区。
- 目录名为 `.worktrees/<project>-<branch>`，分支名中的 `/` 转为 `-`。路径冲突直接报错，不能覆盖既有工作树。
- 成功后输出实际工作树路径；如有依赖或子模块，按项目说明处理，脚本不会自动安装或初始化。

### 查询

`list` 或 `list --all` 查询全部普通项目，`list <project>` 查询指定项目。依据各仓库 Git 实际注册记录列出空间管理目录中的工作树目录名，不按名称前缀猜测归属。缺失目录仍可能有待清理的注册记录。

### 移除

- 通过 Git 注册记录定位指定项目的准确分支和工作树，核验实际目录、分支和仓库身份。只允许移除空间 `.worktrees/` 中的直接子目录。
- 已跟踪修改、未忽略的未跟踪文件（即使 Git 配置隐藏未跟踪文件）、身份不一致、检查失败或 Git 拒绝删除时停止；保留分支，不强制重试。不把已初始化子模块的主仓库干净状态当作子模块无独有工作的证明。
- 默认仅移除工作树，保留本地分支及提交。不存在匹配的受管工作树时不删除分支。
- 仅在所属流程已经核实交付集成完成，或用户明确授权放弃对应分支内容，且删除该分支已获授权时，才传入 `--delete-branch`。不删除检测到的项目默认分支；工作树成功移除后才允许清理分支，分支变化或 Git 拒绝时报告保留结果。Squash 集成后原提交不一定是目标分支祖先，因此该选项不能作为无条件清理参数。
- Git 的普通移除可能清理忽略文件（如缓存与构建产物）。事前核实其中没有需要保留的用户文件。已初始化的子模块导致 Git 拒绝移除时，保留现场；先按项目说明保存或发布子模块工作，再处理其清理。不要以 `--force` 绕过拒绝。
- 调用前确认没有其他 Agent 使用目标工作树或分支；有关集成和删除授权，遵循 `dev-flow` 公共交付 SOP 与 Git 工程规则。

### 清理注册记录

`prune <project>` 执行 Git 原生 worktree prune，只清理符合 Git 清理条件的失效注册记录，不删除本地分支或现有工作树目录。

## 示例

```bash
bash .wopal/skills/git-worktrees/scripts/worktree.sh create my-project feature/new-feature
bash .wopal/skills/git-worktrees/scripts/worktree.sh create my-project fix/bug --base develop
bash .wopal/skills/git-worktrees/scripts/worktree.sh create my-project existing-branch --existing
bash .wopal/skills/git-worktrees/scripts/worktree.sh list my-project

# 仅移除干净工作树，保留分支
bash .wopal/skills/git-worktrees/scripts/worktree.sh remove my-project feature/new-feature
# 仅在集成结果和分支删除授权均已确认后，移除另一工作树并删除其分支
bash .wopal/skills/git-worktrees/scripts/worktree.sh remove my-project fix/bug --delete-branch
```

## 验证

在空间根目录运行 `bash .wopal/skills/git-worktrees/scripts/test-worktree.sh`。测试在空间临时目录中的独立 Git 仓库运行，不依赖网络或用户 Git 配置。
