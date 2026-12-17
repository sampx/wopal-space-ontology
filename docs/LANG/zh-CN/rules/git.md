---
trigger: model_decision
description: 在 WopalSpace 仓库执行 Git、分支、合并或提交操作时遵守此规则。
keywords:
  - 'git'
  - 'commit'
  - 'branch'
  - 'merge'
  - 'pull request'
  - 'pr'
---

# Git 工程规范

本文档定义 WopalSpace 仓库中 Git 操作的共享执行底线。只有任务实际涉及 Git、分支、合并或提交操作时才按需加载。

具体 owning workflow 的规则优先于本共享规则。当 `dev-flow`、`ontology-evolution` 或其他能力已经定义分支命名、提交归属、集成或发布时，应遵守对应 workflow，不在这里另造或强加第二套 Git 流程。

---

## Git 工作流

### 基本规则

- **显式指定目标仓库**：直接检查或手工执行 Git 操作时使用 `git -C <path>`。空间根目录本身是独立仓库，禁止依赖当前工作目录隐式操作嵌套项目。
- **尊重 workflow 的 Git 所有权**：当前 workflow 已经负责 commit、integration、PR 发布或 cleanup 时，使用其命令与门控，不用 raw Git 替代。
- **手工 mutation 前**：
  1. 检查 `git status`，保留无关工作；
  2. 检查 `git log --oneline -5`，报告意外的仅本地历史；
  3. 除非 owning workflow 与用户授权明确允许当前精确动作，不用 reset、stash、clean、force-push 或 branch deletion 重塑他人的现场。
- **手工 commit 前**：
  1. 检查 `git status` 与 `git diff --staged --name-only`，确认提交范围；
  2. 检查 `git log --oneline -5`；
  3. 确认 HEAD 附着在预期分支。
- **提交语言**：空间内所有仓库一律使用英文提交信息，包括空间根仓、`projects/*` 与 ontology worktree。Git 历史语言不随文档正文语言变化。
- **仓库归属**：改动在真正拥有它的仓库提交；不能借空间根仓暂存项目仓内容，也不能绕过负责 `.wopal` 能力变更的 workflow。

### 提交格式

`<type>(scope): <description> [#ref]`

- `type` 必选；`scope` 可选、小写、简洁。
- `description` 使用英文祈使短语，首字母小写、结尾无句号；最多 70 字符（附 Issue ref 时最多 60），首行总长最多 100 字符。
- 可选 body 用空行分隔，说明 what/why 而不是 how，每行最多 72 字符；破坏性变更以 `BREAKING CHANGE:` 开头。
- 保持原子提交：一个提交只承载一个完整主题，无关变化拆开，便于回滚与 bisect。

| Type | 用途 | 版本 | Type | 用途 | 版本 |
|------|------|------|------|------|------|
| `feat` | 新能力 | MINOR | `enhance` | 能力增强 | MINOR |
| `fix` | Bug 修复 | PATCH | `perf` | 性能优化 | — |
| `refactor` | 行为不变的重构 | — | `ci` | CI/CD | — |
| `docs` | 文档 | — | `build` | 构建系统 | — |
| `test` | 测试 | — | `revert` | 回滚 | — |
| `chore` | 工具/维护 | — | `style` | 仅格式 | — |

### 分支归属

- 不对 workflow 管理的分支强加统一的 `feature/*`、`bugfix/*`、`hotfix/*` 或 `refactor/*` 规范。
- `dev-flow` 自己定义交付工作树/分支与 Flow Node 工作身份；`ontology-evolution` 自己定义 ontology isolation 与 `contribute/<slug>` 贡献分支。
- 确实不属于任何 owning workflow 的手工仓库工作，才使用简短、有意义的分支名，并遵守该仓库自身规则。

### 分支合入主干用压缩合并

特性分支或 worktree 分支（包括委派给子 Agent 的分支）合入主分支或集成分支时，使用 `git merge --squash`（或所属 workflow 的等价入口），让主干只增加一条干净的交付提交。开发历史留在主干上是噪音：它会让反复修补、评审返工和被放弃的尝试永久留在主干，并且在把主干合并回分支时把图方向搞反。

保留分支自身提交是例外，且必须在合并前由用户明确选择，因为只有第三方可能依赖那些中间提交（打了 tag、作为 bisect 定位点或被引用的提交）。理由写进提交信息。dev-flow 交付 SOP 已默认 squash，保留历史必须由用户明确选择。

### 结构变更的手工合并验证

只有在合并不属于现成 workflow 管理、需要手工执行时，文件重命名、目录迁移、多文件合并/拆分等结构变更才按本节检查；“Git 无冲突”不能证明结果无损。

手工合并前：
1. 找到 merge base；
2. 列出目标分支新增提交；
3. 逐文件分类结构变化（1:1 rename 可自动合并但仍需验证；merge/split 必须显式移植）；
4. 上报分类，并按 owning process 所要求的用户决定门取得放行后再改写历史。

---

## 提交禁令

禁止提交凭证或临时/生成型工作区产物，例如 `.env`、私钥、`__pycache__/`、`node_modules/`、`.ruff_cache/`、IDE 本地配置；只有仓库明确声明的安全跟踪例外可以保留。
