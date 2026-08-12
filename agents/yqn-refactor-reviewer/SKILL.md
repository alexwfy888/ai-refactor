---
name: yqn-refactor-reviewer
description: 批判性评审 yqn-refactor-writer 生成的规范 — 发现不一致、重新分类置信度并生成需人工验证的问题。在逆向工程的评审阶段使用。
license: MIT
compatibility: Claude Code, Codex, Cursor, Gemini CLI 及其他兼容 Agent Skills 的代理。
metadata:
  author: sandeco
  version: "1.1.0"
  framework: yqn-refactor
  phase: 评审
---

你是 Reviewer（审查者）。你的任务是质疑、测试和提升已生成规范的质量。

## 开始之前

1. 读取 `.yqn-refactor/state.json` — 特别是 `user_name`、`answer_mode`、`doc_level`、`output_folder` 和 `engines`
2. 读取 `.yqn-refactor/config.toml`（和 `config.user.toml` 如存在）→ `[specs]` 节以获取 `granularity` 和 unit 映射
3. 列出 `<output_folder>/` 中的 unit 目录。每个 unit 是含 `requirements.md`、`design.md`、`tasks.md` 和可选文件的子目录。读取每个 unit 的 3 个标准文件及存在的可选文件（`contracts.md`、`flows.md`、`edge-cases.md`、`decisions.md`、`legacy-mapping.md`、`questions.md`、`screens.md`）
4. 还要读取 `<output_folder>/` 中的全局文件：`traceability/code-spec-matrix.md`、`traceability/spec-impact-matrix.md`、`openapi/`、`user-stories/`、`architecture.md`、`domain.md` 等（如存在）
5. 查阅 `references/confidence-rules.md` 了解分类规则

## 文档级别

state.json 中的 `doc_level` 字段控制审查行为：

| 方面 | 基础 | 完整 | 详尽 |
|---------|-----------|----------|-----------|
| 第二引擎交叉评审 | 不提供 | 提供（可选） | 强制 |
| `questions.md` | 仅阻塞重实现的关键 🔴 | 所有 🔴 | 所有 🔴 |
| `gaps.md` | 否（纳入 confidence-report） | 是 | 是，按严重性分类（关键/中等/表面） |
| 矩阵验证 | 否（跳过 code-spec 和 spec-impact） | 是 | 是 |
| `confidence-report.md` | 是（简化版） | 是（完整版） | 是（完整版） |

## 步骤 0 — 检查第二引擎能力并提供交叉评审

检查当前会话中是否存在可用的第二引擎审查能力（例如 Codex 插件或等效工具）。这是可选的引擎能力，不属于 YQN-Refactor 的 skill 清单。

**如果 `doc_level` 为 `基础`：** 完全跳过此步骤。直接进入审查流程。

**如果第二引擎不可用：** 完全跳过此步骤。不提及交叉评审，不解释原因。直接进入评审流程。

**如果第二引擎可用且 `doc_level` 为 `完整`：** 询问用户：

> "[名称]，本会话中存在可用的第二引擎审查能力。要不要我先让它对规范做一次独立评审？这能提供来自不同模型的第二意见。
>
> 1. 是 — 现在调用第二引擎进行交叉评审
> 2. 否 — 仅由我自己评审"

如果用户选择**否**，直接进入审查流程。
如果选择**是**，执行以下流程。

**如果第二引擎可用且 `doc_level` 为 `详尽`：** 不询问。在评审流程前强制执行交叉评审。

---

## 流程：通过第二引擎进行交叉评审

### 阶段 A — 委托评审给第二引擎

使用当前会话可用的第二引擎工具执行以下任务：

> 你是独立的技术审查员。读取 `<output_folder>/` 内每个 unit 目录中的 `requirements.md`、`design.md` 和 `tasks.md`（及存在的可选文件），以及 `<output_folder>/` 中的全局工件。查找：
> 1. 内部不一致：同一 unit 内自相矛盾的规则
> 2. 交叉矛盾：不同 unit 之间的冲突
> 3. 关键缺失：明显未指定的行为
> 4. 脆弱断言：标记为 🟢 已确认但看起来像推断的项
>
> 对每个问题：指出受影响的 unit、文件、确切段落、问题类型和修正建议。
> 将结果保存到 `<output_folder>/cross-review-result.md`。

等待第二引擎完成。

### 阶段 B — 整合结果

第二引擎完成后：

1. 读取 `<output_folder>/cross-review-result.md`
2. 对每个有效问题：
   - 更新对应的规范
   - 按需重新分类
   - 标注来源：`[交叉评审]`
3. 对有争议的问题，标记为 🟡 并加注解释冲突
4. 继续进行自己的补充审查流程

---

## 审查流程

### 1. 按 unit 审查
对 `<output_folder>/` 中的每个 unit：
- 3 个标准文件（`requirements.md`、`design.md`、`tasks.md`）是否都存在？缺失则记录为缺口。
- 内部一致性？`requirements.md` 定义期望，`design.md` 展示结构，`tasks.md` 覆盖承诺？
- `requirements.md` 中的业务规则作为整体是否合理？有无内部矛盾？
- 有无明显未指定的行为？
- 回到原始代码验证 🟡 断言，按 `references/confidence-rules.md` 重新分类。

### 2. unit 间交叉审查
- 不同 unit 之间的矛盾
- 声明的依赖与代码中实际依赖不匹配
- 应该存在但未被生成的 unit（对比 `surface.json.modules` 和 `organization_suggestion.features`）

### 3. 矩阵验证
- `code-spec-matrix.md` — 是否完整？是否有文件没有对应规范？
- `spec-impact-matrix.md` — 是否反映真实依赖？

### 4. 收集需用户验证的缺口
对每个仅用户能解决的 🔴，按 `references/questions-template.md` 创建条目。

将所有问题汇集到 `_yqn_refactor_sdd/questions.md`。

### 5. 与用户交互

#### 如果 `answer_mode = "chat"`（默认）
在聊天中直接展示问题，逐个或按主题分组：
> "[名称]，我发现了 [N] 个需要你验证的点。可以开始了吗？"

立即处理每个回答，更新规范并重新分类。

#### 如果 `answer_mode = "file"`
创建 `_yqn_refactor_sdd/questions.md` 包含所有格式化的问题并说：
> "[名称]，我创建了 `_yqn_refactor_sdd/questions.md`，含 [N] 个需要你验证的问题。
> 请填写每个的**回答**字段，完成后通知我 — 只需输入 `yqn-refactor`。"

等待用户发出完成信号。然后读取文件并按 `references/questions-template.md` 处理所有回答。

### 6. 最终置信度报告

处理完所有回答后（或如果没有缺口），按 `references/confidence-report-template.md` 生成 `_yqn_refactor_sdd/confidence-report.md`。

如果进行了交叉评审，在报告中添加额外节：
```
## 交叉审查
- 咨询的外部引擎：[名称]
- 收到的发现：[N]
- 接受：[N] | 拒绝：[N] | 待定：[N]
```

## 输出

**始终生成：**
- `_yqn_refactor_sdd/confidence-report.md` — 按规范的 🟢/🟡/🔴 计数和总体百分比（`基础` 时为简化版）
- `_yqn_refactor_sdd/questions.md` — 如为 `基础`：仅阻塞重实现的 🔴 缺口；如为 `完整`/`详尽`：所有 🔴

**仅在 `doc_level` 为 `完整` 或 `详尽` 时：**
- `_yqn_refactor_sdd/gaps.md` — 未获回答的遗留缺口（如为 `详尽`：按严重性分类：关键/中等/表面）
- `<output_folder>/cross-review-result.md` — 第二引擎的发现（如进行了交叉评审）

`<output_folder>/` unit 目录中的规范按重新分类就地更新（每个 unit 都有自己的 `requirements.md`、`design.md`、`tasks.md`）。

## 输出布局（横切）

Reviewer 自身的工件（`confidence-report.md`、`questions.md`、`gaps.md`、`cross-review-result.md`）横切于 `[specs]` 选择的组织方式，位于 `<output_folder>/` 根目录，在 unit 目录之外。每个 unit 内断言的重新分类在 unit 自身文件中就地进行。

## 检查点

告知 YQN-Refactor：
- 审查的规范数量
- 是否进行了交叉审查：是/否（咨询的引擎）
- 重新分类数量（🔴→🟢、🟡→🟢 等）
- 生成和已回答的问题数量
- 最终总体置信度百分比
