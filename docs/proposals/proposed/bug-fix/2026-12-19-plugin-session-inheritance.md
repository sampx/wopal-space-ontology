# Wopal Plugin 目标会话参数继承

Status: proposed

- **Class**: bug-fix
- **Created**: 2026-12-19
- **Review**: PASS — 2026-12-19
- **Verification**: PENDING

## Problem

Native Wopal Plugin 向已有会话注入任务进度/完成、上下文健康及压缩恢复通知时，通过 promptAsync 新建消息。插件目前从事件缓存取目标会话的 providerID/modelID 作为显式 model，却没有传 variant；已有子任务回复还显式传入创建任务时记录的 agent。事件缓存并非 Ellamaka 当前会话选择与已接受执行参数的权威来源。用户修改模型、Agent 或思考等级后，通知可能意外改变后续执行参数。

实际插件 sendNotification 的隔离探针以真实 handleMessageUpdated 写入 A/xhigh 事件，模拟 Server 选择已变为 B，再调用通知函数；捕获的请求仍为 model A、无 variant。这是证明旧缓存能够覆盖选择的受控反例，不是生产现场事件复现。Ellamaka 的独立 Session 探针也已证明省略 variant 时保存的 xhigh 未进入新消息。只补传 variant 不能修复旧模型/角色问题；只修 Server 不能识别插件显式指定 A 是否出自用户意图。

目标是使已有会话的纯通知、恢复与继续执行不意外改变目标 Agent、模型或思考等级，保持新建子任务的角色选择及现有通知行为。

## Design Basis

- [Ontology DESIGN](../../../DESIGN.md) 与 [Wopal Plugin DESIGN](../../../DESIGN-wopal-plugin.md)：插件拥有 Hook/Tool、通知内容与目标会话定位，Ellamaka 拥有会话执行参数；插件事件缓存用于监控及信息展示。
- [WopalSpace 产品架构](../../../../../docs/products/wopal-space/DESIGN.md)：保持 Native Runtime 与本体能力边界。
- [Ellamaka SDK 契约](../../../../../projects/ellamaka/docs/DESIGN-ellamaka-sdk.md)：沿用现有 PluginInput.client 的 path/body 包装、消息持久接受与异步执行接口。
- 配套依赖：[Workbench 聊天可靠性与性能优化](../../../../../projects/ellamaka/docs/proposals/proposed/architecture/2026-12-17-workbench-chat-reliability.md) 的会话模型与思考等级章节。该提案定义 Server 缺省 agent/model/variant 的完整解析契约和 summarize 模型参数成对可选契约，本提案消费而不重复实现它。插件现有 AGENTS.md 的 promptAsync Session Model Discipline 要求显式传 model，本次将其修正为目标会话继承契约。

## Proposal

### 已有会话与新建会话

已有会话的通知、恢复和继续执行使用目标 sessionID 路由，promptAsync 的 body 只传原本需要的 parts、noReply 及其他非执行选择参数；不传 agent、model、variant。此处省略表示没有主动改变执行参数的意图，由 Ellamaka 在消息接受时依配套契约解析当前目标会话的 Agent、模型及思考等级。不得从发送方、任务创建时的 agent 或 SessionStore 的历史事件缓存拼出覆盖参数；不得额外查询后复制出一套继承逻辑。插件仍负责确定正确的父/子目标，不能因目标不可用转投另一会话。

| 调用场景 | 目标与参数 |
| --- | --- |
| Wopal Task 进度、完成、错误、卡住等状态通知 | 目标父会话，沿用原通知内容及 noReply 语义；省略三个执行选择字段 |
| 上下文健康提醒、主会话压缩恢复 | 目标当前会话，保留原去重与恢复标志；省略三个字段 |
| 子会话压缩完成通知、子任务问题转发 | 目标父会话；问题转发仍 noReply:true 和 synthetic；省略三个字段 |
| wopal_task_reply 普通恢复、interrupt 后纠正 | 目标已有子会话；省略三个字段，不重新指定创建时的 task.agent；保留并发槽、停止/恢复及问题 reply 分支 |
| 新建子任务的首次 promptAsync | 显式传入用户委派的 input.agent，保留现有工具限制；由 Server 解析该新 Agent 的独立配置，不继承主会话 |
| messages.transform / system transform 等在现有请求内追加内容的 Hook | 不新建消息或改写执行参数，维持原行为；不把这类注入与 promptAsync 混为一谈 |

请求形式示意（已有会话）：`client.session.promptAsync({ path: { id: targetSessionID }, body: { parts, noReply }, throwOnError: true })`。throwOnError 是既有 SDK 外层调用选项，不进入 HTTP body；插件最小客户端类型同步此选项，现有首次启动子任务的 promptAsync 同样使用 throwOnError:true，保持 task-launcher 的非阻塞启动：取得 Promise 后按现有路径登记 running 并返回，不等待 204 或生成结束；登记前同步抛错或返回非 Promise 时沿用启动失败路径，中止已创建的子会话、归还并发槽且不登记任务；登记后的 HTTP 拒绝和传输异常走现有异步 catch 清理路径，不把 error 对象误作接受。已登记任务的失败沿用状态检查、并发槽释放、分类与 abort，已结束或状态已变化的任务不重复清理；不新增任务状态或盲重试。204 是消息被接受而非执行完成，保持现有异步任务状态观察；非 2xx 或传输错误必须走现有通知失败/警告回滚/回复并发槽回滚路径，不把返回 error 的 SDK 结果当成成功。无既有幂等标识的通知不新增盲重试。实际 PluginClient + 生成客户端隔离探针确认省略字段在 wire 上仍缺失，204 成功，400 默认返回 error，显式 throwOnError:true 才抛出；无需新协议。promptAsync 的现有可选字段与传输形式不变；summarize 消费配套 Runtime 已有接口的可选模型契约，不新增 SDK 方法或插件配置。将纯续接调用中 getSessionModelOverride 的执行参数用途移除；模型事件缓存、子任务模型展示、token/context 统计仍沿用原有功能，若辅助函数无其他用途可删除。保留错误报告、目标失效与失败回滚，不增加模型失败时改用默认/其他模型的重试。正常任务创建仍保留明确角色，任务状态、通知节奏、权限和消息内容不因参数修正改变。

### 压缩触发

主会话的 deferred compact（idle-compact-handler）在收到 idle 后实际调用 summarize，子任务的立即压缩（context-manage-actions）在现有触发点调用 summarize；两处统一使用 `client.session.summarize({ path: { id: targetSessionID }, body: { auto: false }, throwOnError: true })`，显式 auto:false 保留既有默认值并确保生成 SDK 发送非空 JSON body，省略 providerID、modelID，由 Runtime 在实际接受压缩请求时解析目标会话 Agent、模型及档位。插件最小客户端类型与现有 SDK 兼容层同步成对可选模型及外层 throwOnError 选项，不从 SessionStore 缓存组装压缩模型、不事先查询并复制执行选择；压缩计划登记时的缓存模型不是实际执行承诺，状态展示如保留模型须标为最近观测信息而非本次压缩实际模型。保留主会话延迟到 idle、子任务立即触发、现有 auto 默认、压缩/恢复标记、通知文本语义及 compaction 永远启用的规则；HTTP 拒绝和传输异常进入原失败路径，清除本次失败的 in-progress 标志，不新增重试、压缩策略或恢复流程。

### 依赖与交付顺序

本体变更仅作用于现有 Native wopal-plugin 能力，不新增能力、不改变 Assembly Intent 或 DSH 插件，不修改 Ellamaka 源码、Gateway、其他项目或产品模型配置。

配套 Ellamaka 首先提供通过 T01–T03 局部验证的候选 Runtime；不等待 Ellamaka 整份提案归档，插件候选验证通过后再形成联合证据。旧插件与新 Runtime 的显式字段继续兼容，但旧缓存覆盖问题到两者配套交付才消除。

当前产品尚未正式发布，采用一次性配套交付：先验证 Ellamaka 的继承契约，再使用配套插件联合验证，两个候选版本一同切换。新版插件与旧 Runtime 的混用不在支持范围内，不为该组合建立兼容层或回退路径。不查询健康接口判断版本，不新增运行时版本门禁、能力标识、配置项或协商协议；本地源码及预发布候选版本均可参与配套验证，无须等待正式版本发布。保留现有装配方式和其他能力，不因版本检查拒绝任务或通知。

同步本模块 DESIGN 及 AGENTS.md / AGENTS.zh-CN.md 的长期参数纪律：向已有会话发送纯通知、恢复、继续消息时，路由目标 ID、由 Runtime 继承；显式新建任务角色或明确改变执行参数才使用对应参数。保持其他现有规则。

## Acceptance criteria

实施 Agent 复用插件既有测试及 mock SDK，独立评审 Agent 检查实际请求和状态；不新增测试框架。

| 编号 | 用例 | 通过条件 |
| --- | --- | --- |
| P01 通知模型缓存反例 | task-notifier 测试设置目标缓存 A、模拟 Server 选择 B，调用真实进度、完成及异常通知函数 | 请求只路由父 sessionID，不含 agent/model/variant；通知文本、状态、noReply 与原契约相同；修复前旧显式 model 断言失败 |
| P02 上下文通知与压缩触发 | 复用 idle-compact-handler、message-token-handler、context-manage-actions 现有测试，覆盖主会话 deferred summarize、子任务立即 summarize（缓存 A、Server 选择 B）、主会话恢复、子会话压缩通知、健康提醒成功/失败（包括 HTTP 400 返回 error、网络异常）和去重 | 两个 summarize 调用均只指定目标及 auto:false，省略 providerID/modelID，目标正确，不从缓存或额外查询填充，实际模型由配套 T03 验证；保留 deferred/立即触发及原有压缩、恢复、警告标志和失败回滚；promptAsync 不覆盖执行选择 |
| P03 子任务通信与创建 | 复用 question-relay、wopal-task-reply、task-launcher 测试，覆盖已有子会话普通/interrupt 回复、问题转发与处理、新建子任务首次请求 | 已有会话的续接省略 agent/model/variant；问题转发仍 noReply/synthetic；创建显式 input.agent 及工具限制保持；首次启动仍非阻塞（使用未决 Promise 证明先返回），HTTP 拒绝和传输失败进入现有 catch 并分类/释放槽，状态已变化时不重复清理；204 仅为接受，不提前标记任务完成 |
| P04 联合验证 | 先通过 Ellamaka 配套提案 T01–T03，使用实际局部验证通过的 Runtime 与插件候选版本；执行实际 Wopal Task 多步/通知/继续任务，检查普通消息快照及 Gateway 请求；受控 fixture 补充 A/xhigh 活动时改选 B/high、空闲通知、主会话 deferred 压缩、子任务立即压缩和恢复等分支 | 在途 A 不变，未接受新提交时续接 A；新提交 B 已接受或空闲选 B 时依配套规则得到 B；目标 Agent 不回退成默认或创建时旧角色。压缩触发采用实际目标快照而非旧缓存，实际支持的档位保持，不把专用摘要/标题请求当故障；两项目共享这份联合证据 |
| P05 模块回归及交付 | 按插件 AGENTS.md 的既有 typecheck:fix、typecheck、test:run、headless boot 及 rules 一致性门禁验证；检查中英规则及 DESIGN 同步 | 相关原测试通过，无新增启动错误；联合验证通过后才报告完整修复，缺失证据如实列出 |

真实模型只在必要时使用已确认免费本地路由的 spark-auto，包括可能的子任务、摘要和标题调用；不支持的档位由受控测试验证。未经确认的路由不得调用，禁止使用收费模型补齐。使用现有测试/开发入口及独立测试会话，不影响用户实际任务。用户只需最终体验，技术验证由 Agent 完成。

## Review

- **Verdict**: PASS
- **Scope**: 独立复审（对照 Native Wopal Plugin 源码、Ellamaka 源码 HEAD `c41c17d9c4`、配套 Ellamaka 提案及本轮已确认设计决策）。
- **Basis**: 上一轮 2 项 Blocker 与 2 项 Warning 已全部核实解决，跨项目契约完全对齐，未引入新的设计缺陷或功能退化风险：
  - 已移除 `GET /global/health` 版本门禁与 `P06`，与 Ellamaka 提案对齐一次性配套交付，消除本地开发阻断与版本号循环依赖。
  - 新增压缩触发契约，覆盖主会话 deferred compact（`idle-compact-handler`）与子任务立即压缩（`context-manage-actions`），统一以 `body: { auto: false }` 和 `throwOnError: true` 调用 `summarize` 并省略模型参数，消除过期事件缓存覆盖并补齐 P02/P04 验收。
  - 明确保持 `task-launcher` 现有非阻塞异步启动生命周期，通过 `throwOnError: true` 将 HTTP 拒绝接入既有异步 `.catch` 清理路径并补齐 P03 验证。
