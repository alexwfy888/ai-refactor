---
name: yqn-page-flow-reader
description: >-
  阅读和讲解 YQN 低代码"前端页面流"资产（`composer/page` 下的 `page.json` + `flow_*.json`）。
  把不可读的 8 位 hex 组件 ID、表达式引用和 flow 节点还原成带标签的可读逻辑流。
  当用户要看懂 / 解释 / 梳理某个 page.json、前端页面流程、组件事件、表单提交逻辑、
  loadData 初始化、低代码页面的接口调用链路时使用。
disable-model-invocation: false
---

# YQN 前端页面流阅读器

YQN 低代码页面资产存放在 `*-service/.../com/yqn/framework/composer/page/<pageId>/` 目录下，
是给 `@yqn/formula-schema-to-react`（`schema-to-react-v2`）转 React 用的源数据，
**不是运行时**。它们对人极不友好：组件全是 8 位 hex ID、逻辑分散在表达式和 flow 文件里。
本 skill 负责把它们读成人能看懂的逻辑流。

> 这是**前端页面流**。后端流程（`composer/api`、`composer/process` 下的 `processDefine.json`）
> 请用 `yqn-api-composer` skill。

## 第一步：永远先跑脚本

不要手动一行行读 `page.json`——它充满 hex ID 交叉引用。先运行零依赖脚本生成可读报告：

```bash
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <page.json 或 page 目录>
```

常用参数：

```bash
# 完整报告(概览/组件/表格列/详情字段/布局树/上下文/事件/订阅/流程)
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <path>

# 跳过最长的布局树(只想看逻辑时推荐)
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <path> --no-layout

# 只看某一部分: summary|components|tables|details|layout|context|events|subscriptions|flows
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <path> --section flows
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <path> --section tables

# 只看某一条流程(自动只输出该流程)
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <path> --flow flow_xxxx

# 跨子页展开: 递归展开 subPage/订阅引用的同级页面(带环检测), N 为层数
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <path> --depth 1
"$(command -v python3 || command -v python)" scripts/read_page_flow.py <path> --section expand --depth 2
```

`<path>` 可以是 `page.json` 文件，也可以是它所在目录（脚本会自动找同目录的 `flow_*.json`）。

## 第二步：按"入口→流程"讲解

读懂逻辑流的正确顺序是**从入口倒推**，不要从布局读起。页面有**两类入口**：

1. 看 `## 事件入口`：组件绑定的事件(click/loadData/search…)各触发哪条 flow——交互起点。
2. 看 `## 订阅 (跨页事件入口)`：本页订阅了哪些**别的页面发布的事件**，收到后跑哪条 flow。
   列表页常订阅各编辑子页的 `pub` 事件来刷新表格——这是跨页联动的关键，容易被漏掉。
3. 看 `## 流程详情`：跟着每条 flow 的步骤树往下走。
4. 看 `## 上下文 / 状态`、`## 表格列`、`## 详情字段`：数据从哪个接口/flow 来，列表/详情展示哪些字段。
5. 需要定位某字段控件时再看 `## 布局结构`。

> 报告里出现 `组件#<id>(未在本页定义)` 表示该表达式引用了一个本页 `components` 里不存在的组件——
> 通常是 schema 里的**悬空引用**（组件被删但 flow 仍引用）或来自内嵌子页面，是有价值的诊断信号，不是脚本错误。

### 跨子页追踪

页面常通过 flow 里的 `subPage` 节点或 `subscriptions` 引用**同级 `page_<id>/` 目录**的其它页面
（如列表页打开编辑/详情抽屉、订阅子页提交事件）。加 `--depth N` 会按层递归展开这些被引用页面，
精简输出其路由/入口事件/流程，自动去重并做环检测（子页 `pub` 回父页不会死循环）。
讲清"列表页点编辑 → 打开哪个子页 → 子页提交调哪个接口 → 通知谁刷新"这种端到端链路时用它。

给用户讲解时，用"入口 → 做了什么 → 调了哪个接口 → 数据流向"的叙事，而不是罗列 JSON。

## 数据模型速查

### page.json 顶层

| key | 含义 |
|-----|------|
| `components` | `{组件id: {componentType, label, value, events, rules...}}`，id 是 8 位 hex |
| `layout` | UI 树：节点为 `{uuid}`(引用组件) / `{slotTarget, children}`(插槽) / `{children}` |
| `context` | 页面状态变量；`from` 描述数据来源(接口/flow/绑定组件) |
| `page` | 页面属性：`name`、`path`（路由）、`type`（`drawer` / `modal`）、`pageProps`（URL / 入参）、`childrenPageIds` / `parentPageIds` |
| `publications` | 本页**对外发布**的事件 |
| `subscriptions` | 本页**订阅**的外部事件：`[{flowId, label, subPageId, subPageName}]`，收到即触发对应 flow（跨页入口）|
| `isForm` / `scene` | 是否表单页 / 场景页 |

组件 `value` 常是表达式（见下），`events` 形如 `{"click":[{"flowId":"flow_xxx"}]}`。
**列表页 Table**：`dataSource` 指向列表数据；列由 layout 树中 `slotTarget:"TableColumns"` 下的 `TableColumn`
节点定义，每列含 `Th`(表头) 和 `Td`(单元格)插槽，单元格 `Text.value = $.current.item.<字段>` 即该列绑定的行字段。

**详情页 Detail**：`slotTarget:"DetailItems"` 下的 `DetailItem` 为每个字段，含 `DetailItemLabel`(标签 Text，
真实文字在其 `value`) 和 `DetailItemControl`(常为 `InfoCard` 包裹的 Text，绑定 `$.component.<detailId>.dataSource.<字段>`)。

### flow_*.json（两种格式，脚本都支持）

文件名去掉 `.json` 即 flowId。每个执行节点：`{ id, data:{ type, params } }`，`data.type` 决定语义。
存在两种容器格式：

- **template 线性格式**：`{ "template": [节点...], "type":"template" }`，数组顺序即执行顺序，
  `if/switch/concurrency` 的分支以 `subFlow` 内联嵌套。
- **图格式 (X6/AntV)**：`{ "schema": { "cells": [...] }, "type":"real" }`，`cells` 里混有节点和
  `shape:"edge"` 的连线，执行顺序由 `source.cell → target.cell` 的边决定（含 `start`/`end` 哨兵节点）。
  脚本会按边做拓扑排序还原顺序、过滤哨兵。只有 `start`/`end` 而无业务节点的为占位空流程。

常见节点 `type`：

| type | 含义 | 关键字段 |
|------|------|----------|
| `callApi` | 调用接口 | `url` / `dataSource.url`、`dataParams[{mainField,desc,value}]` |
| `callLogic` | 内置逻辑 | `logic`(如 `$.logic.component.<id>.validate`、`$.logic.page.close`) |
| `assignment` | 写上下文 | `dataParams[{key,value}]` |
| `if` | 条件 | `expression` + `subFlow.{yes,no}`(各是节点数组) |
| `switch` | 多分支 | `params` 为数组，每项 `{expression, isDefault, subFlow:[]}` |
| `concurrency` | 并发 | `params` 为数组，每项 `{subFlow:[]}` |
| `popMsg`/`popNotice` | 提示 | `content`、`type` |
| `pub` | 发布事件 | `pageId`、`description`/`label`(常用于通知父页面刷新) |
| `subFlows` | 调用子流程(链式) | `flowId`(可能是 `{flowId}` 对象)、`dataParams` |
| `goto` | 跳回节点(循环) | `targetNodeId`、`duration` |
| `subPage`/`setValue`/`redirect`/`download`/`wait` | 子页面/赋值/路由/下载/等待 | 见 `params` |

### 表达式 DSL（以 `$.` 开头）

| 前缀 | 含义 |
|------|------|
| `$.component.<id>.value` / `.dataSource.<字段>` | 组件取值 / 组件数据源字段（脚本会把 `<id>` 还原成「标签」#id） |
| `$.node.<nodeId>.data` | 某 flow 节点的输出 |
| `$.page.<字段>` | 页面上下文，如 `$.page.id`、`$.page.pageType`（`new` / `edit` / `copy`） |
| `$.event.params.<字段>` | 事件参数，如远程搜索的 `keyword` |
| `$.function.<fn>(...)` / `$.bfn.<fn>` | 内置/业务函数，如 `formatDate(...)` |
| `$.logic.<...>` | 内置逻辑动作，如 `$.logic.page.close`、`$.logic.component.<id>.validate` |
| `$.current.item.<字段>` | 表格/循环当前行数据，常见于 `TableColumn` 单元格绑定 |
| `$.context` / `$.scope` / `$.global` | 上下文 / 局部 / 全局取值 |

## 阅读示例（人脸设备新增/编辑页）

脚本输出可直接转成这样的结论：

- **初始化**：`Form` 的 `loadData` 触发 `flow_8fd1…` → `if ['edit','copy'].includes($.page.pageType)` 成立时调
  `face_device_detail` 拿详情，写入 `context.dataSource`；各表单项通过 `←Form.dataSource.<字段>` 回填。
- **提交**：`Button「确定」click` 触发 `flow_c5de…` → 先 `validate` 校验表单 → 调 `face_device_add`
  （把各组件 value、日期经 `formatDate` 格式化后映射为接口字段）→ `popMsg「提交成功！」`
  → `page.close` 关闭抽屉 → `pub` 通知父页面刷新。
- **取消**：`Button「取消」click` → `flow_12b0…` → `page.close`。

## 边界

- 脚本只做"可读化展示"，不修改资产，也不替代 schema-to-react 的代码生成。
- 遇到脚本未专门处理的节点类型，会回退打印其 `params` 里的常见字段；如需精确语义，
  参考 `formula-schema-to-react` 包内的引擎源码 `base/schema-to-react-v2/core/flow/`（`analyzer.js` / `handler.js` / `node-generators/`）。
