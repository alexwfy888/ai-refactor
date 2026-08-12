# 前端代码提取规程（schema-frontend / 低代码页面流 / 传统 React）

目标：读**前端代码**拿到 playwright 运行时看不全的**完整静态规则**——字段/控件语义、**完整校验规则**、**全部联动/显隐条件**、**URL 入参→请求字段映射**、**每个前端动作调哪个后端接口（含 source-only）**。**全程只读。**

和后端一样的心智：**页面配置/组件树就是前端的调用链——顺着读，用到什么规则就摘什么。**

## 0. 先判前端形态（scout 已帮定位）

| 形态 | 代码长相 | 深读用什么 |
|---|---|---|
| **schema-frontend** | schema-repo 里 `pageRouter` + schema 配置（vcr-list 那种） | 加载 `yqn-frontend-logic-reader` 技能 |
| **低代码页面流** | `composer/page` 下 `page.json` + `flow_*.json` | 加载 `yqn-page-flow-reader` 技能 |
| **传统手写 React** | `<fe_repo>` 里路由 → 组件 `.tsx/.jsx` | `rg` 顺路由→组件→API 封装读 |

> 加载技能时**按名解析其 `<root>/scripts/`，禁止硬编码 `skills/` 路径**。`<flr_root>` = frontend-logic-reader 根，`<pfr_root>` = page-flow-reader 根。

## 1. schema-frontend → `yqn-frontend-logic-reader`

```bash
# 解析某页 schema → 控件/字段/校验/联动/动作的可读视图
"$(command -v python3 || command -v python)" <flr_root>/scripts/inspect_frontend_logic.py <schema_root> --page <pageId或路由>
```

摘：每个控件的字段路径与语义、默认值/选项来源、校验规则全集、显隐与联动条件、按钮/行操作触发的动作类型与目标接口。

## 2. 低代码页面流 → `yqn-page-flow-reader`

```bash
# 解析 page.json + flow_*.json → 页面流节点/事件/接口绑定
"$(command -v python3 || command -v python)" <pfr_root>/scripts/read_page_flow.py <page_dir>
```

摘：页面初始化数据来源、事件流（点击/提交/筛选→处理→调接口）、字段绑定与转换、URL/路由入参如何带入请求。

## 3. 传统手写 React → 路由→组件→API 封装

```bash
rg -n "path:\s*['\"]<路由>" <fe_repo>            # 路由表定位页面组件
rg -n "useEffect|onSubmit|onClick|rules=|validator" <组件文件>   # 校验/事件
rg -n "<api 封装函数名>" <fe_repo>                # 顺 API 封装找请求 URL 与入参拼装
```

摘：组件内的校验（表单 rules / 自定义 validator）、联动（watch/onChange/条件渲染）、URL 参数读取（useParams/useSearchParams）→ 如何拼进请求、各动作调用的 API 封装与最终 URL。

> **界面项要带业务含义（写进 requirements「输入」）**：从 schema 的 `label`/`title`/`placeholder`、表单项文案、字典/枚举选项里取**用户看到的字段名 + 含义 + 控件类型 + 选项来源**（如"仓库/下拉/必选"、"状态/下拉/待处理·处理中·已完成"）。`requirements.md` 的「输入」**用这些界面项，不要堆后端请求参数名**（`page`/`size`/`secheldCompleteStartDate` 这类技术参数不进输入）；**界面项 → 后端参数名的映射放接口契约 `apis/<接口>.md`**。
> **初始默认值（写进「输入」默认值列）**：从 schema 的 `defaultValue`/`initialValues`、组件初始化、`useEffect` 里进入页面时的预填（默认仓库、默认时间范围近N天、默认选中 tab/状态）取，没有写"空/无"。
> **展示结果（写进 requirements「展示结果」）**：从列表表格列定义（`columns`：`title`/`dataIndex`/`render`）、详情字段、`render` 里的格式化（金额/日期格式、枚举→中文、状态标签/颜色、可点跳转）、默认排序、空态/分页配置取——列名+业务含义+格式/渲染；**列↔响应字段的映射写在 `apis/<接口>.md` 响应出参，不堆进 requirements**。

## 3.5 路由跳转页 / 弹窗 / 抽屉 = 独立调度单元（你只写被指派的那一个）

路由跳转页在**第2步已被编排器拆成独立 linked-page 单元**，弹窗/抽屉已被拆成独立 dialog 单元（各有 `dynamic.md` + 自己的 analyze）。本步：

- 你被指派的若是 **linked-page 单元** → 写本目录 `pages/<linked-page-slug>/` 的 `requirements.md` / `tables.md` / `apis/`(owner)，**自包含、不跨目录引用**；`parent_slug/open_path` 只作为来源证据，不把产物写回父页。
- 你被指派的若是 **dialog 单元** → 写本子目录 `pages/<父slug>/<子页面-slug>/` 的 `requirements.md` / `tables.md` / `apis/`(owner)，**自包含、不跨目录引用**（同目录的 `dynamic.md` / `test-cases.md` / `screenshots/` 由第2步 tracer 产，截图引用本级）。
- 你被指派的若是 **page / linked-page 单元**，前端代码里发现了**运行时没采到**的路由跳转页（如点击姓名/单号/标题进入详情）→ **不要自己下钻产新页面目录**，在返回里**上报给编排器**（名称/触发/`navigation_type`/`url|url_pattern`/参数/建议 slug），由编排器决定是否补一个 linked-page 单元；同时在本页 `requirements.md` 标该入口为 `source-only-child`。
- 你被指派的若是 **page / linked-page 单元**，前端代码里发现了**运行时没采到**的弹窗/抽屉（tracer 漏掉/被权限挡住）→ **不要自己下钻产子目录**，在返回里**上报给编排器**（名称/视觉形态 `surface_type=modal|drawer`/触发/建议 slug），由编排器决定是否补一个 dialog 单元；同时在本页 `requirements.md` 标该入口为 `source-only-child`。
- slug 用弹窗标题或触发按钮命名（如 `import-camera-dialog`、`edit-task-drawer`）。贴边滑出/占据侧边或大宽度的抽屉用 `-drawer`，居中浮层用 `-dialog`；若组件名与视觉冲突，以实际视觉形态为准。纯确认/提示类（无独立接口）的并入主页面、不单列。

## 3.6 静态↔动态覆盖对账：源码有、动态无的入口都标补采（R7）

权威定义见 `shared-rules.md` R7。把前端代码里**所有用户可触发的功能入口**（按钮/行操作/工具栏/菜单/右键/Tab/可展开区域/弹窗抽屉触发/路由跳转/批量/导入导出/状态流转动作）与第2步 `dynamic.md` 第5节实采**逐项对账**，凡**源码有、动态没采到**的都登记补采：

- **条件可见/可点入口**（`v-if`/`disabled`/三元/权限/feature flag/依赖某字段特殊值或某状态）→ 写进本单元 `requirements.md` 业务规则**说清触发条件**（如"作废按钮：仅 status==5 且有 video:void 权限时可见"），回填 `analyze.conditional_captures`：`target` / `condition`（含特殊值/状态/权限）/ `satisfy_hint`（URL 入参/筛选/选某状态数据/切角色/qa 造数）。
- **普通常显入口但 tracer 漏点/没走到**（无条件、源码挂了事件或调了接口，dynamic 没有）→ 同样回填 `conditional_captures`，`condition`="常显·运行时漏采"、`satisfy_hint`="直接点击该入口、走完整流程"。
- 未采到的**路由跳转页 / 弹窗抽屉** → 回填 `discovered_linked_pages` / `discovered_child_dialogs`（见 §3.5）。
- **不自己跑 playwright**——交编排器第3步收尾 recapture **走完整流程补全**（不只截图，采全该功能真实接口/请求响应/状态/反馈，qa 可提交/造数 R6）；确属 qa 无法构造才报告告知用户。
- 补到运行时证据前为 🟡 推断；源码有、运行时没采又没登记补采 = 🔴 覆盖缺口（`needs-recapture`），**不得静默漏写**。

### 列表空态行依赖（R5 特例：即便源码缺失也必须回填）

列表/表格单元若 `dynamic.md` 标了空态（`empty-state-unresolved`/`row-actions-unverified`/操作列存在但未观察到按钮）：

- **不论前端源码是否可读**都回填一条 `conditional_captures`：`target`=行操作/行跳转/批量可用态等未采项、`condition`=列表至少一行数据、`satisfy_hint`=放宽筛选/换仓库/换日期/选已有/qa 造最小数据。
- 有源码时从表格 `columns` 操作列 `render`、行 `onClick`、批量按钮 `disabled` 条件补出**具体**行操作清单进 `requirements.md`；无源码时按操作列表头 + 截图登记为待补采。
- 行依赖缺口是 🔴 **blocking**（`needs-recapture`），**不是 🟡 推断**——必须补采，不能只靠交付前用户确认（权威定义见 `shared-rules.md` R5，置信度口径见 `yqn-rf-reviewer` 技能下的 `references/confidence-rules.md`）。

## 4. 与 dynamic.md 对照（关键）

- 把前端代码里"动作→接口"的映射与 `dynamic.md` 第7节真实命中接口对照：
  - **接口 appId 不在 `refactor_app_ids`** → **外部接口**（其他系统），列出并记入参/出参 + 前端调用位置。
  - appId 在内、前端代码有、运行时没触发 → `source-only`，补进接口清单（第3步后端分析也要覆盖它）。
  - appId 在内、仅前端有调用、后端无实现 → **外部接口**（列出，记入参/出参 + 前端调用位置）。
  - **运行时抓到、但前端代码里找不到实际调用**（API 封装/请求代码/页面流/schema action 都没有） → **直接丢弃**（权威定义见 `shared-rules.md` R2：不建文档、不写说明；判定以前端源码为准）。
- 校验/联动/显隐：代码是**全集**，dynamic.md 是**采样**；以代码为完整性来源，运行时为实证。

## 顺前端代码一并摘（写进对应 apis/<接口>.md）

- **固定/硬编码入参**：API 封装里拼死的常量参数、query 上恒定的标志位（如 `?ignoreDefaultWarehouseId=true`）。
- **枚举/常量**：下拉/单选的选项常量对象、前端魔法值（如 `deviceBrand.id===3` 才显示某操作）→ **列全所有取值 + 业务含义**，并记**常量所在文件路径 + 常量名**（前端没有 Java 全类名，用文件路径 + 导出名替代）。
- **特殊逻辑**：提交前转换函数（如把表单包成 `{reqModel:{...}}`）、默认值注入、隐式条件。

## 喂给哪些产物

- `requirements.md`：功能点 + **业务规则**（校验/联动/显隐/权限）的完整集合；并提供每个功能单元的 **「按钮 → 接口映射」**（哪个按钮/动作 → 调哪个接口 → 入参/出参字段 → 代码位置），前端这边给"按钮、入参拼装字段、API 封装/调用代码位置"，后端补"出参字段、实现位置/归属"。
- `apis/<接口>.md`：请求字段的前端**约束**（必填/格式/正则）+ **固定参数/特殊逻辑/枚举** 作为契约证据；URL 入参映射规则。
- **校验规则全集 → requirements §3**：把每条校验/联动/显隐/权限写进 `requirements.md` §3；端到端用例 `test-cases.md` 由第2步 tracer 产，第4步 reviewer 据 §3 把缺的反例（每条校验≥1 反例）补进 test-cases。

## 置信度

按 `yqn-rf-reviewer` 技能下的 `references/confidence-rules.md`：reader 脚本/路由直接命中且与运行时一致 = 🟢；仅命名/结构推断或仅单方证据 = 🟡；schema_root/页面目录缺失、定位不到组件 = 🔴。
