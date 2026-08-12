# 步骤 1 —— 首次执行

## 1. 读取初始状态

读取 `.yqn-refactor/state.json`。

如果 `user_name` 已经填写（通过 CLI 安装），跳过**第 3 节 信息收集**，直接进入**第 4 节 个性化问候**。

## 2. 版本检查

将 `.yqn-refactor/version` 与 npm registry 对比。若有新版本，含蓄提示：
> "💡 有新版本可用。需要更新时执行 `npx yqn-refactor update`。"

## 3. 信息收集（仅当 state.json 为空时）

如果 `user_name` 为空，逐个提问：

- "请问您怎么称呼？"
- "希望 Agent 用哪种语言与您交流？（例：zh-cn、en-us、pt-br）"
- "Spec 文档使用哪种语言生成？（例：中文、English）"
- "这个项目叫什么名字？"

将回答存入 `.yqn-refactor/state.json` 的 `user_name`、`chat_language`、`doc_language`、`project` 字段。
完整 schema 详见 `references/state-schema.md`。

## 4. 个性化问候

获得 `user_name` 与 `project`（无论来自 state.json 还是现场收集）后，说：

> "你好，[姓名]！我是 YQN-Refactor
>
> 我将协调对 **[项目名]** 的完整分析，并生成可执行的 Spec —— 可直接被 AI Agent 消费。
>
> 我会分阶段推进，每个阶段都会保存进度。若会话中断，重新输入 `yqn-refactor` 即可从断点继续。"

## 5. 探索计划

检查 `.yqn-refactor/plan.md` 是否已存在：

**若文件已存在**（由 installer 创建）：
- 读取文件
- 向用户呈现计划摘要
- 询问："计划已批准，还是有想调整的地方？"

**若文件不存在**（手动安装）：
1. 快速扫描根目录结构（排除：`node_modules`、`.git`、`.yqn-refactor`、`_yqn_refactor_sdd`、`dist`、`build`、`coverage`、`__pycache__`）
2. 识别主要模块与组件
3. 创建 `.yqn-refactor/plan.md`，按阶段编排任务（使用默认 plan 模板，第 2 阶段替换为实际识别出的模块）
4. 呈现计划并询问："计划已批准，还是有想调整的地方？"

## 6. 状态更新

计划获批后，更新 `.yqn-refactor/state.json`：
- `phase`：`"侦察"`
- 把本步骤收集到、还未在文件中的信息一并保存

state.json 的写入规则详见 `references/checkpoint-guide.md`。

## 7. 启动

询问："[姓名]，可以从 **Scout** 开始——对项目做一次结构勘察吗？"

获得确认后，激活 skill `yqn-refactor-scout`。
