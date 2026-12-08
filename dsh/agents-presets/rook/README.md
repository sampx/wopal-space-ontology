# rook — 黑门乌鸦（dsh preset 样例）

**角色参考**: `.wopal/agents/rook.md`；DSH 的 persona 声明在本目录的 `preset.patch.yml`。
**角色**: 独立评审和验证，不接实施或修复任务。
**位置在意图翻译表**: `AGENT-TOOL-MAP.review.md` 第 4.3 节

## 装了哪些工具（为什么）

| 工具组                                                 | 对应权限                                     | 说明                                                        |
| ------------------------------------------------------ | -------------------------------------------- | ----------------------------------------------------------- |
| 文件工具、shell、技能、todo | 文件和 shell 受宿主沙箱约束 | 读取证据、运行必要验证、按技能记录结果 |
| ❌ tool-ask-user                                       | question: deny                               | rook 不询问（审查发现的歧义写进报告 Requirement Questions） |
| ❌ delegation 组                                       | task: deny                                   | rook 不委派                                                 |

## 评审边界与权限

技能规定何时写回及可写的位置；宿主的文件和沙箱策略决定当前任务是否有写权限。环境只读时返回报告，明确说明未写入。不通过 preset 扩大默认权限。

## persona 与灵魂正文的关系

`preset.patch.yml` 的 persona 镜像 `.wopal/agents/rook.md` 正文，逐段保持一致。唯一允许的差异是工具名按 DSH 命名改写（如 `TodoWrite` → `todo_write`），因为两边的工具标识不同。修改任一侧后，必须用脚本比对全文，确认除工具名外零差异。

## 技能范围

rook 不单独声明技能目录，作为 wopal 子代理继承父组成的技能范围（随 wopal 的 `skill-filesystem`）。今后需要收紧 rook 可见技能时，再为本 preset 引入独立技能根或 toolFilter 收敛。

## 安装与运行

本目录是手工维护的真相源：`preset.patch.yml` 直接编辑，无生成脚本。安装、版本兼容、校验及回退步骤见 [bundle 说明](../README.md)。改完重装 bundle 并重启产品，在新会话验证。

rook **不声明 `skill-filesystem` 行**：空间技能由宿主层自动提供（扫 `<projectRoot>/.dsh/skills`，rank 100）。正因为不声明，它也拿不到编排者专属的那 4 个 Cordis 创作技能（只有 wopal 用 `customSkillDirs` 挂）。禁止在此写机器绝对路径。技能可见性不改变宿主权限。
