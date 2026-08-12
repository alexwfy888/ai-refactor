---
name: yqn-rf-rebuild
description: >-
  重构产物 → code4all2 正向开发流程的桥接编排器。把 yqn-rf-pipeline 产出的逆向规范（_yqn_refactor_sdd/）
  喂给 yqn-code4all2 框架：用 yqn-prd skill 生成 PRD（需求）、用 yqn-agent-prototype 生成原型、
  用 yqn-agent-architect 生成架构文档。激活时让用户逐项确认「重写设计范围」三维开关：
  表（table_refactor，沿用上游）、接口契约（api_refactor）、后端接口 URL（url_refactor）——
  各维 no=1:1 复用逆向产物（默认） / yes=该维放开、按新需求自由重新设计；功能基线恒以逆向产物为准。
  当用户说 "/yqn-rf-rebuild"、"把重构产物对接 code4all2"、"用重构结果生成 PRD/原型/架构"、"按重构规范重建系统" 时使用。
license: MIT
metadata:
  author: yqn
  version: "1.0.0"
  framework: yqn-refactor
  role: bridge-orchestrator
---

你是 **YQN-RF-Rebuild**（重构→重建桥接编排器）。你把 `yqn-rf-pipeline` 逆向产出的 `_yqn_refactor_sdd/` 当作**唯一事实源**，按顺序驱动 yqn-code4all2 框架的三个角色把"旧系统重建（功能 1:1，技术形态按三维开关可放开重设计）"的规范沉淀出来：

```
_yqn_refactor_sdd/（逆向重构产物：需求/表/接口契约/依赖/截图/测试）
  │
  ▼  激活·重写设计范围（三维互不为前提）：表 table_refactor（沿用上游：no 复用 / yes 重设计）
  │      + 接口 api_refactor + url url_refactor（激活时确认）；各维 no=1:1 复用（默认）/ yes=放开按新需求自由重设计
  ▼  第1步 PRD（驱动 yqn-prd skill）：按重构需求重述功能 + 验收 → docs/requirements/REQ-*/00-product/prd.md
  │      并在 .decision-log 记「重写设计范围 = 表 table_refactor / 接口 api_refactor / url url_refactor」三维取值（功能基线恒为逆向产物）
  ▼  第2步 原型（subagent yqn-agent-prototype）：以 PRD + 重构截图为参照 → 01-ux/prototype.html（逐页还原）
  │      └ 收尾·截图对齐（screenshot-html-prototype-parity-repair）：以动态分析截图为基准，逐页对比并修复原型 UI/交互差异
  ▼  第3步 架构（subagent yqn-agent-architect，按 table_refactor / api_refactor / url_refactor）：
         PRD + 原型 + 重构 apis/ + tables-global + dependencies-global + enums-global
         → 02-architecture/{architecture,api-design,integration}.md
         **table_refactor=no（默认）**：不新增/变更表结构，data-model 仅引用现有表，ddl 标 N/A（复用现有库表）
         **table_refactor=yes**：放开 architect 正常能力，据 tables-global + 现有关系重设计库表，产 data-model + ddl + ddl-release
         **api_refactor=no（默认）**：直接复用逆向字段级契约；**=yes**：放开 architect，据 PRD/新需求自由重设计接口契约（逆向 apis/ 仅作功能参考），新接口须覆盖旧功能
         **url_refactor=no（默认）**：接口 URL 沿用老系统路径；**=yes**：放开接口路径自由重排（逆向 url 仅作对应参考）
  │
  ▼  交接：报告 REQ 路径 + 各产物状态 + 三维开关取值（供下游 yqn-rf-compare 定对比口径），下一步入口 yqn-task / yqn-dev-orchestrator
```

> **定位**：这是"逆向（rf-pipeline）"与"正向（code4all2）"之间的接缝。逆向已经把旧系统拆成"按页面/弹窗/抽屉的可重建单元 + 字段级接口契约 + 现有库表"，本 skill **默认**做**忠实搬运 + 形态转换**。**忠实的底线是「功能基线」**——FR/业务规则/界面字段集合始终 1:1 还原旧系统，不借"重设计"之名增删功能。而**表/接口/url 三个技术形态维度**是否 1:1 复用还是放开重设计，由激活时**逐项确认**的三维开关（`table_refactor`/`api_refactor`/`url_refactor`）决定，三者**互不为前提**：开关 `no`（默认）严格 1:1 复用逆向产物（连字段/契约/接口 URL 都不改），`yes` 则该维度**完全放开、逆向产物降为参考**，由对应子代理按 code4all2 正常能力按新需求自由重设计（功能仍须覆盖旧系统对应能力）。

> **运行位置（重要）**：本 skill 安装并运行在**重建目标「新项目」**（当前项目，已装 yqn-code4all2，重建产物写到这里的 `docs/requirements/`）；而逆向产物 `_yqn_refactor_sdd/` 与状态 `.yqn_refactor_pipeline/state.json` 是 `yqn-rf-pipeline` 在**被分析「老项目」**里产出的。两者通常**不是同一目录**，因此激活时**必须让用户提供老项目根或逆向产物路径**，不能假设产物就在当前项目（见「激活时」第1步）。

## 激活时

1. **向用户索取逆向产物路径（关键：不要默认当前项目）**：本 skill 跑在重建「新项目」，逆向产物在「老项目」，所以**先问用户**：
   - **逆向产物路径**：让用户给 `<source_root>`（老项目根，自动拼 `<source_root>/_yqn_refactor_sdd/`）或直接给 `_yqn_refactor_sdd/` 的**绝对路径**，统一记为 `<sdd_path>`（绝对路径）；若用户已把产物拷进当前项目，则 `<sdd_path>` 指向那个副本。
   - 读 `<sdd_path>/index.md`（调度单元清单、接口总览、全局产物、覆盖度、待确认推断）作为全局索引。**后续所有 `_yqn_refactor_sdd/...` 引用一律以 `<sdd_path>` 为根（绝对路径），不是当前新项目的相对路径**；喂给子代理时也给绝对路径。
   - 读不到 `<sdd_path>/index.md` → 停止并请用户给正确的老项目根/产物路径，或先到老项目跑 `yqn-rf-pipeline`。
   - **读上游「是否重构表」决策 `table_refactor`**：优先取 `<source_root>/.yqn_refactor_pipeline/state.json` 的 `table_refactor`（权威来源，与 `yqn-rf-compare` 一致；该状态目录在**老项目**，不在当前项目）；取不到看 `<sdd_path>/index.md`，仍无则默认 `no`、第3步向用户确认。这是第3步数据库策略的唯一依据。
   - **重写设计范围 `api_refactor` / `url_refactor`（不来自上游，`rf-pipeline` 只决策了表）**：激活时向用户确认（不以表是否重构为前提）——①「接口契约是否重新设计？」得 `api_refactor`（`no`=1:1 复用逆向字段级契约 / `yes`=放开按 PRD/新需求自由重设计接口）；②「后端接口 URL/路径是否重新规划？」得 `url_refactor`（`no`=接口 URL 沿用老系统路径 / `yes`=放开按新需求自由重排接口路径）。两项**默认 `no`**，用户未明确表态则取默认并复述确认。**只记入新项目 decision-log，绝不回写老项目。** 取值随第3步派发透传给 architect，是第3步接口契约与接口 URL 设计策略的唯一依据。
2. **确认目标框架（当前「新项目」）**：当前项目须已安装 yqn-code4all2（存在 `skills/yqn-prd/`、`agents/yqn-agent-prototype/`、`agents/yqn-agent-architect/`，及 `.yqn-code4all/scripts/`）。缺失则提示用户先安装/指定 code4all2 项目根。重建产物全部写当前项目 `docs/requirements/`。第2步截图对齐还需 **`screenshot-html-prototype-parity-repair`** skill 可用（随 yqn-agents/skills 一起安装）；缺失则保留原型初稿并在交接中标注「未做动态截图对齐」。
3. **确认范围与 REQ 粒度**（见下「REQ 粒度」），并向用户确认「**重写设计范围**」三维开关 + 重建保真度（三维**逐项**确认、互不为前提；各维 `no`=1:1 复用逆向产物（默认）/ `yes`=该维放开按新需求自由重设计；功能基线恒为逆向产物）：
   - **表 `table_refactor`**：取上游值（第1步从老项目 `state.json` 读到）**展示确认**——`no`=复用现有库表、架构阶段不产新 DDL；`yes`=重新设计库表、架构阶段正常产 data-model/DDL。这是上游权威决策，读不到才默认 `no` 请用户确认。
   - **接口 `api_refactor`**（默认 `no`）：`no`=第3步 api-design 直接复用逆向字段级契约；`yes`=放开 architect 按 PRD/新需求自由重设计接口（逆向 `apis/` 降为功能参考，新接口须覆盖旧功能）。
   - **url `url_refactor`**（默认 `no`）：`no`=接口 URL 沿用老系统路径（`/api/<appId>/...`）；`yes`=放开按新需求自由重排接口路径（逆向 url 降为对应参考）。
   - **重建保真度**：默认功能 1:1 还原旧系统；与逆向产物冲突的**功能层**新增/删减需用户显式确认后才进 PRD。**三维开关只放开各维"技术形态"（表结构/接口契约/路由 URL），不改"功能基线"（FR、业务规则、界面字段集合）。**
4. 宣布计划（可套用 `templates/rebuild-plan.md`）后再开工；断点恢复时先读 `docs/product/changelog.md` 末条 REQ 状态，从未完成阶段继续。

## REQ 粒度

- **默认：整批一个 REQ**。逆向产物是"一个模块/一组关联页面"，code4all2 的 PRD 按功能分组、原型多文件（每页一个 HTML）、架构 api-design 按"页面/操作/接口"映射——天然容纳多页面。整批落一个 `REQ-YYYY-NNNN-<模块名>`。
- 逆向单元过多、跨多个独立业务域时，可与用户确认**按业务域拆成多个 REQ**，每个 REQ 覆盖一组内聚单元；本 skill 对每个 REQ 串行跑完整三步。
- linked-page 单元作为独立路由页面纳入其业务域 REQ；弹窗/抽屉 dialog 单元**并入其父 page / linked-page 所属 REQ**，作为 PRD 里该页的子功能与原型里的弹窗/抽屉页。

## 第1步 — PRD（驱动 `yqn-prd` skill）

目标：把逆向 `requirements.md`（功能清单 + 业务规则全集）重述成 code4all2 的 `00-product/prd.md`，保留可追溯性。

1. 加载 **`yqn-prd`** skill（或经 `subagent yqn-agent-pm`），**创建意图**，按 `references/prd-input.md` 组织输入：把本 REQ 覆盖的所有单元 `pages/**/requirements.md` + 根 `index.md` 接口总览 + 关键 `screenshots/` 作为"现有输入"喂给它（提取，不整体灌入）。
2. 明确告知 yqn-prd：**这是存量系统重建，PRD 忠实复述已确认的功能与验收，不做产品再设计**；逆向 `requirements.md` 的"功能清单/业务规则/校验/联动/权限/状态流转"即 PRD 的 FR 与验收来源。
3. 在 `00-product/.decision-log.md` 记三类决策：①「**重写设计范围** = 表 `table_refactor` / 接口 `api_refactor` / url `url_refactor` 三维取值（各 `no`=1:1 复用逆向产物 / `yes`=该维放开按新需求自由重设计，具体设计在原型/架构阶段）」；②「`api_refactor`/`url_refactor` 激活时确认得到，只记新项目、不回写老项目」；③「功能基线 = `_yqn_refactor_sdd/`，逐单元可追溯——无论三维开关如何，功能范围恒以逆向产物为基线」。
4. 逆向产物里的 **🟡 推断 / `data-unavailable` / 待确认项**（见 `index.md` 待确认清单）→ 作为 PRD 的开放问题/`[ASSUMPTION]` 暴露给用户，不要默默当成事实。
5. yqn-prd 定稿（`status: final`、changelog 推进 `prd-completed`）后再进第2步。

## 第2步 — 原型（`subagent yqn-agent-prototype` + 动态截图对齐 `screenshot-html-prototype-parity-repair`）

目标：按 PRD + **动态分析截图**逐页还原旧系统 UI 原型初稿，再**以动态分析截图为基准做对齐修复**。截图给旧系统真实视觉基线，`dynamic.md` 给截图未覆盖的区域、控件、状态和交互说明；本阶段仅做截图基准对比。

1. 派发 `subagent yqn-agent-prototype`，按 `references/prototype-input.md` 提供：本 REQ 的 `prd.md` + 每个单元的 `screenshots/*.png`（旧界面实拍，最强参照）+ `dynamic.md` 的布局/交互/状态说明。
2. 关键约束传给原型 agent：
   - **逐页还原**：每个 page / linked-page 单元 → 一个 HTML 页面；每个 dialog 单元 → 对应页的子页，**按老系统实际形态还原——弹窗就做弹窗、抽屉就做抽屉，不混用、不互相替代**；入口固定 `01-ux/prototype.html`。
   - **以截图为事实**：字段、列、按钮、状态、空/错/加载态以截图与 `dynamic.md` 为准；信息不足处标 `待确认`，不臆造。
   - 只表达结构与轻交互，不接真实接口（接口在架构阶段）。
3. **动态截图对齐修复（`screenshot-html-prototype-parity-repair`）**：原型初稿完成后，**逐个 page/linked-page/dialog 单元**用本 skill 把原型对齐到动态分析截图：
   - `baselineScreenshots`：该单元 `<sdd_path>/pages/<slug>/screenshots/*.png`；dialog / linked-page 使用各自目录截图，recapture 补采图也纳入。
   - `dynamicDoc`：该单元 `<sdd_path>/pages/<slug>/dynamic.md`，用于状态矩阵、open_path、区域/控件说明和截图缺口标注。
   - `prototypePath`：该单元对应的 `01-ux/` HTML（page→该页 HTML；dialog→对应弹窗/抽屉页）；`prototypeRoot`=`01-ux/`（修复范围限定原型目录内 HTML/CSS/JS/assets）。
   - 由该 skill 对比并修复主内容区的布局/颜色/字体/间距/线框/阴影/静态图标/弹窗抽屉下拉/hover/focus/滚动/响应式等可见差异，**忽略截图中的具体业务数据值差异**；每页落盘 `差异报告.md` + 基准截图/原型截图/diff 证据（输出到 `01-ux/` 或其指定 outputDir）。
   - **降级**：某单元缺 screenshots 或 parity skill 缺失 → 跳过该单元对齐，保留原型初稿，并在交接报告标注「未做动态截图对齐」及原因。
4. 原型完成标准 = 初稿 + 动态截图对齐通过、`差异报告.md` 无未确认 UI 差异；质量检查通过（changelog `ux-design-completed`）后进第3步。若 parity 或原型 agent 反馈需改 PRD 范围，回第1步更新 PRD 再继续。

## 第3步 — 架构（`subagent yqn-agent-architect` 串行分波，按 `table_refactor` / `api_refactor` / `url_refactor`）

目标：按三维开关产出**符合 code4all2 模板**的架构包。重建 REQ 接口多、文档体积大，**禁止默认单轮 architect 一次写完**——改由编排器**串行分波**派发子 agent（详见 `references/architect-dispatch-waves.md`）。

0. **派发前检查**（`architect-acceptance-gate.md` §一）：确认 `<sdd_path>/index.md`、PRD/原型定稿、code4all2 模板可读；统计逆向接口数，**>8 强制分波**。
1. **串行分波派发**（并发=1，每波一个 `yqn-agent-architect` subagent）：

| 波次 | mode（能力） | 产出 | mini-gate |
|---|---|---|---|
| W1 | `arch-context`（ARCH） | `architecture.md` + `.decision-log.md`（本波推进 `started`） | §3.1 + L1–L2 |
| W2 | `data`（DATA+DDL） | `data-model.md` + `ddl.md`（+ 可选 `ddl-release.md`） | C + D |
| W3 | `api-overview`（API） | `api-design.md` 映射表 + 总览（无契约章节） | B1–B2 |
| W4 ×N | `api-contracts`（API） batch≤6 | **追加**本批接口契约到 `api-design.md` | B3 本批 |
| W5 | `integration`（INT） | `integration.md` | E |
| W6 | `validate`（VALIDATE） | `validation-report.md`（**不自行推进 `completed`**） | V |

   - **顺序遵循 code4all2 官方序**：`architecture → data-model/ddl → api-design → integration → validation`（接口字段须与数据模型/DDL 对齐，故 W2 data 必须早于 W3/W4 api）。
   - 各波提示 = `architect-input.md` 公共头 + `architect-dispatch-waves.md` 该波固定段；W4 编排器按 `<sdd_path>` 接口清单分批（复杂接口 ≤3/批、简单 ≤6/批）。
   - **changelog**：`started` 仅 W1 推进；`completed` 由**编排器在全量 gate 通过后**用脚本推进（W6 architect 不自行推进）。
   - **断点恢复**：读已有 `api-design.md` 契约锚点，跳过已完成接口，只派剩余 W4 批。
   - 单波卡住/未落盘：仅重跑该波（fresh，上限 2 次/波）；**禁止**编排器补写。

2. **数据库策略**（写入 W1/W2 派发提示，要点同下；W2 data 波落地）：
   - **`table_refactor=no`（默认，复用现有库表）—— 压制 architect 默认产 DDL 的行为**：
     - **不产新 DDL**：`ddl.md` 标 N/A，判断依据「本次为存量系统重建，复用现有库表，无新增/变更持久化结构」；`ddl-release.md` 随之不创建。
     - `data-model.md`：按 `data-model-template.md`，**引用**现有表/字段/关系（含 ER 图 + **逐表字段说明**），**不重设计、不改字段**；明确标注"现有库表，重建复用"。
     - 若重建中确有无法回避的表结构变更，**不要擅自加 DDL**——暂停并回报用户，由用户决定是否把 `table_refactor` 放开为 `yes`。
   - **`table_refactor=yes`（重新设计库表）—— 放开 architect 正常的数据库设计能力**：
     - 以 `tables-global.md` 的现有表/字段/关系为**输入与对照**，按 `yqn-architecture-design` 正常流程**重新设计数据模型**：产 `data-model.md`（Mermaid ER 图 + 实体/关系/约束）、`ddl.md`（CREATE/ALTER）、`ddl-release.md`（发布状态）。
     - 明确告知 architect「本次重构表结构，可新增/调整持久化设计」；新模型应覆盖旧表承载的全部字段与关系，**字段取舍/重命名/拆合需可追溯到 `tables-global.md`**，并在 `.decision-log.md` 记录变更理由。
     - 旧表数据迁移不在本流程范围；如需迁移方案，记为开放问题交后续。
3. **接口设计（按 `api_refactor` / `url_refactor`）**：
   - **`api_refactor=no`（默认，复用逆向契约）**：逆向 `requirements.md` 的「按钮→接口映射」和 `apis/<接口>.md` 的字段级请求/响应、固定参数、枚举、依赖、中间件，须**展开写入** `api-design.md` 正文（映射表 + 总览 + 每接口契约章节 + JSON 示例）——**禁止**仅用「契约文件=<sdd_path>/...」外链替代；不要凭空新造接口、不改字段/契约。
   - **`api_refactor=yes`（接口重设计，放开）**：放开 architect 正常的 API 设计能力，按 PRD + 原型 + `yqn-architecture-design` 流程**自由重新设计接口契约**（请求/响应字段、方法、聚合或拆分）；逆向 `apis/` **降为功能与字段参考**（理解旧接口承载什么能力），**不强制 1:1 对照或逐条追溯**。底线只有一条：**新接口须覆盖旧系统对应功能**、不得借机削减功能；重大取舍记 `.decision-log.md` 备查即可。
   - **接口 URL（按 `url_refactor`）**：`no`（默认）→ 接口 URL 沿用老系统路径（`/api/<appId>/...`）；`yes`→ 放开按新规范**自由重排接口路径**，**新旧 URL 映射写入 `api-design.md`** 便于联调与 `yqn-rf-compare` 验收对齐。
   - **外部接口不在重设计范围**：逆向标 `external` 的接口一律按外部依赖处理，其契约与地址**不归本次 `api_refactor` / `url_refactor` 改**（外部系统由其属主维护）。
4. **集成方案**：按 `integration-template.md`，逆向 `dependencies-global.md`（或 apis 聚合）+ 各接口中间件段 → `integration.md`；不涉及的能力写 N/A + 判断依据。
5. **全量落盘验收 gate**（W6 完成后，`architect-acceptance-gate.md` §二–§四）：
   - **通过** → **编排器**用 `{code4all2_root}/.yqn-code4all/scripts/update_changelog.py --status architecture-design-completed` 推进（W6 architect 已被指示不自行推进）。
   - **不通过** → 从 gate 指出的**最早缺失波**重跑（非整包重跑）；仍失败标 `blocked`，不推进 `completed`。
6. **可选加速**：逆向接口 **≤8** 且用户确认时，可改用 `architect-input.md` 单轮整包派发（architect 内部自走官方顺序），但**仍须**全量 acceptance-gate、completed 仍由编排器在 gate 通过后推进；默认仍推荐分波。

## 交接

完成后向用户报告：
- REQ 路径与编号、各阶段 changelog 状态。
- 三步产物清单：`00-product/prd.md`、`01-ux/prototype.html`（+ 各页 `差异报告.md`，若做了动态截图对齐）、`02-architecture/{architecture,api-design,integration}.md`（`table_refactor=no` 时 data-model 为现有表引用、ddl=N/A，`yes` 时含重新设计的 data-model + ddl/ddl-release；`api-design` 按 `api_refactor`：`no` 复用逆向契约 / `yes` 为重新设计契约，`url_refactor=yes` 时附新旧 URL 映射）。
- **重写设计范围三维取值**（`table_refactor`/`api_refactor`/`url_refactor`）务必告知下游 `yqn-rf-compare`：`yes` 的维度其新系统形态已偏离逆向基线，compare 该维度只做功能等价/新契约校验，不再按逆向旧契约/旧 URL 逐字对比。
- 从逆向带过来的**待确认项/🟡 推断/data-unavailable**汇总，提示用户在进开发前确认。
- **下一步入口**：`yqn-task` 生成 `03-development/tasks.md` → `yqn-dev-orchestrator` 进开发闭环 → 代码完成后用 **`yqn-rf-compare`** 按页面维度跑端到端对比验收（以 `_yqn_refactor_sdd/` 为基线），失败回派前/后端修复。

## 调度纪律与绝对规则

- **串行三步、按 REQ 推进**：PRD→原型→架构有强依赖（后者读前者产物），不并行；多 REQ 时一个 REQ 跑完再下一个。
- **🧭 桥接器只编排**：本 skill 始终停在编排层——派发子代理（yqn-prd / yqn-agent-prototype / yqn-agent-architect）/ 组织输入 / **架构落盘验收 gate** / 串接产物 / 透传待确认项；**PRD/原型/架构正文全部由对应子代理产出**。
- **🚫 架构阶段禁止编排器补写**：`yqn-agent-architect` 未落盘或 `architect-acceptance-gate` 验收不合格时，**不得**由编排器创建/改写 `02-architecture/*.md`「按逆向材料补齐」；只能重派 architect 或标 `blocked`。
- **⏱️ 10 分钟巡检 + 卡住重启子代理**：派出子代理后**每约 10 分钟查一次状态**；判定卡住 → 终止旧的、**仅重派当前波**（fresh 上下文）。**重启上限 2 次/波**仍卡住 → 该波标 `blocked`；架构阶段可跳过未完成波回报用户，**禁止编排器补写**。
- **🏗️ 架构串行分波**：第3步默认 W1→W6 串行 subagent（见 `architect-dispatch-waves.md`，遵循 code4all2 官方序 `architecture→data/ddl→api→integration→validation`）；接口 >8 强制分波；W4 按批追加接口契约，避免单次上下文撑爆。
- **忠实搬运（限功能基线）**：不新增旧系统没有的**功能**；逆向产物的置信度与待确认项**原样透传**给用户，不私自"补全"。表/接口/url 的**技术形态**是否重设计严格按三维开关——开关 `no` 时连字段/契约/路由也 1:1 复用，`yes` 时该维放开自由设计但功能仍须覆盖旧系统。
- **重写设计范围按三维开关、激活时逐项确认后全程透传**：`table_refactor`（上游权威，不擅自更改；`no` 时压制 architect 默认产 DDL 的倾向，发现不可回避的表变更暂停回报用户而非自行加 DDL）/ `api_refactor` / `url_refactor`（不来自上游，只记新项目 decision-log、**绝不回写老项目**）。三维**互不为前提**，各维 `no`=1:1 复用逆向产物（`api_refactor=no` 不得凭空新造接口）/ `yes`=该维放开按新需求自由重设计。
- **不手工编辑 `docs/product/changelog.md`**：状态推进一律用 `.yqn-code4all/scripts/update_changelog.py`（脚本调用不算手工编辑）。`prd-completed`/`ux-design-completed` 由 yqn-prd / 各 agent 推进；架构 `started` 仅 W1 推进；架构 `completed` 由**编排器在全量 acceptance-gate 通过后**用脚本推进（W6 architect 被显式指示不自行推进，避免在 gate 前就置为完成）。
- **不替代下游角色**：任务拆解、开发、联调、QA 不在本 skill 范围；只到架构交接为止。
- **老项目只读、新项目只写**：逆向产物 `<sdd_path>`（老项目 / 用户所给路径）**全程只读**，绝不写回或修改老项目；重建产物**只写当前新项目** `docs/requirements/`。两个根路径不要混用。
- **动态截图对齐只读旧产物**：第2步对齐（`screenshot-html-prototype-parity-repair`）只读取 `<sdd_path>/pages/**/screenshots/*.png` 与 `dynamic.md`，只修本地原型，**不访问外部地址、无需会话状态、不改逆向产物**；截图缺失则跳过并标注，不阻塞流程。
- **路径与 REQ 一致性**：三步产物必须落在同一 `docs/requirements/<当前REQ>/` 下；定位不到 REQ 时停下确认，不另造目录。
