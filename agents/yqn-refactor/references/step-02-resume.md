# 步骤 2 —— 会话恢复

## 0. 检查是否存在旧迁移状态

最开始，仅为解析 `output_folder`（默认 `_yqn_refactor_sdd`）而读取 `.yqn-refactor/state.json`。

检查 `<output_folder>/migration/.state.json` 是否存在。若不存在，跳过本节，前往第 1 节。当前 21 个 skill 不包含迁移团队；本节只用于避免忽略旧状态，不会恢复迁移流水线。

若存在，读取文件并对迁移状态进行分类：

| 条件 | 状态 |
|----------|--------|
| `pendingAgents.length > 0` 或 `currentAgent.agent` 非 `null` | 进行中 |
| `currentAgent.status == "awaiting_user_approval"` | Agent 内挂起待批 |
| `pendingAgents.length == 0`、`currentAgent.agent == null` 且 `<output_folder>/migration/handoff.md` 存在 | 已完成 |

若状态为 **已完成**，跳过本节（迁移已结束，无需追问）前往第 1 节。

若状态为 **进行中** 或 **Agent 内挂起待批**，在执行其他操作前先向用户提问：

> "[姓名]，我在 `<output_folder>/migration/` 发现一个 **旧的进行中迁移状态**。
>
> - 已完成：6 个 Agent 中的 <N> 个（<completedAgents 列表>）
> - 待执行：<pendingAgents 列表>
> - 当前状态：<currentAgent.agent 或 \"等待人工批准\">
>
> 当前安装不包含迁移团队，无法在本流程中恢复它。您希望如何继续：
>
> 1. **继续 YQN-Refactor 主流程**：继续 discovery，暂不处理迁移
> 2. **取消**：结束本次会话，不做任何变更
> 3. **其他**：自由描述
>
> 使用 engine 的交互式菜单机制；不支持菜单的 engine 让用户输入 1–3 或自由文本。"

等待回应，**不要**擅自决定。

- 若选 **1**：照常进入本步骤的第 1 节。
- 若选 **2**：直接结束，不做任何事。
- 若选 **3**（自由文本）：解读用户意图并给出最贴近的路径，不要凭空虚构流程。意图不明时，最多再追问一次后决定。

## 1. 读取状态

读取 `.yqn-refactor/state.json` 和 `.yqn-refactor/plan.md`。

## 2. 版本检查

将 `.yqn-refactor/version` 与 npm registry 对比。若有新版本，含蓄提示：
> "💡 有新版本可用。需要更新时执行 `npx yqn-refactor update`。"

## 3. 问候

说："[姓名]，欢迎回到 YQN-Refactor！🎼"

## 4. 进度摘要

呈现：
- ✅ 已完成阶段（state.json 的 `completed`）
- 🔄 当前阶段（`phase`）以及 `checkpoints` 中最后登记的任务
- ⏳ 后续阶段（`pending`）

示例：
> "当前进度：
> ✅ 侦察 已完成
> 🔄 深挖 进行中 —— 模块 `auth` 与 `orders` 已分析完毕，`payments` 与 `users` 待处理
> ⏳ 诠释、生成、评审"

## 5. 缺口回答模式

若 `answer_mode` 为 `"file"`：
> "提醒：缺口问题请在 `_yqn_refactor_sdd/questions.md` 中作答。完成后告诉我。"

若 `answer_mode` 为 `"chat"`（默认）：
> 正常推进 —— 我会在本聊天中向您提问。

## 6. 确认

仅询问："从断点继续吗？（输入 继续 表示继续）"

获得确认后，继续 `.yqn-refactor/plan.md` 中的下一项待执行任务。

**🚫 此刻不要建议 `/clear` + `/yqn-refactor`。** 用户刚刚恢复会话，再让其清理并重开是冗余的。两个步骤之间的暂停提示（详见 SKILL.md 的「阶段间预防性 Checkpoint」一节）只在某 Agent 在 *本会话内* 完成工作后才适用，绝不出现在恢复问候里。

state.json 的写入规则详见 `references/checkpoint-guide.md`。
