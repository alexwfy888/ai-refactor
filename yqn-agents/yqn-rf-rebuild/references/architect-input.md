# 第3步 架构输入（派发 `subagent yqn-agent-architect`，按 `table_refactor` / `api_refactor` / `url_refactor`）

目标：按上游 `table_refactor` 决定数据库策略（`no` 复用现有库表 / `yes` 重新设计）、按 `api_refactor` / `url_refactor` 决定接口契约与 URL 策略（`no` 复用逆向契约/老 URL / `yes` 重设计），把逆向的**字段级接口契约 + 库表 + 依赖/中间件**转成 **code4all2 标准格式**的架构产物，交接给任务拆解。

> **路径基准**：下文 `_yqn_refactor_sdd/...`、`apis/`、`tables-global.md` 等逆向产物路径，均相对**逆向产物根 `<sdd_path>`（老项目，绝对路径，由编排器激活时确定）**，不是当前新项目目录；派发时替换成实际绝对路径。`docs/requirements/...` 才是当前新项目路径。

> **格式权威**：产出结构与章节以 code4all2 **`yqn-architecture-design`** skill 模板为准；生成前**必须先读取**下列模板（路径相对 code4all2 项目根 `{code4all2_root}`）：
>
> | 产物 | 模板路径 |
> |---|---|
> | `architecture.md` | `skills/yqn-architecture-design/templates/architecture/architecture-template.md` |
> | `api-design.md` | `skills/yqn-architecture-design/templates/architecture/api-design-template.md` |
> | 简单接口契约 | `skills/yqn-architecture-design/templates/architecture/api-contract-template.md` |
> | 复杂接口契约 | `skills/yqn-architecture-design/templates/architecture/api-contract-complex-template.md` |
> | `data-model.md` | `skills/yqn-architecture-design/templates/architecture/data-model-template.md` |
> | `ddl.md` | `skills/yqn-architecture-design/templates/architecture/ddl-template.md` |
> | `ddl-release.md` | `skills/yqn-architecture-design/templates/architecture/ddl-release-template.md` |
> | `integration.md` | `skills/yqn-architecture-design/templates/architecture/integration-template.md` |
> | `validation-report.md` | `skills/yqn-architecture-design/templates/architecture/validation-report-template.md` |
> | 验证评估标准 | `skills/yqn-architecture-design/assets/architecture-validation-checklist.md` |
>
> 落盘后由编排器按 `references/architect-acceptance-gate.md` 验收；**接口 >8 时必须**按 `references/architect-dispatch-waves.md` **串行分波**派发 subagent，禁止单轮一次写完。

## 派发前（编排器）

按 `references/architect-acceptance-gate.md` §一 执行 P1–P7；警告项写入下方派发提示的「输入缺口」段。

## 派发提示固定结构

```text
任务：基于本 REQ 的 PRD + 原型 + 逆向重构产物，按 yqn-architecture-design 模板产出完整架构包。数据库策略：<table_refactor=no 填「数据库不重构，复用现有库表」/ =yes 填「数据库重构，按下方重新设计库表」>。

【格式硬约束 — 必须遵守，落盘验收会机械检查】
1. 生成每个文件前，先读取 {code4all2_root}/skills/yqn-architecture-design/templates/architecture/ 下对应模板，按章节/表头产出，删除占位符与示例行。
2. api-design.md 必须自包含字段级契约：含「页面 / 操作入口 / 接口映射」表 +「接口总览」表 + 每个真实接口的独立契约章节（请求契约/响应契约/JSON 示例/错误语义）。
3. api_refactor=no 时：从 <sdd_path> 的 apis/*.md **逐字段展开写入 api-design.md 正文**；禁止用「契约文件=<sdd_path>/...」列或外链替代契约章节。
4. validation-report.md 必须按 architecture-validation-checklist.md 写七维度评估 +「复杂度与研发评审建议」+ 阻塞项/最终结论；禁止自定义简化验收表自判通过。
5. 必须创建 02-architecture/.decision-log.md，记录三维开关与 <sdd_path>。
6. 全部输出写入 docs/requirements/<REQ>/02-architecture/，禁止写到其它目录。

事实源（读入用；契约须展开到 api-design 正文，不单列外链）：
- PRD: docs/requirements/<REQ>/00-product/prd.md
- 原型: docs/requirements/<REQ>/01-ux/prototype.html
- 字段级接口契约（读入后展开）: <sdd_path>/apis/**/*.md + <sdd_path>/pages/**/apis/*.md
- 按钮→接口映射: 各单元 <sdd_path>/pages/**/requirements.md
- 现有库表 + 关系: <sdd_path>/tables-global.md（缺失则聚合 <sdd_path>/pages/**/tables.md，并在 data-model 标注数据来源）
- 第三方/RPC 依赖 + Maven 坐标: <sdd_path>/dependencies-global.md（缺失则聚合各 apis 依赖段）
- 枚举/静态变量: <sdd_path>/enums-global.md（缺失则引用各 apis 枚举段）

输入缺口（编排器按 P5–P7 填写，无则写「无」）：
- <例：tables-global.md 缺失，data-model 数据源 = pages/**/tables.md 聚合>

重写设计范围（写入 .decision-log.md）：
- table_refactor=<no|yes>  api_refactor=<no|yes>  url_refactor=<no|yes>
- 功能基线 = <sdd_path>

数据库策略（按 table_refactor 二选一，派发时只保留适用的一段）：
【table_refactor=no（默认，复用现有库表）—— 硬约束，压制默认产 DDL】
- 不产新 DDL：ddl.md 标 N/A，判断依据「存量系统重建，复用现有库表，无新增/变更持久化结构」；不创建 ddl-release.md。
- data-model.md 按 data-model-template.md：引用现有表/字段/关系（含 ER 图 + **逐表字段说明**），明确标「现有库表，重建复用」；不重设计、不改字段。
- 若确有不可回避的表结构变更，停下回报用户，不要擅自加 DDL（由用户决定是否把 table_refactor 放开为 yes）。
【table_refactor=yes（重新设计库表）—— 放开正常数据库设计】
- 以 tables-global.md（或 pages/**/tables.md 聚合）为输入与对照，按模板重新设计：产 data-model.md、ddl.md、ddl-release.md。
- 新模型须覆盖旧表承载的全部字段与关系；字段取舍/重命名/拆合要可追溯到逆向表文档，并在 .decision-log.md 记录理由。
- 旧表数据迁移不在本流程范围；需要迁移方案时记为开放问题交后续。

接口设计（按 api_refactor / url_refactor，派发时只保留适用分支）：
【api_refactor=no（默认，复用逆向契约）】
- **展开而非外链**：api-design.md 的映射表、总览表、每个接口的字段级请求/响应/JSON 示例，必须从 requirements.md 按钮→接口映射 + apis/<接口>.md 搬运/转换到 **api-design.md 正文**。
- 不凭空新造接口、不改字段/契约；复杂度判定、契约展开、JSON 示例按 api-contract-template.md / api-contract-complex-template.md 执行。
【api_refactor=yes（接口重设计，放开）】
- 按 PRD + 原型 + 模板自由重新设计接口契约；逆向 apis/ 降为功能与字段参考，不强制 1:1 追溯。
- 底线：新接口须覆盖旧系统对应功能；契约章节仍须在 api-design.md 内自包含（禁止外链 SDD）。
【接口 URL（按 url_refactor，对上面两种分支都适用）】
- url_refactor=no（默认）：接口 URL 沿用老系统路径（/api/<appId>/...）。
- url_refactor=yes：放开按新规范自由重排接口路径，新旧 URL 映射写入 api-design.md。
【外部接口（恒定，不受上面影响）】
- 外部接口（逆向标 external）按外部依赖处理；契约仍须在 api-design.md 或 integration.md 中可实施地描述（入参/出参/地址），不可仅写「见 SDD」。

集成方案：
- 按 integration-template.md：dependencies-global（或 apis 聚合）+ 各接口中间件段 → integration.md；不涉及的能力写 N/A + 判断依据。

输出（全部落 docs/requirements/<REQ>/02-architecture/）：
- architecture.md / api-design.md / integration.md / data-model.md / ddl.md / validation-report.md / .decision-log.md
- table_refactor=yes 且 ddl 非 N/A 时额外 ddl-release.md
- 完成后自按 architecture-validation-checklist.md 自检，validation-report 结论须诚实反映缺口（不可在无字段级契约时判「可进入任务拆解」）
```

## 映射（逆向 → 架构）

| 架构产物 | 逆向来源 | 落盘要求 |
|---|---|---|
| `api-design.md` 页面/操作/接口映射表 | `requirements.md`「按钮→接口映射」 | 按 api-design-template 表头 |
| `api-design.md` 接口总览 + **正文内**字段级契约 | `apis/<接口>.md` | `api_refactor=no` **展开复用**；`yes` **重设计但仍写在本文** |
| `data-model.md` | `tables-global.md` 或 `pages/**/tables.md` | 按 data-model-template；`no` 只引用 + 逐表字段 |
| `integration.md` | `dependencies-global.md` + 各 apis 中间件段 | 按 integration-template |
| 枚举/常量 | `enums-global.md` 或各 apis 枚举段 | 写入契约或 data-model 枚举段 |
| 复杂接口链路/事务/一致性 | `apis/<接口>.md` | 复杂接口用 api-contract-complex-template |

## 注意

- **`api_refactor=no` ≠ 外链索引**：含义是把逆向契约**展开进 api-design.md**，使 `yqn-task` / 开发 subagent **只读 REQ 包即可实现**。
- 数据库策略以 `table_refactor` 为准：默认 `no` 须压制 architect 默认产 DDL；`yes` 则放开正常 DDL/data-model。
- 接口/URL 策略以 `api_refactor` / `url_refactor` 为准；默认 `no` 不得自行重设计接口或改 URL。
- 逆向 🟡 推断 / data-unavailable：标待确认风险，不得伪装为已验证契约。
- 编排器验收见 `references/architect-acceptance-gate.md`；验收失败重派 architect，**编排器不得补写架构正文**。
