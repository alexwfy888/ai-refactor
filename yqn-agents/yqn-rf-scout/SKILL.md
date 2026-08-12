---
name: yqn-rf-scout
description: >-
  YQN 重构定位器：给一个前端页面 URL/路由 或 一个后端接口（URL / 路径 / process.id / api 包名 / 业务名），
  快速定位到对应代码，并判定它属于哪一类资产（传统 React / schema 低代码前端 / 低代码前端页面流 /
  传统 Java / 低代码后端流程）。命中后把后续深读交给对应 skill：
  低代码后端用 yqn-api-composer，低代码前端页面流用 yqn-page-flow-reader，schema 前端用 yqn-frontend-logic-reader。
  当用户要"根据 URL/接口找代码""这个页面/接口在哪""定位某条路由或某个 API 的实现"时使用。
---

# YQN 重构定位器（scout）

把一个**前端 URL/路由**或一个**后端接口**，映射到目标业务仓库里真正的代码位置，并判定它属于哪类资产、该交给哪个 skill 继续深读。

定位器**只负责"找到 + 判类 + 交接"**，不做任何深度逻辑分析。本 skill 只内置定位所需的最小脚本；找到代码后，把深读交给对应 skill（用它们各自的脚本，不在本 skill 里跑深读）：

| 资产类别 | 定位方式（本 skill） | 找到后交给谁深读 |
|---|---|---|
| 低代码后端流程（`composer/api`、`composer/process`） | `find_api.py`（URL→process.id）+ `find_flow_dir_by_process_id.py`（id→目录） | `yqn-api-composer` |
| 低代码前端页面流（`composer/page`） | `find_page_by_route.py`（route→`page.json` 目录，精确匹配 `page.path`） | `yqn-page-flow-reader` |
| schema 低代码前端（schema-repo + React 骨架） | `find_page_by_route.py`（route→`pageRouter`→pageId→`schema-configs/<pageId>.json`） | `yqn-frontend-logic-reader` |
| 传统手写 React | `rg`（routes.js / api.ts / src/page） | （直接给路径，无需深读 skill） |
| 传统 Java（Controller/Service/Mapper） | `rg`（路径→Controller→Service→Mapper） | （直接给调用链路径） |

下文约定：

- `<skill_root>`：本 scout skill 目录。定位用到的内置脚本都在 `<skill_root>/scripts/`：
  - `find_api.py` —— 低代码网关 URL → `process.id`（调 ops `/api/apiList`，含 `login` 子命令）
  - `playwright_login.py` —— 弹窗手动登录、抓 cookie（被 `find_api.py login` 调用）
  - `find_flow_dir_by_process_id.py` —— `process.id` → 流程目录（精确匹配 `processDefine.json` 的 `process.id`，零依赖）
  - `find_page_by_route.py` —— 前端 route → 低代码页面（同时覆盖 `composer/page` 的 `page.path` 与 schema-repo 的 `pageRouter→pageId`，零依赖）

  > 本地扫描脚本（`find_flow_dir_by_process_id.py` / `find_page_by_route.py`）都只扫**传入的根目录**，并主动跳过 `node_modules`/`target`/`build` 等重目录，不会扫整个系统；`find_api.py` 只调 ops 接口、不读本地文件。

  其余全部用 `rg` 定位，不依赖 `skills/` 下的其它 skill。本仓库内即 `yqn-agents/yqn-rf-scout`；同步/软链到 `.cursor/skills/yqn-rf-scout` 时等价。
- `<be_repo>`：后端业务仓库根（如 `.../yqn-wms`）。
- `<fe_repo>`：前端 React 骨架根（如 `.../62100`）。
- `<schema_root>`：schema-repo 中该 appId 的项目根（如 `.../schema-repo/projects/62100`）。
- 命令示例统一写 `"$(command -v python3 || command -v python)"`，自动选择可用的 Python 解释器。

## 输入归类（第一步永远先判类型）

先判断输入是"前端"还是"后端"，再判细类。不要凭直觉直接搜，先按下面的特征分流。

### 后端接口的形态

| 输入形态 | 例子 | 大概率类别 |
|---|---|---|
| 低代码网关 URL：含 `/api/call/` | `/api/40081/api/call/yqn_wms/bg/outbound_order/v2/platform_outboud_management_v2` | **低代码后端** |
| 16 位雪花 id | `4274107720743424` | **低代码后端**（process.id） |
| api 包名 / 流程目录名 | `checkOrderRecheck`、`moving_warehouse_task_cancel` | **低代码后端**（packageName） |
| 普通 REST 路径，不含 `/api/call/` | `/wms/inbound/order/detail` | **传统 Java** |
| 纯业务名 | "复核单清点" | 先当线索，两边都搜 |

低代码网关 URL 结构：`/api/<appId>/api/call/<service>/<biz...>/<ver>/<endpoint>`，其中 `<appId>` 是 ops 平台应用号（如 `40081 = yqn-wms`），尾段 `<endpoint>` 是该接口的注册路径片段。

### 前端 URL/路由的形态

| 输入形态 | 例子 | 处理顺序 |
|---|---|---|
| 站点完整 URL | `https://host/management/inventory-exception` | 取出路由路径后按下方顺序定位 |
| 路由路径 | `/recheck`、`/camera-distribution` | 先查 React 骨架 routes，再查 schema-repo，再查 composer/page |

## A. 后端接口 → 代码

### A1. 低代码后端（最常见）

**已知 process.id（雪花）**：用内置脚本精确定位流程目录（按 `processDefine.json` 的 `process.id` 精确匹配，扫 `composer/api` 与 `composer/process`）。

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/find_flow_dir_by_process_id.py "<PROCESS_ID>" "<be_repo>"
# 输出命中的流程目录（含 processDefine.json + req/ + resp/ + script/）；可能多条
```

兜底（脚本不可用时）用 `rg`：

```bash
rg -l "\"id\"\s*:\s*\"?<PROCESS_ID>\"?" <be_repo> --glob 'processDefine.json'
```

**已知 api 包名 / 目录名**：低代码 api 目录就是 `packageName`。

```bash
# 目录名直接匹配（api 与 process 都搜）
fd -t d "^<packageName>$" <be_repo> 2>/dev/null \
  || find <be_repo> -type d -path '*composer/api/<packageName>' -o -type d -path '*composer/process/<packageName>'
# 校验：该目录下应有 processDefine.json + req/ + resp/ + script/
```

**只有低代码网关 URL（含 `/api/call/`）**：URL 尾段与本地 `packageName` 不一定字面相同，本地没有可靠的字面映射——这层映射只在 ops 平台权威可查。用内置 `find_api.py` 解析（URL → process.id → 流程目录），**需要 cookie**：

1. **拿 cookie（首次或失效时）**：直接弹出登录页让用户**手动登录**，登录跳转成功后自动抓取 cookie 并落盘到 `~/.cache/yqn-composer/cookie.txt`，后续命令自动复用。

```bash
# 默认手动模式：弹出 headed 浏览器打开
#   https://passport.iyunquna.com/login?redirect=https%3A%2F%2Fops.iyunquna.com%2Fdevops%2Fhome
# 用户在窗口里自己登录（账号/密码/二次验证），脚本轮询到跳转 ops.iyunquna.com 后自动抓 cookie。
"$(command -v python3 || command -v python)" <skill_root>/scripts/find_api.py login
```

无需向用户索取账号密码——让其在弹出的浏览器里自行登录即可。（如确需无人值守自动登录，可额外传 `--account <工号> --password '<密码>'`。）

> **并行场景注意**：cookie 落盘在共享文件 `~/.cache/yqn-composer/cookie.txt`。多个子代理并行时**绝不各自 `login`**（会弹多个窗、抢写 cookie）；应由上层（如 `yqn-rf-pipeline` 第3步前置）**集中登录一次**，其余只读复用 cookie 跑 `find`。

2. **URL → process.id**：`--app-id` 取 URL 里的 `/api/<appId>/`，`--url` 传网关 URL 或其尾段。

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/find_api.py find \
    --app-id 42070 \
    --url "/api/call/cursor_detail_v1"
# 输出:
#   process.id=5488302480884224
#     name : cusor会话详情
#     path : /cursor_detail_v1
```

底层 POST `https://gw-ops.iyunquna.com/api/42080/api/apiList`（`model.appId` + `model.keyword`，需 cookie）。只浏览不定位时用 `--grep <关键词>` 列候选。

3. **process.id → 流程目录**：拿到 id 后回到本节"已知 process.id"用 `find_flow_dir_by_process_id.py` 定位目录。

定位到流程目录后即完成本 skill 职责，**深读交给 `yqn-api-composer` skill**（用它自己的 `process_edit.py list` / `convert_process_to_ai_md.py`），本 skill 不跑深读。

兜底路径（仅在 ops 不可用时）：

- **前端 api.ts 反查业务名**：`src/config/api.ts` 每个 URL 常量带中文注释，拿业务语义后去后端按关键词 `rg`（结果只能标 🟡）。
- **运行时实证**：交给 tracer 在页面上跑一次，从 Network 看该 URL 实际命中哪个流程。

### A2. 传统 Java（路径不含 `/api/call/`）

按 `路径 → Controller → Service → Mapper/RPC` 逐层下钻：

```bash
# 1) 路径定位 Controller 方法（注意路径可能拆在类级 + 方法级 @RequestMapping）
rg -n "@(RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping)\s*\(.*(inbound/order/detail|order/detail)" <be_repo> --type java -g '!**/composer/**'

# 2) 找不到完整路径时，用尾段 + 类级前缀两段拼
rg -n "@RequestMapping\s*\(\s*\"/wms/inbound" <be_repo> --type java
rg -n "@(Get|Post)Mapping\s*\(\s*\"/detail" <be_repo> --type java

# 3) 顺着方法体找 Service 实现，再找 Mapper
rg -n "class .*ServiceImpl|interface .*Mapper" <be_repo> --type java
```

输出调用链路径：Controller#method → Service(Impl)#method → Mapper.xml / Mapper#method。

## B. 前端 URL/路由 → 代码

先取出路由路径（站点 URL 去掉协议/域名/query），再按以下顺序定位，命中即停。

### B1. 传统手写 React（先查）

```bash
# 路由表里按 path 匹配 → 拿到组件 → import 的 Src/page/<dir>
rg -n "path:\s*'<route>'" <fe_repo>/src/config/routes.js
# 由组件名反查 import 路径
rg -n "import .*<ComponentName>.* from 'Src/page/" <fe_repo>/src/config/routes.js
```

命中后，页面源码在 `<fe_repo>/src/page/<dir>/`；它调用的接口在 `<fe_repo>/src/config/api.ts`（API 常量 + 中文注释）与 `<fe_repo>/src/services/<dir>/`；自定义组件在 `src/custom`、`src/custom-component`、`src/biz-component`、`src/component`。

> 反向桥梁：拿到页面后，用 `src/config/api.ts` 里这个页面用到的 URL 常量，就能直接得到它调用的后端接口（带业务注释），再回到 A 节定位后端代码。

### B2. schema 低代码前端（routes 里查不到时）

在 schema-repo 里按 `pageRouter` 反查 `pageId`，再定位到 schema 配置文件。用内置脚本一步完成（它会精确读 `page-configs/*.json` 的 `pageRouter` 字段，并拼出 `schema-configs/<pageId>.json` 路径，附带是否存在）：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/find_page_by_route.py "<route>" "<schema_root>"
# 命中 schema-page 时输出:
#   {"kind":"schema-page","pageId":"...","page_config":".../page-configs/<x>.json",
#    "schema_config":".../schema-configs/<pageId>.json","schema_config_exists":true}
```

兜底（脚本不可用时）用 `rg`，但注意这是两跳，`rg` 只能完成第一跳：

```bash
# 1) 路由 → 命中文件：page-configs 里哪个文件的 pageRouter 命中该路由
rg -l "\"pageRouter\"\s*:\s*\"<route>\"" <schema_root>/page-configs
# 2) 手动读出该文件的 pageId，schema 主体即 <schema_root>/schema-configs/<pageId>.json
```

命中后，页面入口在 `<schema_root>/page-configs/<x>.json`（`pageRouter → pageId`），UI/行为在 `schema-configs/<pageId>.json`。**深读交给 `yqn-frontend-logic-reader` skill**（用它的 `inspect_frontend_logic.py`），本 skill 不跑深读。

### B3. 低代码前端页面流（composer/page）

当目标是后端内嵌的低代码页面（`*-service/.../com/yqn/framework/composer/page/page_<id>/`）。用内置脚本定位（它精确匹配 `page.json` 顶层的 `page.path`，避开组件里同名 `"path"` 键的误命中，并剪枝 `target/` 等目录）：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/find_page_by_route.py "<route>" "<be_repo>"
# 命中 composer-page 时输出:
#   {"kind":"composer-page","pageId":"page_...","dir":".../composer/page/page_...",
#    "page_json":".../page.json"}
```

兜底（脚本不可用时）用 `rg`，但 `"path"` 键在 `page.json` 里不唯一（组件里也有），需人工确认命中的是顶层 `page.path`：

```bash
rg -l "\"path\"\s*:\s*\"<route>\"" <be_repo> --glob 'page.json'
```

命中后得到 `composer/page/page_<id>/`（含 `page.json` + `flow_*.json`）。**深读交给 `yqn-page-flow-reader` skill**（用它的 `read_page_flow.py`），本 skill 不跑深读。

## 统一定位结果（本 skill 的标准产出）

每个查询输出一条结构化结果，便于编排器消费与交接，不要只在聊天里口述：

```
- query: <原始 URL / 接口 / id / 业务名>
  kind: frontend-url | backend-api
  category: react | schema-frontend | page-flow | java | low-code-backend
  repo: <命中仓库根>
  paths:                       # 命中的关键代码位置（相对仓库根）
    - <path1>
    - <path2>
  handoff: yqn-api-composer | yqn-frontend-logic-reader | yqn-page-flow-reader | (none)
  confidence: 🟢 confirmed | 🟡 inferred | 🔴 gap
  evidence: <命中的脚本/rg 证据，或为何只能推断>
  notes: <跨端桥梁、歧义、需要 ops/runtime 兜底等>
```

`confidence` 口径：

- 🟢 脚本/路由表/processDefine 等**确定性证据**直接命中。
- 🟡 仅靠业务关键词或命名约定推断，未经脚本确认。
- 🔴 本地静态信息不足（如低代码 URL→流程映射只在 ops 平台），需 ops 平台或 runtime（tracer）兜底。

## 准备步：建一次"path 前缀 → 模块/服务"粗索引（可选）

批量定位前，先扫一遍目标仓库建立粗索引，后续查询更快：

- 后端：枚举各模块 `*-rest-provider/.../composer/api` 与 `composer/process` 目录，记录 `packageName ↔ 路径`；记录各模块 `application.properties` 的 `app.id`（= URL 里的 `<appId>`），建立 `appId ↔ 服务仓库` 映射。
- 前端：解析 `src/config/routes.js` 的 `path ↔ 组件 ↔ Src/page/<dir>`；解析 `src/config/api.ts` 的 `常量 ↔ URL ↔ 业务注释`。

索引只是加速线索，**最终命中仍以脚本/路由表/processDefine 等确定性证据为准**。

## 硬约束

- 不修改目标仓库任何源码；定位器只读。
- 不臆造 `process.id` / `packageName` / 路由 / appId；拿不准就降为 🟡/🔴 并说明，或走 ops/runtime 兜底。
- 低代码 URL→流程的映射，本地常常不完整：不要把"业务关键词碰巧命中"当成 🟢；该标 🟡 就标 🟡。
- 命中后只交接，不要在本 skill 里展开深度逻辑分析（那是三个深读 skill 的职责）。
