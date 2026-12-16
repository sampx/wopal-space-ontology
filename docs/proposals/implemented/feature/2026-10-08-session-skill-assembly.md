# Session Skill 动态装配

Status: implemented

- **Class**: feature
- **Created**: 2026-10-08

## Problem

Agent 的默认 Skill 权限不能预先覆盖每种任务。把额外技能写进角色定义会扩大所有会话的默认权限；只在消息中告诉模型技能名称，又无法保证被限制的 Agent 通过原生权限检查。模型可见目录和实际授权若各自维护，还可能出现看得见但不能加载，或已授权却不知道存在的偏差。

本能力让主 Agent 在不改变角色基线的前提下，为主会话或受管子会话追加任务所需 Skill，并继续由引擎原生技能加载器读取正文和资源。

## Design Basis

- [本体能力设计](../../../DESIGN-capabilities.md)定义空间物化能力池、角色基线与 Session Skill Overlay；[wopal-plugin 设计](../../../DESIGN-wopal-plugin.md)定义持久状态、请求尾部展示、权限与恢复契约。
- [Ellamaka Runtime](../../../../../projects/ellamaka/docs/DESIGN-runtime.md)提供原生 Skill 发现、加载与逐次权限规则扩展；Skill 授权不改变原有执行权限。

## Decision

### Skill Pool 与会话授权

Ellamaka Skill discovery 是可用 Skill Pool 的事实来源；wopal-plugin 不复制注册表，也不重新扫描或解析 Skill 文件。Agent 的 `permission.skill` 保持角色基线；Session Skill Overlay 只记录任务额外激活的技能。

主 Agent 创建子会话时通过 `wopal_task.capabilities.skills` 指定初始技能，首个子会话请求之前完成校验与持久化；会话运行时使用 `wopal_skill_grant` 向当前会话或已知受管子会话追加技能。授权只增不减：初始与运行时选择合并、去重、排序，不支持通过此入口撤销角色基线或已有 grant。

所有名称先按当前 Skill Pool 验证，任一无效、目标未知或目标参数冲突时整次操作失败且不改变状态；重复 grant 幂等。同一 Session 的并发 grant 串行处理，避免覆盖。运行时 grant 控制面由主 Agent 持有，受派角色默认不能再次授予。

### 单一授权事实与按需加载

Skill Overlay 存于 Session metadata，SessionStore 和描述信息缓存均为可丢弃的派生数据。每次正常模型请求在保留历史之后追加临时 Skill 名称与描述，不注入 Skill 正文或资源路径，也不改 system prompt、既有历史或 tool schema；compaction 摘要窗口跳过该临时目录。

模型可见目录与原生 `skill(name)` 的精确加载权限读取同一个 Overlay。原生技能加载器负责正文、基目录和资源；额外 Skill 授权不隐式授予 Shell、文件读写、外部工具或沙箱权限。运行时权限规则只对命中的 Skill 追加本次求值的 allow，不写入持久 `session.permission`。

插件重启、Session 恢复或压缩后从 metadata 重建 Overlay。`loadedSkills` 仅记录成功加载过的技能正文，服务于现有恢复机制，不作为授权来源。目录描述读取失败时跳过本次临时目录；授权事实读取失败时不额外放行，保留原有权限判断。

## Design Decisions

- **共享授权事实**：模型可见目录与权限判断从同一 Overlay 读取，避免两份任务授权列表漂移。
- **追加而非重写基线**：任务需求可动态变化，角色默认权限仍由引擎原生配置管理；收回或精确替换不属于本能力。
- **原生按需加载**：动态展示只包含名称与描述，正文和资源仍由原生加载器提供，避免复制 Skill 注册表和加载器。

## Consequences

- 该能力只覆盖 Skill；Tool、MCP 与 Rule 的任务级动态装配不因此获得实现或授权。
- 描述查询失败时本轮模型可能看不到额外目录；授权读取失败时不会额外放行，需待对应依赖恢复后重试。
