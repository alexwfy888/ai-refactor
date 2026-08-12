---
name: yqn-frontend-logic-reader
description: 解析 YQN 前端页面交互逻辑。Use when the user provides a web page URL/route plus a YQN skeleton React source path, schema-repo project path, or ycm parser core path and asks to explain page behavior, frontend interaction logic, schema-driven rendering, filters, tables, forms, buttons, linkage rules, API triggers, state refresh, or how a page works. This skill is the frontend-logic extraction split from yqn-source-to-prd; use it for readable interaction reports instead of PRD/prototype generation.
---

# YQN 前端逻辑阅读器

把“页面地址 + 骨架源码 + schema 源码 + parser 核心代码”还原成人能看懂的前端页面交互逻辑。默认交付物是一个可落盘的 Markdown 交互逻辑文档，不要只把分析结果停留在聊天回复里；如果用户要正式产出 `prd.md`、`technical-detail.md` 和 HTML 原型，再交给 `yqn-source-to-prd`。

## 输入约定

- `target_url`：用户给的网页 URL 或路由路径，例如 `https://.../management/inventory-exception` 或 `/management/inventory-exception`。
- `skeleton_root`：骨架 React 源码根目录，形如 `/Users/.../work/yqn/62100`；参考路径只代表格式，不要硬编码具体 appId。
- `schema_root`：schema 源码根目录，形如 `/Users/.../work/yqn/schema-repo/projects/62100`。
- `parser_root`：项目依赖组件核心代码，形如 `/Users/.../work/yqn/ycm/parser`。

如果用户只给 appId 或 URL，先按常见格式推断路径；推断失败再问用户，不要卡在缺少非关键路径上。`schema_root` 是最关键输入；`skeleton_root` 和 `parser_root` 用于解释自定义组件、运行时行为和组件通用语义。

## 第一步：先跑定位脚本

先用零依赖脚本建立页面证据索引，再决定要读哪些源码文件。优先同时把证据地图写成 Markdown 文件，作为最终文档的中间证据：

```bash
"$(command -v python3 || command -v python)" skills/yqn-frontend-logic-reader/scripts/inspect_frontend_logic.py \
  --url "<target_url_or_route>" \
  --skeleton "<skeleton_root>" \
  --schema "<schema_root>" \
  --parser "<parser_root>" \
  --output "<doc_workspace>/<route_slug>.evidence.md"
```

常用变体：

```bash
# 只靠 schema 定位页面
"$(command -v python3 || command -v python)" skills/yqn-frontend-logic-reader/scripts/inspect_frontend_logic.py --url "/some/route" --schema "<schema_root>"

# 已知 pageId 时直接看页面
"$(command -v python3 || command -v python)" skills/yqn-frontend-logic-reader/scripts/inspect_frontend_logic.py --page-id "<uuid>" --schema "<schema_root>" --skeleton "<skeleton_root>"

# 直接把证据地图落成 markdown 文件
"$(command -v python3 || command -v python)" skills/yqn-frontend-logic-reader/scripts/inspect_frontend_logic.py \
  --url "/some/route" \
  --schema "<schema_root>" \
  --output "docs/frontend-logic/<appId>/<route_slug>.evidence.md"

# 输出更多表格列、源码命中和 snippet 内容
"$(command -v python3 || command -v python)" skills/yqn-frontend-logic-reader/scripts/inspect_frontend_logic.py --url "/some/route" --schema "<schema_root>" --verbose
```

脚本输出只是“证据地图”，不是最终解释。它会给出 pageId、pageRouter、schema 概览、筛选项、列、动作线索、API 线索、linkage 规则、snippet 代码片段、骨架源码命中和建议读取的 parser 文件。

## 默认文档产出

- 默认把最终结果写成 Markdown 文档；如果用户没有指定输出路径，使用当前工作区下的 `docs/frontend-logic/<appId>/<route_slug>.md`。
- 同目录保留一份脚本生成的证据地图：`docs/frontend-logic/<appId>/<route_slug>.evidence.md`。这是中间证据，可与正式文档一起交付，或按用户要求仅展示正式文档。
- `route_slug` 取路由去掉前导 `/` 后，将 `/`、`:` 和空白替换成 `-`；如果没有路由，则用 `pageId`。
- 正式文档模板读取 `references/interaction-logic-template.md`。证据充分时填实；无法确认的地方保留 `[ASSUMPTION]`、`unknown`、`conflict` 或 `blocked`。
- 最终回复优先给出文档路径和 3-5 条关键结论，不要默认把整篇文档全文粘贴到聊天里。

## 第二步：按入口追踪逻辑

不要从文件树或 JSON 顶层机械阅读。按以下顺序还原交互：

1. **URL -> page-configs**：用页面地址匹配 `page-configs/*.json` 的 `pageRouter`，拿到 `pageId`、`pageName`、`authCode`、`pageLayout`。
2. **pageId -> schema-configs**：读取 `schema-configs/<pageId>.json`，先判断页面形态：列表/表格、表单、详情、看板、地图、视频、自定义组件或混合页。
3. **schema.content -> 页面结构**：按 `content` 中的模块解释筛选区、表格列、表单项、详情字段、工具栏、行操作、弹窗/抽屉入口和自定义渲染。
4. **用户动作 -> linkage/snippet/API**：从按钮、行操作、表单提交、筛选搜索、分页排序、选项型控件和联动字段开始，追踪 `linkages/`、`snippets/linkage/`、`snippets/trans/`、schema 中的 `url`/`api`/`componentKey`。
5. **schema -> skeleton 源码**：用 `componentKey`、自定义组件名、API 路径、route、authCode、pageId 到骨架源码中搜索，确认自定义组件、接口封装、转换函数和运行时代码。
6. **组件语义 -> parser 核心**：当 schema 字段含义不清时，再读取 parser 核心代码，例如 `render-component/render/filter.js`、`render-component/render/select.jsx`、`util/linkages/`、`base-component/event-func.js`。
7. **运行时 URL 校验**：如果页面可访问，使用浏览器或 Playwright 观察实际 DOM、Network、弹窗/抽屉和状态变化；源码只能证明可能性，运行时证明实际行为。

解释时按“页面初始化 -> 用户入口 -> 前置校验/联动 -> 请求参数 -> 接口/状态变化 -> 成功/失败反馈 -> 刷新/跳转”的叙事输出，不要只罗列 JSON 字段。

## Schema 重点字段

读取 `references/schema-skeleton-map.md` 了解目录和字段语义；只在需要精确解释 schema 时加载，不要每次都展开。

常见字段速记：

- `page-configs/<pageId>.json`：页面入口元信息，关注 `pageRouter`、`pageName`、`authCode`、`pageLayout`、`pageType`。
- `schema-configs/<pageId>.json`：页面 UI 与行为主体，关注 `schema.page`、`schema.layout`、`schema.content`。
- `content.*.filterConfig`：筛选项；`componentType` 是控件语义，`componentKey` 常对应选项数据源。
- `content.*.columns`：表格列；`type: custom`、`render`、`actions`、`buttons` 通常需要继续追自定义渲染或操作。
- `linkages/*.json`：页面级字段联动，按 `pageId` 关联；关注 `eventType`、`sourceLabel`、`targetLabel`、`type`、`url`、`logic`。
- `snippets/linkage/*.json`：联动执行条件或自定义逻辑，`originalCode` 是核心证据。
- `snippets/trans/*.json`：字段展示/提交转换逻辑。
- `snippets/visualVariable/*.json`：视觉变量或动态展示表达式。
- `component-configs/*.json`：可复用/自定义组件配置；当 schema 出现自定义 `componentKey` 时搜索这里和骨架源码。

## 骨架源码读取策略

骨架源码很大，优先用 `rg` 定位，不要全量打开：

```bash
rg -n "<route>|<pageId>|<authCode>|<componentKey>|<api_path>|<label>" <skeleton_root>/src
```

重点目录：

- `src/config/routes.js`：手写 React 页面路由；低代码 schema 页面可能不在这里，但 URL 冲突或手写覆盖要检查。
- `src/config/api.ts`：接口常量与业务注释。
- `src/custom/`：表格渲染、组件渲染、转换、校验、拦截器和业务 hooks。
- `src/custom-component/`、`src/component/`、`src/biz-component/`：自定义组件实现；用 schema 的 `componentKey`、组件名、文案和 API 路径定位。
- `src/common/schema/`：示例或本地 schema 辅助，不要误当成线上 schema 主源。

如果骨架源码与 schema 冲突：以运行时和 schema 页面配置为页面入口事实，以骨架源码解释自定义组件和运行时实现；把冲突写入“证据缺口/冲突”。

## Parser 核心读取策略

只有当 schema 字段无法直接解释时才读 parser。常见入口：

- 渲染器：`render-component/render/*.jsx|*.tsx|*.js`，解释 `input`、`select`、`filter`、`table`、`modal` 等控件实际行为。
- 联动：`util/linkages/` 和 `base-component/hooks/use-linkages-events.ts`，解释 onChange、显隐、禁用、远程请求、默认值刷新。
- 事件：`base-component/event.js`、`base-component/event-func.js`，解释点击、提交、关闭、跳转、消息提示等通用动作。
- 页面路由/上下文：`base-component/use-page-router.ts`、`base-component/context.ts`、`base-component/hooks/`。

读 parser 时只提炼用户可感知语义，避免把内部 React hook 细节当成产品逻辑。

## 输出格式

最终回复或文档建议使用以下结构；如果用户没有明确要求“只讲一下”，则必须按这个结构写入落盘文档：

```markdown
# 页面交互逻辑说明

## 1. 页面定位
- URL/路由:
- pageId:
- 页面名称:
- 权限/布局:
- 证据来源:

## 2. 页面形态与区域
- 形态:
- 区域:
- 主要数据对象:

## 3. 初始化与数据加载
- 触发时机:
- 请求/数据来源:
- 默认值/URL 入参:
- 加载、空态、错误态:

## 4. 可见控件与数据项
| 区域 | 标签 | 字段/路径 | 控件语义 | 默认值/选项来源 | 联动/校验 |

## 5. 操作与交互链路
| 入口 | 条件 | 前端处理 | 接口/动作 | 成功反馈 | 失败/取消 | 刷新/跳转 |

## 6. 联动与转换逻辑
- source -> event -> condition/snippet -> target/effect

## 7. API 与数据流
| 触发点 | URL/接口键 | 请求来源 | 响应去向 | 备注 |

## 8. 证据缺口与假设
- [ASSUMPTION]/unknown/conflict/blocked:
```

如果用户只要求“讲一下逻辑”，可以简化为入口、页面结构、初始化、操作链路、接口和注意点。

## 与其它 skill 的边界

- `yqn-page-flow-reader`：只用于低代码 composer/page 下 `page.json + flow_*.json` 的低代码页面流；遇到这类资产先用它的脚本。
- `yqn-frontend-logic-reader`：用于 schema-repo + React 骨架 + ycm parser 的前端页面逻辑解释。
