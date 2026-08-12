# 第3步 架构串行分波派发（`subagent yqn-agent-architect`）

> **为何分波**：重建 REQ 常含 15–30+ 个逆向 `apis/*.md`，单次 architect 须展开映射表 + 总览 + 全部字段级契约 + data-model + integration + validation——**上下文与输出量易撑爆**，表现为落盘失败、只写清单外链、或 validation 自判通过但缺契约。所以架构阶段改为**编排器逐波串行派发子 agent**（一次只跑一个 subagent，做完一波、mini-gate 通过后再派下一波），每波只产一类产物或一批接口契约。

> **纯串行，不并行**：与 `yqn-rf-pipeline` 第2/3步的并行 fan-out（并发≤2）**不同**，架构分波**不并行**——多波写同一 `02-architecture/`（尤其 `api-design.md` 反复追加契约），并行会写冲突。**并发恒为 1**，W4 多批也逐批串行。

> **波次顺序遵循 code4all2 官方顺序**（`yqn-architecture-design` SKILL 第 2–8 节）：`architecture → data-model → ddl → api-design → integration → validation`。**data-model/ddl 必须早于 api-design**——接口契约字段要与数据模型/DDL 对齐（`table_refactor=yes` 时尤其关键，`no` 时也保持同序以免漂移）。

## 何时分波

| 条件 | 策略 |
|---|---|
| 逆向接口数 **> 8**（读 `<sdd_path>/index.md` 接口总览或编排器 glob 数 `apis/**/*.md` + `pages/**/apis/*.md`） | **强制分波**（下表 W0–W6） |
| 接口数 **≤ 8** | 可选单轮派发（`architect-input.md` 整包）或仍走分波（更稳） |
| 上一波 subagent **卡住/未落盘** | 仅重跑**该波**（fresh 上下文），不重跑已完成波 |

**并发 = 1**（串行）：多波写同一 `02-architecture/`，尤其 `api-design.md` 追加契约，**禁止并行**。

## 分波一览

```
W0 派发前检查（编排器，非 subagent）
  ↓
W1 arch-context  (能力 ARCH)     → architecture.md + .decision-log.md  ← 本波推进 architecture-design-started
  ↓ mini-gate 通过 → 串行派下一波（一次只跑一个 subagent）
W2 data          (能力 DATA+DDL) → data-model.md + ddl.md (+ table_refactor=yes 时 ddl-release.md)
  ↓ mini-gate 通过
W3 api-overview  (能力 API)      → api-design.md（仅映射表 + 接口总览 + 设计约定；无单接口契约）
  ↓ mini-gate 通过
W4 api-contracts (能力 API)      → 按批追加 api-design.md 契约章节（每批 ≤6 个接口，复杂接口每批 ≤3）
  ↺ W4 多批逐批串行（做完一批再下一批，直到全部接口覆盖）
  ↓ mini-gate 通过
W5 integration   (能力 INT)      → integration.md
  ↓ mini-gate 通过
W6 validate      (能力 VALIDATE) → validation-report.md（读齐 W1–W5 后七维评估；**不自行推进 completed**）
  ↓
落盘验收 gate（architect-acceptance-gate.md §二–§四，全量）
  ↓ 通过
编排器用 update_changelog.py 推进 architecture-design-completed
```

> **括注的「能力」对齐 `yqn-agent-architect` 能力菜单**（ARCH/DATA/DDL/API/INT/VALIDATE）；每波派发提示用自然语言点名「只产 X 文件」，并标注对应能力，避免 architect 误起全量流程。

## changelog 纪律（关键）

- **`architecture-design-started`**：`yqn-architecture-design` 在初始化时会自动用脚本推进。**仅 W1** 允许触发；W2–W6 派发提示须注明「架构已 started，不重复推进 started」（脚本幂等也按此口径，避免 changelog 冗余条目）。
- **`architecture-design-completed`**：W6 architect **不得自行推进**（默认它验证通过会跑脚本，必须在 W6 提示里显式关闭）。完成态由**编排器在全量 acceptance-gate 通过后**用 `{code4all2_root}/.yqn-code4all/scripts/update_changelog.py --status architecture-design-completed` 推进——这是「编排器用脚本」，不违反「不手工编辑 changelog」。

## 编排器：W0 接口分批

1. 从 `<sdd_path>/index.md` 或 glob 收集全部接口清单（dedupe by method+URL）。
2. 每条带：`slug`（文件名 stem）、`doc_path`（`<sdd_path>` 下绝对路径）、`owner`、`scope`、`complexity_hint`（读 apis 文首中间件/多表/链路信号；无则默认简单）。
3. **分批规则**：
   - 简单接口：每批 **≤6** 个；
   - 含「复杂」信号（多表/事务/MQ/外部 RPC/导入导出大链路）：该接口单独一批或与同页强相关接口合批且 **≤3** 个/批。
4. 写入编排器内存 `arch_waves.api_batches[][]`（不落盘 state 亦可，断点恢复时重新 glob + 读已有 `api-design.md` 已完成的接口锚点）。

**断点恢复**：读 `api-design.md` 已有 `## <接口名> 接口契约` 或总览表「详细契约」锚点，跳过已完成接口，只派剩余批。

## 各波派发提示（追加到 `architect-input.md` 公共头）

每波提示**必须**含：`<REQ>`、`<sdd_path>`、三维开关、`{code4all2_root}` 模板路径、格式硬约束（禁止外链 SDD 代替契约）。

### W1 `arch-context`（能力 ARCH）

```text
模式：arch-context（只产架构上下文，不产 data-model / ddl / api-design / integration / validation）

任务：读取 PRD + 原型 + <sdd_path>/index.md，按 architecture-template.md 产出：
- docs/requirements/<REQ>/02-architecture/architecture.md（完整）
- docs/requirements/<REQ>/02-architecture/.decision-log.md（三维开关 + <sdd_path> + 功能基线）

允许：本波按 yqn-architecture-design 初始化流程推进 architecture-design-started（仅本波）。
不要创建 data-model.md / ddl.md / api-design.md / integration.md / validation-report.md。
table_refactor / api_refactor / url_refactor 策略见 architect-input.md，在 architecture 与 decision-log 中体现约束。
```

**波末 mini-gate**：A1–A4（acceptance-gate §3.1）+ L1–L2。

### W2 `data`（能力 DATA + DDL）

```text
模式：data（只产数据模型与 DDL，先于接口设计）

前置：02-architecture/architecture.md 已存在。架构已 started，不重复推进 started。

任务：按 data-model-template.md + ddl-template.md：
- data-model.md（table_refactor=no → 现有库表引用 + 逐表字段 + ER 图，标「现有库表，重建复用」；yes → 据逆向表重设计实体/关系/约束 + ER）
- ddl.md（no → N/A + 判断依据「存量重建、复用现有库表」；yes → CREATE/ALTER SQL）
- table_refactor=yes 且 ddl 非 N/A → ddl-release.md

数据源：<sdd_path>/tables-global.md（缺失则聚合 <sdd_path>/pages/**/tables.md，并标注数据来源）。
不要写 api-design / integration / validation-report。
```

**波末 mini-gate**：C1–C3 + D1/D2。

### W3 `api-overview`（能力 API，只产骨架）

```text
模式：api-overview（只产 api-design 骨架，不写单接口契约章节）

前置：architecture.md + data-model.md + ddl.md 已存在（接口字段须与数据模型/DDL 对齐）。架构已 started，不重复推进 started。

任务：按 api-design-template.md 创建 api-design.md 的：
- 设计约定
- 「页面 / 操作入口 / 接口映射」表（来源 <sdd_path>/pages/**/requirements.md）
- 「不需要接口的页面操作」（如有）
- 「接口总览」表（全部接口一行，复杂度/复杂度依据/详细章节锚点预填，契约章节由 W4 追加）

禁止在本波写 ### 请求契约 / JSON 示例（留给 W4）。
api_refactor=no：URL/method/接口名与逆向一致；url_refactor 策略见 decision-log。
若确认本 REQ 不需要任何后端接口：不产 api-design.md，改在 architecture/validation 写 N/A + ≥2 条依据（并回报编排器，跳过 W4）。
```

**波末 mini-gate**：B1 + B2；B3 **暂不查**（尚未写契约）。

### W4 `api-contracts` + `batch`（能力 API，增量追加）

```text
模式：api-contracts（只追加本批接口契约，不改映射表/总览表结构，不删改已写契约）

前置：02-architecture/api-design.md 已有映射表与总览表。
**先读取已有 api-design.md 的映射表 + 接口总览 + 已写接口锚点清单**（用于定位追加位置、保持总览一致即可；**不必逐字精读已写契约正文**，省上下文），仅在文末追加本批、**保留所有已写章节不动**；data-model.md / ddl.md 已存在，契约字段须与之一致。

本批接口（逐条读 <sdd_path> 下 doc_path 展开，禁止外链）：
1. <接口名> — <doc_path> — 复杂度：<简单|复杂>
2. ...

任务：
- 在 api-design.md 末尾追加本批每个接口的完整契约章节，并使总览表「详细章节」锚点指向它。
- api_refactor=no：字段级请求/响应/枚举/固定参数与逆向 apis/*.md 一致。
- 简单 → api-contract-template.md；复杂 → api-contract-complex-template.md。
- 只改 api-design.md；不要动 architecture / data-model / ddl / integration；不要重写或删除已有接口契约。

回报：本批已追加的接口名列表。
```

**波末 mini-gate**：对本批每个接口检查存在 `请求契约` + `请求 JSON 示例` + `响应 JSON 示例`（B3 子集），且**已完成批的接口契约未被破坏**。失败只重派**本批** W4。

### W5 `integration`（能力 INT）

```text
模式：integration（只产集成方案）

前置：api-design.md 契约已基本齐全（W4 完成）。架构已 started，不重复推进 started。

任务：按 integration-template.md 产出 integration.md（dependencies-global 或 apis 聚合 + 各接口中间件段 + JOB/MQ/缓存/搜索 是否涉及 + 判断依据）。
涉及枚举/RPC/文件能力时按 architect.toml 要求加载 backend-integrations / backend-utils。
不要写 validation-report。
```

**波末 mini-gate**：E1 + E2。

### W6 `validate`（能力 VALIDATE）

```text
模式：validate（只产架构验证报告）

前置：02-architecture/ 下 architecture、data-model、ddl、api-design、integration、.decision-log 均已存在。架构已 started，不重复推进 started。

任务：读取 architecture-validation-checklist.md，产出 validation-report.md：
- 七维度强/充分/薄弱/破损 + 发现项
- 复杂度与研发评审建议（简单/中等/复杂 + 是否建议研发评审）
- 阻塞项 / 非阻塞待确认 / 最终结论

诚实反映缺口；若 api-design 仍有总览行无对应契约章节，判「接口契约可实现性=破损」，Result=需补充后再评审。
**重要**：本波**不要**运行 update_changelog.py 推进 architecture-design-completed——完成态由编排器在全量 acceptance-gate 通过后推进。
```

**波末 mini-gate**：V1–V4；随后跑 **全量** acceptance-gate §二–§四；全量通过后由**编排器**推进 `architecture-design-completed`。

## 重试与 blocked

- 单波失败/卡住：重派**该波** subagent（fresh），上限 2 次/波；不影响已完成波产物。
- W4 某批失败：不 rollback 已追加契约，只重跑失败批。
- 全量 gate 仍不合格：从 gate 报告指出的**最早缺失波**重跑（例如缺契约 → 补 W4 批；data-model 缺字段 → 重跑 W2；validation 虚假通过 → 重跑 W6）。
- 仍 blocked → 回报用户；**禁止编排器补写**。

## 与单轮派发的关系

- 接口 ≤8 且用户要求加速：可用 `architect-input.md` **单轮整包**派发（architect 内部自走 architecture→data→ddl→api→integration→validation 官方顺序），但落盘后仍走同一 acceptance-gate；completed 仍由编排器在 gate 通过后推进。
- 重建场景默认推荐分波；REQ-2026-0001 级（20+ 接口）**必须分波**。
