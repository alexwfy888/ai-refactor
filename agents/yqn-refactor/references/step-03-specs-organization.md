# 步骤 3 —— Spec 组织方式

本步骤在用户选定 `doc_level`（基础 / 完整 / 详尽）后、Archaeologist 被调用前立即执行。这是 YQN-Refactor 决定并持久化 Spec 生成结构的时刻。

## 1. 决定是否显示菜单

按以下顺序读取并按键合并（`config.user.toml` 完全优先）：

1. `.yqn-refactor/config.toml`，`[specs]` 节（YQN-Refactor 管理的 config）
2. `.yqn-refactor/config.user.toml`，`[specs]` 节（用户手动覆盖）

合并按键评估：`config.user.toml` 中存在的每一键覆盖 `config.toml` 中的对应键，缺失键继续来自 `config.toml`。

合并后，只要 `granularity` 已填写为以下合法值之一即视为 **已决策**：`module`、`use-case`、`endpoint`、`hybrid`、`feature`、`custom`。

- **若已决策：** 整段跳过，直接进入对 Archaeologist 的调用。
- **若未决策**（节缺失，或 `granularity` 为空）：呈现菜单（第 2 节）。

### 特殊场景，RF-18

如果 `granularity` 在 `config.toml` 中为空（或该节已被删除），**而** `config.user.toml` 的 `[specs]` 节存在任何已填键，请在显示菜单前提示用户。完全照此格式：

> "我检测到 `.yqn-refactor/config.toml` 没有 Spec 组织决策，但 `.yqn-refactor/config.user.toml` 在 `[specs]` 中存在用户覆盖项。该覆盖项在您本次选择之后仍会生效，可能覆盖您此刻所做的字段。
>
> `config.user.toml` 中当前的用户覆盖项：
> [列出键值]
>
> 仍要继续显示菜单吗？（y/N）"

须等待用户显式肯定后才进入菜单。空回答或否定即中止，不做任何持久化。

## 2. 呈现菜单

读取 `.yqn-refactor/context/surface.json` → `organization_suggestion`。用 `granularity` 字段预选建议项，用 `rationale` 字段展示原因。

若 `surface.json` 没有 `organization_suggestion`（Scout 未运行或失败），显示无默认值的菜单，请求用户手动选择，参见组织 Spec 的 EC-01。

按以下格式展示（语言遵循 state.json 的 `chat_language`，下面是 zh-cn 示例）：

```
该项目的 Spec 想怎么组织？

Scout 已对遗留系统做了分析，建议：[建议 granularity 的中文译名]。
理由：[organization_suggestion.rationale]

  [1] [marker] 按代码模块
  [2] [marker] 按用例
  [3] [marker] 按 endpoint / 契约
  [4] [marker] 混合（根目录按模块、用例嵌套）
  [5] [marker] 按 features（Scout 列出已发现的 feature）
  [6] [marker] 自定义

请选择（Enter 接受建议）：
```

其中 `[marker]` 在预选项上是 `*`（星号），其余是空格。预选项末尾追加 `(建议)`。

6 个选项到 `granularity` 取值的映射：

| 选项 | `granularity` |
|-------|---------------|
| 1 | `module` |
| 2 | `use-case` |
| 3 | `endpoint` |
| 4 | `hybrid` |
| 5 | `feature` |
| 6 | `custom` |

### 输入处理

- 直接 Enter：接受预选项。
- 数字 1–6：接受对应选项。
- 任何其他输入：重新询问，不持久化。
- Ctrl+C / ESC / 取消：中止执行且不持久化（EC-02）。

### 选项 6 —— 自定义

若用户选 6，触发以下提示：

> "请问第一级文件夹叫什么？逗号或换行分隔（至少 1 个）。"

接受输入后对每个名称做规范化（移除 OS 文件系统禁用字符、丢弃空白名）。若结果为空，重复提示（EC-07）。生成的名称写入 `custom_folders`。

## 3. 检测与磁盘上既有结构的冲突（RF-11）

在持久化决策之前，检查 `<output_folder>/`（state.json 中定义）下是否已存在 Spec 结构。

如果输出目录中的子目录对应一种不同于本次选择的粒度（如本次选 `endpoint` 但盘上是 `module` 风格的目录），呈现对比并请求确认：

> "我检测到 `<output_folder>/` 已存在结构为 **[旧结构]** 的 Spec。您现在选了 **[新结构]**，与之不同。
>
> 我将并行创建新结构，不动旧结构，已有 Spec 保留。
>
> 确认吗？（y/N）"

须等待显式肯定。拒绝即中止且不持久化。

检测是启发式且尽力而为：将顶层子目录名与 Scout 给出的模块（`module`）、URI/路由（`endpoint`）、feature（`feature`）等做对比。当启发式无法清晰判断时，**不**显示提示，避免误判。

## 4. 持久化决策（RNF-03，原子写入）

更新 `.yqn-refactor/config.toml` 的 `[specs]` 节：

```toml
[specs]
layout = "feature-folder"
granularity = "<用户选择>"
custom_folders = [<列表>]   # 仅当 granularity == "custom" 时填写，否则 []
scout_suggestion = "<surface.json 的 organization_suggestion.granularity>"
decided_at = "<ISO 8601 UTC 时间戳，例：2026-05-03T14:32:00Z>"
```

规则：

- **原子写入：** 写入同目录下临时文件（`config.toml.tmp`），再原子 rename 为 `config.toml`。写入失败不得让 `config.toml` 损坏。
- **scout_suggestion 不可变**（RF-14）：若 `[specs]` 已存在但 `granularity` 为空且 `scout_suggestion` 已填写，则保留 `scout_suggestion`。首次执行时复制 `surface.json` 中当前的 `organization_suggestion.granularity`。
- **非破坏性：** 保留所有未显式更新的键/节，不要触碰 `[project]`、`[user]`、`[output]`、`[agents]`、`[engines]`、`[analysis]` 等其他节。
- **不要触碰 `.yqn-refactor/config.user.toml`。** 该文件属于用户。
- **IO 失败**（磁盘满、权限不足，EC-06）：清晰报错；不创建 Spec 目录；不将选择视为已确认。下次执行用户可再试。

## 5. 继续流程

成功持久化后，按 `plan.md` 继续调用 Archaeologist。该决策对所有写 Spec 的 Agent 可见。

## 6. 手动重新触发（RF-17）

不存在专门的 CLI flag 来重配。用户通过手动从 `.yqn-refactor/config.toml` 删除 `[specs]` 节（或清空 `granularity`）触发菜单重显。下次执行时，本步骤检测到「未决策」状态便会重新运行。

## 文件夹的语言（RF-10）

YQN-Refactor 为 feature 文件夹采用的名称遵循 state.json 的 `doc_language`。本步骤不询问语言。中文安装下，文件夹名可使用中文、拼音或简短英文，但应在同一项目内保持一致。

## 推进前检查清单

- [ ] 读取 `config.toml` 的 `[specs]` 节并按键与 `config.user.toml` 合并
- [ ] 已决策即跳过
- [ ] 若 `config.user.toml` 有用户覆盖项而 `config.toml` 为空，显示 RF-18 提示
- [ ] 读取 `surface.json` 的 `organization_suggestion`
- [ ] 显示带建议预选的菜单
- [ ] 接受 Enter、数字 1–6 或取消
- [ ] 若选 6，收集 `custom_folders`
- [ ] 检测与磁盘上既有结构的冲突并请求确认
- [ ] 对 `config.toml` 原子写入
- [ ] 在含部分节的重运行中保留 `scout_suggestion`
- [ ] 推进到 Archaeologist
