# dynamic.md 模板（页面交互逻辑说明）

第2步每个单元（page 或 dialog）产出一篇，写入 `pages/<slug>/dynamic.md`，对标 `vcr-list.md`。**以运行时实证为主**：能跑到的标 `observed/simulated-safe`（🟢），只看到的标 `visible`（🟡），跑不到的标 `blocked`（🔴）。第 7 节"API 与数据流"必须列全真实后端 URL——这是第3步定位代码的依据。**qa 测试环境写操作可点击提交**，§5 操作链路与 §7 接口记录**提交后的真实请求/响应/状态**（标 `observed`，见 `yqn-rf-analyze` 技能下的 `references/shared-rules.md` R6）；生产只读。

> 第2步 tracer 同时产 `pages/<slug>/test-cases.md`（端到端验收用例，格式见 `test-cases-template.md`）：用例本质是 E2E、要靠 playwright 跑，由握有真实链路 + 基线的 tracer 一并产出。

```markdown
# 页面交互逻辑说明

## 1. 页面定位
- URL/路由 / pageId / appId / 页面名称 / 权限·布局
- 证据状态: observed | source-only | blocked
- 证据来源: <截图 / network / 配置文件>

## 2. 页面形态与区域
> **只记主体内容区**；忽略全站共用外壳（最左侧菜单栏、最顶部导航/搜索/用户/语言栏）——每页都一样，不属于本页重构内容。
- 形态: 列表 / 详情 / 表单 / 流程 / 看板 / 地图 / 混合
- 区域: 顶部筛选区 / 主体（表格|表单|详情）/ 工具栏 / 行操作 / 弹窗·抽屉
- 主要数据对象 / 关键容器子体验
- **关联跳转页面清单**（逐个列：`name` 名称 / `trigger` 触发入口 / `navigation_type`=`route|new-tab|same-page` / `url` 或 `url_pattern` / `params[]` / `open_path` / `slug`）→ **回填 `linked_pages`，供编排器二次 fan-out**（每个追加成 `linked-page` 单元，下一波派 tracer 单独采）。例如列表页点击员工姓名进入详情页、点击单号进入详情页。全站菜单、下载中心、外部系统链接不纳入。
- **弹窗 / 抽屉清单**（逐个列：`name` 名称 / `surface_type` 视觉形态：`modal` 或 `drawer` / `surface_evidence` 完整视口截图路径 / `trigger` 触发按钮 / `open_path` 从本层打开它的点击路径 / `slug` 建议子目录名）→ **回填 `child_dialogs`，供编排器二次 fan-out**（每个追加成 dialog 单元，下一波派 tracer 按 `open_path` 打开再采）。`kind:"dialog"` 只是编排器调度类型，不等于视觉弹窗；贴边滑出、主体页面在背后被遮罩压暗、占据一侧或大部分宽度的面板一律记为 `surface_type:"drawer"`，slug 后缀用 `-drawer`，文案写"抽屉"；居中浮层才记为 `surface_type:"modal"`，slug 后缀用 `-dialog`。**`surface_type` 必须由完整视口上下文截图支撑**，截图需保留父页面背景/遮罩、浮层边界、浮层与视口四边关系；若只有浮层主体截图或元素裁剪图，第8节必须记录 `surface_type-evidence-missing`，不能把判定写成已确认。

## 3. 初始化与数据加载
- 触发时机 / 请求·数据来源 / 默认值·URL 入参 / 加载·空·错误态
- **空态处理（列表/表格，R5）**：首屏是否为空（`total=0`/`暂无数据`）；若空，用了哪种只读取数手段（放宽筛选/扩日期/换仓库/翻页）让列表出数据、是否取到；取不到则标 `empty-state-unresolved` 并在第8节登记行依赖补采需求

## 4. 可见控件与数据项
| 区域 | 标签 | 字段/路径 | 控件语义 | 默认值/选项来源 | 联动/校验 |
|---|---|---|---|---|---|

## 5. 操作与交互链路
| 入口 | 条件 | 前端处理 | 接口/动作 | 成功反馈 | 失败/取消 | 刷新/跳转 |
|---|---|---|---|---|---|---|

> **列表/表格必列「行依赖功能」（R5，列表有数据时）**：行操作列每个按钮/链接、行点击跳转(→`linked_pages`)、行操作浮层(→`child_dialogs`)、批量操作勾选后的可用态（**不能只记禁用态**）、行展开/行内编辑。空态取不到数据 → 第8节标 `row-actions-unverified` + 登记补采需求。

## 6. 联动与转换逻辑
- 来源字段 → 触发事件 → 条件/代码片段 → 目标字段/效果
- 校验规则（运行时可见的）

## 7. API 与数据流  ← 第3步定位代码的依据，必须列全
> URL 只记**真正的接口路径**，**去掉每次请求随机生成的噪音参数**（如 `?guid=<uuid>`、`?_t=时间戳`、`traceId` 等）。

| 触发点 | 真实 URL | method | 请求来源(脱敏) | 响应去向(脱敏) | kind(low-code/java) | 证据等级 |
|---|---|---|---|---|---|---|

## 8. 证据缺口与假设
- [ASSUMPTION] / unknown / conflict / blocked
- [surface_type-evidence-missing] <仅有浮层内容区截图/元素截图，缺少完整视口上下文，modal/drawer 判定需补截 `surface-context.png` 后确认>
- [empty-state-unresolved] <列表空态，非破坏取数手段（放宽筛选/扩日期/换仓库/翻页）均未取到数据；需 recapture 取数或 qa 造最小数据，见 R5>
- [row-actions-unverified] <列表空态导致行操作/行跳转/行级浮层/批量可用态未采到，登记补采需求：`target` / `condition`=列表至少一行 / `satisfy_hint`>
```

> **弹窗 / 抽屉 = 编排器调度的子页面单元（不在本篇内自递归）**：本层只把弹窗/抽屉**列进第 2 节清单并回填 `child_dialogs`**；编排器据此追加成 dialog 单元、下一波派独立 tracer 按 `open_path` 打开后，在 `<slug>/<子页面-slug>/` 下产**同结构、自包含**的 `dynamic.md` + `screenshots/`（1~8 节照写）。**每级自包含、不跨目录引用**：父级不引用子级截图、子级也不写回父级，靠目录递归被发现。子页面内 qa 写操作可提交、记提交后真实结果（R6）；仅无法确认 qa（可能是生产）时停在提交前。
> **路由跳转页面 = 独立 linked-page 单元**：本层只把点击后进入独立路由的详情/编辑/子页列进第 2 节清单并回填 `linked_pages`；编排器据此追加成 `linked-page` 单元、下一波派独立 tracer 打开目标 URL 或按 `open_path` 点击进入，在 `pages/<linked-page-slug>/` 下产同结构、自包含的 `dynamic.md` + `screenshots/`。linked-page 不放进父目录，靠 `parent_slug/open_path` 追溯来源。

## 与第3步的衔接

- 第 5 节的操作与交互链路 → **本步**直接写成 `test-cases.md` 的端到端验收场景（qa 写操作可提交、断言提交后真实结果〔R6〕；仅无法确认 qa（可能是生产）时停在提交前标 🟡「未提交·推断」）。
- 第 7 节的真实后端 URL → 第3步用 `scout` 据此定位后端代码（低代码流程 / Java 调用链），并供 compare 阶段做后台契约校验；**test-cases 不展开接口细节，只写自然语言功能描述**。
- 第 4/6 节的控件、校验、联动 → 第3步 `requirements.md` 的功能点与业务规则佐证；其中代码侧完整校验规则全集进 requirements §3，第4步 reviewer 据此把缺的反例补进 test-cases。
- 每个路由跳转页面是**独立 linked-page 单元**：第2步编排器据本篇第2节 `linked_pages` 二次 fan-out、各产 `pages/<linked-page-slug>/dynamic.md` + `test-cases.md`；第3步该单元自己的 analyze 在同目录产 requirements/tables/apis。
- 每个弹窗/抽屉是**独立 dialog 单元**：第2步编排器据本篇第2节 `child_dialogs` 二次 fan-out、各产 `<slug>/<子页面-slug>/dynamic.md` + `test-cases.md`；第3步该单元自己的 analyze 在**同一子目录**产 requirements/tables（apis 按 owner 归属，自包含、不跨目录引用）。
