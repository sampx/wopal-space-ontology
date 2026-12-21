# Wopal Plugin 目标会话参数继承

Status: implemented

- **Class**: bug-fix
- **Created**: 2026-12-19
- **Review**: PASS — 2026-12-19
- **Verification**: PASS — 2026-12-21
- **Approved**: 2026-12-19 — 愚佛（Sam）
- **Authorized scope**: 本体 Native Wopal Plugin 已有会话通知、恢复、续接及两处压缩触发的参数传递、SDK 错误处理和既有异步启动清理、回归与设计规约同步；排除 Ellamaka 源码、Gateway、DSH、装配变更、新能力、版本协商及任务生命周期重构。
- **Delivery**: direct

## Problem

Native Wopal Plugin 向已有会话注入任务进度/完成、上下文健康及压缩恢复通知时，通过 promptAsync 新建消息。修复前插件从事件缓存取目标会话的 providerID/modelID 作为显式 model，却没有传 variant；已有子任务回复还显式传入创建任务时记录的 agent。事件缓存并非 Ellamaka 当前会话选择与已接受执行参数的权威来源。用户修改模型、Agent 或思考等级后，通知可能意外改变后续执行参数。

实际插件 sendNotification 的隔离探针以真实 handleMessageUpdated 写入 A/xhigh 事件，模拟 Server 选择已变为 B，再调用通知函数；捕获的请求仍为 model A、无 variant。这是证明旧缓存能够覆盖选择的受控反例，不是生产现场事件复现。Ellamaka 的独立 Session 探针也已证明省略 variant 时保存的 xhigh 未进入新消息。只补传 variant 不能修复旧模型/角色问题；只修 Server 不能识别插件显式指定 A 是否出自用户意图。

目标是使已有会话的纯通知、恢复与继续执行不意外改变目标 Agent、模型或思考等级，保持新建子任务的角色选择及现有通知行为。

## Design Basis

- [Ontology DESIGN](../../../DESIGN.md) 与 [Wopal Plugin DESIGN](../../../DESIGN-wopal-plugin.md)：插件拥有 Hook/Tool、通知内容与目标会话定位，Ellamaka 拥有会话执行参数；插件事件缓存用于监控及信息展示。
- [WopalSpace 产品架构](../../../../../docs/products/wopal-space/DESIGN.md)：保持 Native Runtime 与本体能力边界。
- [Ellamaka SDK 契约](../../../../../projects/ellamaka/docs/DESIGN-ellamaka-sdk.md)：沿用现有 PluginInput.client 的 path/body 包装、消息持久接受与异步执行接口。
- 上游依赖：[Ellamaka 提案](../../../../../projects/ellamaka/docs/proposals/) `2026-12-17-workbench-chat-reliability` 的会话模型与思考等级章节及其交付后的 [Native Runtime DESIGN](../../../../../projects/ellamaka/docs/DESIGN-runtime.md)、SDK 契约。上游定义 Server 缺省 agent/model/variant 解析与 summarize 模型成对可选契约，本提案消费而不重复实现。原插件 AGENTS.md 的 promptAsync Session Model Discipline 要求显式传 model，现已修正为目标会话继承契约。

## Decision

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

### 依赖与交付边界

本体变更仅作用于现有 Native wopal-plugin 能力，不新增能力、不改变 Assembly Intent 或 DSH 插件，不修改 Ellamaka 源码、Gateway、其他项目或产品模型配置。插件消费已独立交付的 Ellamaka Runtime/SDK 会话执行参数及压缩契约，不重复实现 Server 解析逻辑。模块 DESIGN 及 AGENTS.md / AGENTS.zh-CN.md 保持目标会话继承纪律，其他现有规则不变。

## Consequences

新版插件与旧 Runtime 混用不在支持范围内；依赖已落地的配套 Runtime/SDK，不为旧版本建立兼容层、版本检查、协商协议或回退路径。旧插件与新版 Runtime 的显式字段仍兼容，但不会消除旧插件自身的缓存覆盖缺陷。
