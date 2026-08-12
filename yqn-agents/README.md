# YQN-Refactor（yqn-agents）— 旧系统逆向重建框架

把运去哪（YQN）的旧页面（低代码 / 传统 React + Java / 低代码后端）**逆向**成一套"不看旧代码也能据此重建"的规范，再**桥接**到正向开发框架 code4all2 重建，最后**端到端对比验收**。全程子代理并行、主代理只编排。

> **核心理念**：重建目标是**功能一样**（functional equivalence），不是代码一致。逆向产物记到"照着能做出功能等价系统"的粒度即可；数据库默认不重构、复用现有库表。

---

## 三段式全景

```mermaid
flowchart TD
  URL["待重构页面 URL 列表"] --> P["① 逆向<br/>yqn-rf-pipeline"]
  P --> SDD[("_yqn_refactor_sdd/<br/>需求·表·接口契约·依赖·枚举·截图·用例·覆盖度")]
  SDD --> RB["② 重建桥接<br/>yqn-rf-rebuild → code4all2"]
  RB --> DEV["开发<br/>yqn-task / yqn-dev-orchestrator"]
  DEV --> CMP["③ 验收对比<br/>yqn-rf-compare"]
  SDD -. 验收基线 .-> CMP
  CMP -->|失败回派前/后端修复| DEV
```

| 段 | 入口技能 | 输入 | 产出 |
|---|---|---|---|
| ① 逆向 | `yqn-rf-pipeline` | 页面 URL 列表 + 代码仓库 | `_yqn_refactor_sdd/`（唯一事实源） |
| ② 重建 | `yqn-rf-rebuild` | `_yqn_refactor_sdd/` | code4all2 的 PRD / 原型 / 架构 → 开发 |
| ③ 验收 | `yqn-rf-compare` | 重建代码 + `_yqn_refactor_sdd/` 基线 | 逐页 E2E 对比报告 + 修复闭环 |

`_yqn_refactor_sdd/` 是三段的**唯一事实源**：① 产出它，②③ 都以它为准。

---

## 技能清单

**编排器（主代理，只编排不接手干活）**

| 技能 | 角色 | 触发 |
|---|---|---|
| `yqn-rf-pipeline` | 逆向主编排器（4 主步 + 2 收尾） | `/yqn-rf-pipeline`、"按 URL 重构这批页面" |
| `yqn-rf-rebuild` | 逆向→code4all2 重建桥接 | `/yqn-rf-rebuild` |
| `yqn-rf-compare` | 重建后端到端对比验收 | `/yqn-rf-compare` |

**子代理 / 工具技能（被编排器 fan-out 调用）**

| 技能 | 职责 |
|---|---|
| `yqn-rf-tracer` | 第2步：playwright 跑单页 → `dynamic.md` + `test-cases.md` + 截图 + 真实后端 URL |
| `yqn-rf-analyze` | 第3步：据 URL 定位+读前后端代码 → `requirements.md` + `tables.md` + `apis/*.md` |
| `yqn-rf-reviewer` | 第4步：用运行时校验代码分析、跨页对账、聚合全局产物 |
| `yqn-rf-scout` | 定位器：URL/接口 → 代码位置 + 判类，交深读技能 |

**深读技能（被 scout/analyze 按名加载）**：`yqn-api-composer`（低代码后端流程）、`yqn-page-flow-reader`（低代码前端页面流）、`yqn-frontend-logic-reader`（schema 前端）。

---

## ① 逆向：yqn-rf-pipeline

URL 驱动，**4 主步 + 2 收尾 = 6 个 phase**：`store → dynamic → analyze → recapture → verify → confirm`。按**调度单元**（page + linked-page + 弹窗/抽屉 dialog）并行，并发 ≤2，断点恢复按 phase 续跑。

```mermaid
flowchart TD
  s1["第1步 收集 store<br/>URL→pages[]，建 _yqn_refactor_sdd/ 骨架 + index"] --> pre2
  pre2["第2步前置<br/>每域 headed 集中登录 + 登录态共享自检 gate"] --> s2
  s2["第2步 动态 dynamic（tracer，分波 fan-out）<br/>page→dialog 逐波，产 dynamic.md + test-cases.md + 截图 + 后端 URL"] --> bd{{barrier-dyn}}
  bd --> pre3["第3步前置<br/>ops 登录 + 建 endpoint_registry（去重/定 owner/标 external）+ 批量解析低代码"]
  pre3 --> s3["第3步 代码分析 analyze（fan-out）<br/>requirements + tables + 本单元 owner 的 apis；重单元按接口分批"] --> bc{{barrier-code}}
  bc --> rec["第3步收尾 条件补采 recapture<br/>派 tracer(mode=recapture) 串行 headed 补 gated UI 截图"] --> br{{barrier-recapture}}
  br --> v1["第4步 校验 verify-第一段（reviewer mode=unit，fan-out）<br/>运行时校验+修正、补 test-cases 反例"] --> bv{{barrier-verify}}
  bv --> v2a["第二段-A（mode=global-reconcile）<br/>跨页对账 + index + verify-report + 定稿权威 apis"]
  v2a --> v2b["第二段-B（mode=global-aggregate ×3，并发≤2）<br/>tables-global / enums-global / dependencies-global"]
  v2b --> conf["交付前 推断确认 confirm<br/>pending_confirmations 逐条交用户"]
```

**关键机制**
- **调度单元**：`page` = 用户输入 URL；`linked-page` = 点击姓名/单号/标题等进入的独立路由页；`dialog` = 弹窗/抽屉子页面。子页面不由子代理自递归，而是 tracer 上报 `linked_pages` / `child_dialogs` → 编排器分波二次 fan-out。
- **接口去重**：第3步前置建 `endpoint_registry`，每个本项目接口按 `used_by` 升序选唯一 `owner_slug`，只 owner 产 `apis/*.md`（shared 落全局 `apis/`），其余按名引用 → 全局只深挖一次。
- **登录**：业务站每域集中登录一次（唯一弹窗步骤）+ 共享自检 gate；通过则并行 headless，否则该域降级单 headed 串行。

### 产物结构 `_yqn_refactor_sdd/`

```
_yqn_refactor_sdd/
├── index.md                  # 总览：单元清单 + 接口总览 + 覆盖度 + 待确认（第1步建骨架，第4步填）
├── verify-report.md          # 第4步校验报告
├── apis/                     # 跨页共用接口（scope=shared，owner 产一次）
│   └── <接口>.md
├── tables-global.md          # 全局存储（MySQL/ES/Redis）+ 字段说明 + 表间关系
├── enums-global.md           # 全局枚举与静态变量（按全类名，列全取值）
├── dependencies-global.md    # 全局后端第三方依赖 + Maven 坐标 + pom 片段
└── pages/
    └── <slug>/               # page / linked-page 单元
        ├── dynamic.md         #   第2步 playwright 交互说明（真实请求 + 截图引用）
        ├── test-cases.md      #   第2步 端到端验收用例（真实链路场景 + 基线断言）
        ├── screenshots/       #   布局截图（每个布局视图一张：首屏 + 多 Tab/步骤/模式）
        ├── requirements.md    #   第3步 功能清单 + 业务规则全集
        ├── tables.md          #   第3步 本单元接口链涉及的存储对象
        ├── apis/              #   第3步 本单元独占/外部接口（owner=本页）
        ├── verify.md          #   第4步第一段 本单元校验结论
        └── <子页面-slug>/     #   dialog 子单元（弹窗/抽屉），结构相同、自包含、不跨目录引用
```

**四类产物谁产**：`dynamic.md` / `test-cases.md` / `screenshots/` 由**第2步 tracer**；`requirements.md` / `tables.md` / `apis/*.md` 由**第3步 analyze**；全局产物（tables-global / enums-global / dependencies-global / index 覆盖度）由**第4步 reviewer**。

---

## ② 重建：yqn-rf-rebuild

把 `_yqn_refactor_sdd/` 喂给 code4all2，**串行三步**（强依赖、不并行）忠实搬运、不新增旧系统没有的功能：

```mermaid
flowchart LR
  prd["PRD（yqn-prd）<br/>requirements → 00-product/prd.md"] --> proto["原型（yqn-agent-prototype）<br/>截图+dynamic 逐页还原 → 01-ux/prototype.html<br/>+ 动态截图对齐修复"]
  proto --> arch["架构（yqn-agent-architect）<br/>apis/tables-global/deps → 02-architecture/*"]
  arch --> handoff["交接 yqn-task / yqn-dev-orchestrator"]
```

- **数据库策略以上游 `table_refactor` 为准**：`no`（默认）复用现有库表、不产新 DDL；`yes` 才放开 architect 重新设计数据模型。
- **接口/URL 策略由 rebuild 激活时确认**：`api_refactor=no`（默认）直接复用逆向字段级契约；`yes` 则放开按 PRD/新需求重新设计接口契约。`url_refactor=no`（默认）沿用老系统 URL；`yes` 则允许重新规划 URL。无论三维开关如何，功能基线都以逆向产物为准。

---

## ③ 验收：yqn-rf-compare

重建代码完成后，以 `_yqn_refactor_sdd/` 为**验收基线**，按单元派 `yqn-agent-test` 跑 E2E、二维对比（功能 + 接口）、失败回派修复闭环：

```mermaid
flowchart TD
  e2e["逐单元 E2E（test-cases + dynamic 为脚本，≤2 并发）"] --> cmp["二维对比基线<br/>① 功能行为（含界面元素）② 接口契约"]
  cmp -->|PASS| rep
  cmp -->|FAIL 归因| fix["派 yqn-agent-frontend / backend 修复"]
  fix --> retest["复测该单元"] --> cmp
  cmp -->|造不出/环境受限| blk["BLOCKED 交用户"]
  rep["compare-report.md：逐单元 PASS/FAIL/BLOCKED + 缺陷 + 是否可发布"]
```

- **基线唯一**：新系统与基线不一致默认判新系统错（除非基线本身标 🟡/待确认）。
- **数据对比受 `table_refactor` 约束**：`yes` 只比功能/契约、不比具体数据值。

---

## 贯穿全程的约定

- **置信度三档**：🟢 已确认（代码确定性 + 运行时一致）/ 🟡 推断（仅单方证据或命名推断）/ 🔴 缺口/冲突。🟡 推断交付前必须经用户确认，不悄悄定稿。
- **主代理只编排**：编排器只做 fan-out / 巡检 / barrier 等待 / 更新 state / 汇总 / 主持确认 + 一次性 setup（登录、建 registry）；真正的活全部在子代理里完成。
- **10 分钟巡检 + 卡住重启**：子代理后台运行，主代理每约 10 分钟查一次；卡住（>10min 无进度/hang/反复报错）→ 终止旧的、用同样入参重派一个全新子代理；重启上限 2 次仍卡 → 标 🔴/BLOCKED 跳过，不阻塞其它单元、不主代理接手。
- **并发 ≤2**：每个 fan-out 同时最多 2 个子代理，超过分批。
- **只读不改源码**：全程只写 `.yqn_refactor_pipeline/` 与 `_yqn_refactor_sdd/`；playwright 默认只读，唯一写例外是第3步收尾在 qa 环境构造 gated UI 的最小数据（绝不在生产写）。

### 共用规则（权威定义见 `yqn-rf-analyze` 技能下的 `references/shared-rules.md`）

| 规则 | 要点 |
|---|---|
| **R1 第三方依赖** | 只记跨进程/远程调用（Feign/Dubbo/RPC 到 yqn 其它服务 + 外部三方），每条必带 Maven 坐标；不列本项目内部 bean / 中间件 / 前端资产 |
| **R2 运行时无前端调用 → 丢弃** | playwright 抓到但前端源码无实际调用的请求直接丢弃，不建文档（source-only 例外） |
| **R3 test-cases 功能测试 + table_refactor** | test-cases 只写自然语言功能验收，**不写接口细节、不写死数据值**（数据会变）；`table_refactor` 只决定 compare 是否做新旧实时数据 diff（`no` 可、`yes` 不） |
| **R4 业务逻辑 = 功能等价粒度** | 记决定功能结果的逻辑（公式/分支与结果/筛排业务口径/状态/副作用），**不抠 SQL/事务/并发等实现细节**；标准是"照着能做出功能一样的接口" |
| **R5 列表行依赖空态补采** | 列表/表格的行操作/行跳转/行级浮层/批量可用态是"有数据才有"的功能；空态先只读放宽取数（放宽筛选/换日期/换仓库/翻页），取不到则 qa 新增一条数据，强制 recapture 补采，**不得当空态采完**——堵住"空列表漏采行级功能" |
| **R6 qa 写操作可提交** | qa 测试环境完全隔离（含支付/通知/外部三方测试通道），一切写操作可点击提交、采提交后真实结果（🟡→🟢）；唯一底线=生产绝对只读、执行前硬校验是 qa |
| **R7 静态↔动态覆盖对账** | 源码有、动态没采到的**任何功能入口**（按钮/行操作/Tab/区域/弹窗抽屉/跳转/批量，不限列表）都登记补采，recapture **走完整流程 + 截图**补全接口/规则/反馈，使需求完整；源码有运行时无又没登记 = 🔴 needs-recapture |

### 文档职责边界（不重复）

- **布局/区域/控件分布** → `dynamic.md`（§2 区域、§4 控件含"区域"列）；**视觉样式** → 截图（每个布局视图一张，非每种数据态）。
- **要建什么**（功能清单 + 业务规则全集） → `requirements.md`；其中输入只写业务项、版式见 dynamic §4 + 截图。
- **怎么验证**（Gherkin 验收 + 断言） → `test-cases.md`（Gherkin 只写这里）。
- **存储对象**（MySQL/ES/Redis） → `tables.md`；外部调用/第三方接口绝不进 tables。
- **接口契约 + 处理逻辑 + 错误码 + 第三方依赖 + 中间件** → `apis/<接口>.md`（一个接口一篇）。

---

## 如何使用

```text
逆向：  /yqn-rf-pipeline   （或："按这些 URL 重构这批页面" + 给出 URL 列表 + 仓库根）
重建：  /yqn-rf-rebuild    （逆向产物就绪后，对接 code4all2 出 PRD/原型/架构）
验收：  /yqn-rf-compare    （重建代码完成后，按页面端到端对比验收并修复）
```

第1步会向用户确认：待重构 URL 列表、代码仓库根（be/fe/schema）、重构 appId 列表（默认扫描 `app.id`）、运行环境（qa）、**是否重构库表 `table_refactor`**。

---

## 目录结构

```
yqn-agents/
├── README.md                 # 本文件
├── yqn-rf-pipeline/          # ① 逆向主编排器（SKILL.md + references/state-schema.md + templates/{plan.md,state.json}）
├── yqn-rf-tracer/            # 第2步 动态分析（SKILL.md + references/{dynamic-doc,test-cases}-template.md + scripts/playwright_cli.sh）
├── yqn-rf-analyze/           # 第3步 代码分析（SKILL.md + references/{shared-rules,*-extraction,deliverable-templates,templates/}）
├── yqn-rf-reviewer/          # 第4步 校验（SKILL.md + references/{confidence-rules,format-checklist,review-report-template}.md）
├── yqn-rf-scout/             # 定位器（SKILL.md + scripts/）
├── yqn-rf-rebuild/           # ② 重建桥接（SKILL.md + references/ + templates/）
└── yqn-rf-compare/           # ③ 验收对比（SKILL.md + references/）
```

> 模板与规则单一来源：交付物模板使用 `yqn-rf-analyze` 技能下的 `references/templates/`，共用规则使用 `yqn-rf-analyze` 技能下的 `references/shared-rules.md`，格式校验清单使用 `yqn-rf-reviewer` 技能下的 `references/format-checklist.md`——改规则只动这一处，各技能按名引用。
