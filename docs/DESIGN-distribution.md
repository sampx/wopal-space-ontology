# DESIGN — Distribution

> **Status**: Active
> **Updated**: 2026-12-10
> **Parent**: `./DESIGN.md`（ontology overall design: Module Architecture section）
> **Parent Architecture**: `../../docs/products/wopal-space/DESIGN.md`
> **Parent Product**: `../../docs/products/wopal-space/PRD.md`

---

## Overview and Scope

分发回答另一个问题：一份本体能力怎么从中央仓库走到某个空间并能被运行时加载。本体本身就是一个 Git 仓库：用户级 `local main` 是中央能力池，每个空间是 `space/<name>` 分支上的装配 worktree，按装配单稀疏检出。确定性的获取、初始化与同步由 Ellamaka 内 private `@wopal/wopalspace` 实现，Wopal CLI 与远程 onboarding 通过公开 `@wopal/ellamaka-sdk` 消费同一实现。

最重要的限制是：分发只负责把内容放到位，不替代 ellamaka 的运行时加载；本体也不实现全局业务服务或产品二进制安装器。

本文件拥有来源输入、物化契约、模板与运行时骨架衔接、space overlay 分层与运行时加载交接。装配字段与稀疏机制归 `./DESIGN-assembly.md`；能力形态归 `./DESIGN-capabilities.md`；进化与同步纪律归 `./DESIGN-evolution.md`。

## Distribution Model

ontology 分发模型：

```text
ontology source repo (upstream/main)
  -> local ontology clone (local main)          # 中央能力池，用户级唯一真相源
  -> space/<name> branch + sparse-checkout      # 空间装配 worktree，按装配单物化
  -> private `@wopal/wopalspace` materializes the Space assembly from templates
  -> ellamaka loads commands/agents/plugins/config at runtime
```

### Supported source inputs

1. 默认 canonical ontology source
2. 用户显式提供的 GitHub ontology URL
3. 已存在于本地 ontology directory 下的 ontology name

路径解析遵循"先复用本地已有 ontology，再按目标 source 补齐本地 repo"的原则。

canonical identity 是 `wopal-space-ontology`。同一个 identity 用于默认 local ontology directory、setup source metadata、初始化后的 `STRUCTURE.md` 记录，以及承载 CLI artifacts 的 public GitHub Release carrier。自定义 ontology URL 保持为显式 override。

## Materialization Contract

ontology 的安装形态是 Git 仓库 + 装配 worktree。

Ellamaka 共享本地服务实现以下步骤，Wopal CLI 与远程 onboarding 调用同一服务：

1. 解析目标 ontology source
2. 准备本地 ontology repo（clone/fork，物化 local main）
3. 读取 `assembly/archetypes/<type>.yaml` 装配单与其 `schema` 指向的骨架
4. 创建 `space/<space-name>` 分支
5. 在 `<space>/.wopal/` 建立装配 worktree（sparse-checkout 按装配单物化）

物化语义：

1. 默认使用 clone-based canonical source flow，`--fork` 是显式选择的替代模式
2. 每个 space 拥有独立的 `space/<name>` 分支与装配 worktree
3. `.wopal/` 是装配 worktree，不是复制目录，也不持有独立能力演化
4. 空间根仓库跟踪 `.wopal-space/space-meta.json` 中的身份和本空间装配选择，由实际准备/演进操作在变更时限定路径提交；本体 Git refs 提供同步进度

## Template and Runtime Skeleton Contract

ontology 通过 `assembly/schemas/` 下的类型骨架与 `assembly/templates/` 素材，为共享初始化服务提供声明输入。装配单的 `schema` 字段选择该类型所用骨架。

共享服务消费 ontology templates 时负责：

1. 创建 `<space>/AGENTS.md`
2. 创建 `<space>/.gitignore`
3. 创建 `.wopal-space/STRUCTURE.md`
4. 创建 `.wopal-space/REGULATIONS.md`
5. 创建 `.wopal-space/memory/USER.md`
6. 创建 `.wopal-space/memory/MEMORY.md`
7. 补齐骨架中声明的固定目录

契约：

1. ontology 声明装配单、骨架与模板，共享服务负责确定性 materialization。
2. rerun 时补齐缺失项，已有文件的用户内容保持不动。
3. `/init` 在初始化之后承接智能校准，与首次确定性 materialization 分工协作。

## User and Space Capability Source Contract

共享 setup 自动创建用户级 `agents/skills/rules/commands` 目录，但不把 ontology 的 agents/skills/rules/commands/plugins 整体 symlink/copy 到用户级目录。Ontology 内容通过对应空间的装配 worktree 分发；用户自己安装的全局能力保持独立。Runtime 仍可扫描 `$WOPAL_HOME/plugins` 等由其 owning 安装流程创建的全局来源，但 Setup 不因此自动创建或填充这些目录。

DSH preset 是声明式 bundle，源位于 ontology `dsh/agents-presets`（`@wopal/dsh-presets`），按目标产品的标准供应链快照安装到选定 profile；不依赖全局 `.agent-presets` 链接。

### DSH Bundles and Profile Boundary

本体仓库的 DSH 资产与宿主运行态 Profile 严格分层：

1. **本体能力资产**：`dsh/` 目录维护跨版本的声明式预设包（`dsh/agents-presets`，包名 `@wopal/dsh-presets`）与扩展插件包（`dsh/plugins/*`，如 `dsh-web-fetch-http-fakeip`、`hello-dsh-plugin`）。这些包把 `@deepseek-ai/*` 声明为兼容版本范围的 `peerDependencies`（如 `^0.2.0-rc.2`），不锁定单一预发布版本，也不在本体仓库维护 `dsh/profiles/` 基线目录。
2. **宿主 Profile 初始化**：`$WOPAL_HOME/dsh/home/profiles/<profile>/`（`web` 与 `ellamaka-tools`）的目录结构、初始 `package.json`、`cordis.patch.yml`、`pnpm-workspace.yaml` 与 `cordis.yml` 合成根锚点由 Ellamaka CorePreparation（`@wopal/ellamaka-cordis`）在产品启动准备阶段通过官方 `initProfile` 初始化与管理（详见 `../../projects/ellamaka/docs/DESIGN-dsh.md#dependency-closure-and-runtime-ownership`）。
3. **标准供应链安装**：当用户或空间启用本体提供的 DSH 预设或插件包时，通过目标产品标准的 DSH 插件供应链（以 `file:` 本地包快照方式）安装到对应 profile 中。禁止对 profiles 根目录或插件包进行跨目录软链接。

### Space Overlay

`<space>/.wopal/{agents,skills,commands,rules,plugins}` 是 space overlay 层。同名能力由 overlay 覆盖 base，ellamaka 按目录优先级顺序加载：

```text
$WOPAL_HOME/{agents,skills,commands,rules,plugins}  # base
-> <space>/.wopal/{agents,skills,commands,rules,plugins}  # overlay，优先级最高
```

技能另有外部生态目录（`~/.claude/skills`、`~/.agents/skills`）先于 base 被扫描，用户从社区安装的技能因此保持独立；同名时仍由后加载的空间层稳定覆盖。

空间 overlay 层由装配 worktree 物化（sparse-checkout 真实文件），空间内可写可进化。空间提交的共享内容经 `space sync` 汇入 local main；对类型默认能力的本地卸载只改变本空间挂载选择，不阻断共享内容上行。有效范围与本地状态契约见 `./DESIGN-assembly.md` 的 Assembly Facts and Ownership。

## Runtime Loading Handoff

ontology 被 materialize 后，ellamaka 在 wopal-space mode 下负责运行时加载：

1. `.wopal/config/settings.jsonc`
2. `.wopal/agents/*.md`
3. `.wopal/commands/*.md`
4. `.wopal/plugins/`
5. 其他声明式 ontology contents

运行时边界：

1. plugin 依赖由 ellamaka 在启动时按 path plugin 语义处理。
2. `~/.wopal/ellamaka/*` 全局运行目录由 ellamaka 管理。
3. global setup、ontology lifecycle 与 Space application workflow 由 private `@wopal/wopalspace` implementation 完成；Wopal CLI 只通过公开 `@wopal/ellamaka-sdk/local` 消费并负责终端命令与呈现。
4. `/init` 的结构维护与差异吸收由 ontology command 在运行时承接。

## Business Rules and Failure Boundaries

生效规则：

1. **local main 是唯一真相源**：共享能力不在空间里另存长期分叉版本。
2. **`.wopal/` 必须是装配 worktree**：不是复制目录，其内容由 sparse-checkout 物化，变更经 `space sync` 上行。
3. **用户级能力目录不承载本体内容**：setup 只创建目录，不把本体能力 symlink/copy 进去；本体内容只经空间装配分发。
4. **DSH 资产与宿主 Profile 分层**：本体只维护声明式预设与插件包，Profile 目录与依赖由 Ellamaka CorePreparation 初始化，禁止跨目录软链接。
5. **Space overlay 优先**：同名能力由空间层覆盖全局层，加载顺序保证空间内容最后生效。
6. **分发不替代运行时加载**：materialization 完成后加载由 ellamaka 负责。

失败与恢复：

| 失败 | 表现 | 恢复 |
| --- | --- | --- |
| ontology source 不可解析 | 初始化在准备阶段失败，不创建半成品空间 | 核对 `--ontology` 参数或本地 registry，修正后重跑 |
| 骨架或模板缺失 | 共享服务 fail fast，registry 与 active space 不变 | 在 `assembly/templates/` 补齐后重跑 |
| 装配 worktree 损坏 | rerun 可修复缺失 worktree 并重新挂接 | 重跑 `wopal space init` |
| Profile 依赖准备失败 | profile 未就绪，相关工具容器不接管 | 依据模块解析或激活诊断修正受影响配置 |
| 空间 overlay 与 base 同名 | 空间层覆盖全局层，不报错 | 如需全局版本，删除空间层同名能力 |

已知边界：

- 分发只覆盖内容交付与加载衔接，不包含二进制安装器、release asset 元数据与包管理器集成。
- 本体不实现全局业务服务；确定性业务归 private `@wopal/wopalspace`，CLI 只做命令投影与呈现。

## References

| Document                                  | Purpose                                                                    |
| ----------------------------------------- | -------------------------------------------------------------------------- |
| `../../projects/wopal-cli/docs/DESIGN.md` | CLI 对 WopalSpace shared application services 的命令投影与 runtime handoff |
| `../../projects/ellamaka/docs/DESIGN.md`  | ellamaka 的 wopal-space mode 与 runtime loading 设计                       |
