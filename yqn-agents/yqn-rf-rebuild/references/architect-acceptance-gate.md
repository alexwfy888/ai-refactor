# 第3步 架构落盘验收 gate（编排器执行，不手写正文）

> **用途**：`yqn-rf-rebuild` 在 `subagent yqn-agent-architect` 回报完成后、推进 `architecture-design-completed` 之前，由**编排器**按本清单机械验收。不合格 → 重派 architect（fresh 上下文，同一派发提示 + 附「上次不合格项」）；**禁止编排器自行补写/改写架构正文**。

## 一、派发前检查（pre-dispatch）

| # | 检查项 | 不合格处理 |
|---|---|---|
| P1 | `<sdd_path>/index.md` 可读 | **阻塞**：停止并请用户修正逆向产物路径或先跑 `yqn-rf-pipeline` |
| P2 | 当前 REQ 存在且已有 `00-product/prd.md`（`status: final` 或等价定稿） | **阻塞**：先完成第1步 PRD |
| P3 | 当前 REQ 已有 `01-ux/prototype.html`（或等价原型入口） | **阻塞**：先完成第2步原型 |
| P4 | code4all2 已安装：`skills/yqn-architecture-design/templates/architecture/` 可读 | **阻塞**：提示安装 yqn-code4all2 |
| P5 | `<sdd_path>/tables-global.md` 存在 | **警告**（不阻塞）：派发提示注明「缺全局表，允许聚合 `<sdd_path>/pages/**/tables.md`」，并要求 data-model 标注数据来源 |
| P6 | `<sdd_path>/dependencies-global.md` 存在 | **警告**（不阻塞）：派发提示注明「缺全局依赖，允许聚合各 apis 依赖段 + requirements」 |
| P7 | `<sdd_path>/enums-global.md` 存在 | **警告**（不阻塞）：派发提示注明「缺全局枚举，允许引用各 apis 枚举段」 |

P5–P7 为警告时，须在派发给 architect 的提示中**显式列出缺口与降级数据源**，并在 `.decision-log.md` 要求 architect 记录。

## 二、落盘后文件存在性（post-dispatch: files）

目标目录：`docs/requirements/<REQ>/02-architecture/`

| # | 必须存在 | 条件 |
|---|---|---|
| F1 | `architecture.md` | 始终 |
| F2 | `api-design.md` | 本 REQ 涉及后端接口（重建逆向页面几乎总是涉及；仅当 PRD 明确零后端接口且 architect 在 architecture/validation 写了 N/A 依据时可缺） |
| F3 | `data-model.md` | 涉及持久化读写时**必须**（重建复用现有表也要产「现有表引用 + 逐表字段」，几乎总是涉及）；**确无任何持久化**的纯前端 REQ 可缺，须在 architecture/validation 写不产 data-model 的 N/A 依据（与 code4all2 一致） |
| F4 | `ddl.md` | 涉及持久化时**必须**（`table_refactor=no` 时内容 N/A + 判断依据）；**确无任何持久化**的纯前端 REQ 可缺，N/A 依据写入 architecture/validation（与 code4all2 一致） |
| F5 | `ddl-release.md` | 仅 `table_refactor=yes` 且 ddl 非 N/A |
| F6 | `integration.md` | 涉及外部服务/RPC/OSS/Redis/Apollo/文件/MQ/JOB 等（重建几乎总是涉及） |
| F7 | `validation-report.md` | 始终 |
| F8 | `.decision-log.md` | 始终 |

任一必须项缺失 → **不合格**，重派 architect。

## 三、格式与内容合规（post-dispatch: format）

对照 code4all2 模板（`skills/yqn-architecture-design/templates/architecture/`）。以下为**机械检查**——编排器读文件搜关键字/表头，不替 architect 写正文。

### 3.1 `architecture.md`

| # | 必须包含 |
|---|---|
| A1 | 章节或表格：`基本信息`（含 REQ 编号） |
| A2 | `输入清单` 或等价「输入」表（PRD / 原型路径） |
| A3 | `模块边界` 或 `功能覆盖`（至少其一，且有表格） |
| A4 | `N/A 说明` 或 `风险与待确认`（JOB/MQ/缓存/搜索/文件/外部服务 是否涉及 + 判断依据） |

### 3.2 `api-design.md`（涉及接口时）

| # | 必须包含 | 禁止 |
|---|---|---|
| B1 | 表头含 `页面/入口` + `操作/触发点` 的映射表（「页面 / 操作入口 / 接口映射」） | — |
| B2 | 表头含 `接口总览` 或等价总览表，且含 `复杂度` 列 | — |
| B3 | 每个**真实接口**（总览表每一行）在本文内有独立契约章节，且含 `请求契约` + `响应契约` + `请求 JSON 示例` + `响应 JSON 示例`（简单接口按 `api-contract-template.md`；复杂接口按 `api-contract-complex-template.md`） | — |
| B4 | `api_refactor=no` 时：契约字段与 `<sdd_path>` 对应 `apis/*.md` 一致（编排器抽检 ≥3 个接口或 architect 回报的全量接口数，取较小值） | — |
| B5 | — | **禁止**以「契约文件」「见 `<sdd_path>/apis/...`」列或段落**替代** B3 的字段级契约展开 |
| B6 | — | **禁止**整篇 api-design 仅接口清单 + 外链，无任何 `### 请求契约` / `请求 JSON 示例` 章节 |

`api_refactor=yes` 时：B4 改为契约与 `02-architecture/api-design.md` 自洽且覆盖 PRD 功能；B5/B6 仍适用（契约必须在本文，不能外链 SDD）。

### 3.3 `data-model.md`（按 F3 需产时检查；纯前端 N/A 缺省则跳过本节，仅核 architecture/validation 有 N/A 依据）

| # | 必须包含 |
|---|---|
| C1 | Mermaid `erDiagram` 或模板要求的 ER 图 |
| C2 | `字段说明` 或逐表字段表（至少核心业务表，不可仅表名清单） |
| C3 | `table_refactor=no` 时：明确标注「现有库表，重建复用」+ N/A 或说明「无新建表」 |

### 3.4 `ddl.md`（按 F4 需产时检查；纯前端 N/A 缺省则跳过本节，仅核 architecture/validation 有 N/A 依据）

| # | 必须包含 |
|---|---|
| D1 | `table_refactor=no` → 首段或表格写明 N/A + 判断依据（存量重建、复用现有库表） |
| D2 | `table_refactor=yes` → 含可执行的 CREATE/ALTER SQL，非空占位 |

### 3.5 `integration.md`

| # | 必须包含 |
|---|---|
| E1 | 内部/外部服务调用清单（表格）或模板等价「集成结论 + 调用清单」 |
| E2 | JOB/MQ/缓存/搜索 是否涉及 + 判断依据（可写在标准表或 N/A 段） |

### 3.6 `validation-report.md`

| # | 必须包含 |
|---|---|
| V1 | `总体判定` 或 `Result:`（可进入任务拆解 / 需补充 / 阻塞） |
| V2 | 七维度评估标题至少出现 5 个：`输入与追溯性`、`架构决策`、`接口契约`、`数据模型`、`集成`（完整七维见 `assets/architecture-validation-checklist.md`） |
| V3 | `复杂度与研发评审建议` 或等价章节（简单/中等/复杂 + 是否建议研发评审） |
| V4 | `阻塞项` 与 `最终结论` 段 |

若 V2 仅自定义简化表格、无七维结构 → **不合格**。

### 3.7 `.decision-log.md`

| # | 必须包含 |
|---|---|
| L1 | 记录「重写设计范围」三维取值（`table_refactor` / `api_refactor` / `url_refactor`） |
| L2 | 记录 `<sdd_path>` 与功能基线来源 |

## 四、验收结论与重试

```
W1..W6 各波完成 → 各波 mini-gate
W6 完成 → 全量 §二 + §三
  → 全部通过？
       是 → 编排器用 update_changelog.py 推进 architecture-design-completed
            （W6 architect 已被指示不自行推进）
       否 → 定位最早缺失波（非整包重跑）→ 重派该波 subagent（fresh，附不合格项）
            → 该波重试 +1（上限 2 次/波）
            → 仍不合格 → blocked；不推进 completed；禁止编排器补写
```

单轮整包派发（接口≤8 且用户确认）失败时，仍按 §二–§四 全量 gate；不合格则**改走分波**重跑，不再整包重试。

## 五、编排器绝对禁止

- **禁止**在 architect 未落盘或验收不合格时，编排器自行创建/改写 `02-architecture/*.md`「补齐」。
- **禁止**因「逆向材料齐全」而跳过 api-design 契约展开——下游 `yqn-task` / `yqn-dev-orchestrator` 只读 REQ 包，不读 `<sdd_path>`。
- **禁止**在验收未通过时推进 `architecture-design-completed` 或向用户报告架构已交接。
