# Schema —— .yqn_refactor_pipeline/state.json

URL 驱动重构 pipeline（4 步版）的持久化状态。**只有主编排器 `yqn-rf-pipeline` 读写**；子代理只读自己被分派的页面，不写状态。

## 完整结构

```json
{
  "version": "2.0.0",
  "project": "yqn-video-62100",
  "user_name": "用户姓名",
  "chat_language": "zh-cn",
  "doc_language": "中文",
  "output_folder": "_yqn_refactor_sdd",
  "max_parallel": 2,
  "table_refactor": "no",
  "refactor_app_ids": ["40081", "40098"],
  "repos": {
    "be_repo": "/abs/path/to/yqn-video",
    "fe_repo": "/abs/path/to/62100",
    "schema_root": "/abs/path/to/schema-repo/projects/62100"
  },
  "runtime": {
    "base_url": "https://test.example.com",
    "env": "qa",
    "login_mode": "manual",
    "auth_states": {
      "test.example.com": {
        "logged_in_at": "2026-06-25T00:00:00Z",
        "state_ref": "<storageState 文件/共享 session 标识>",
        "share_verified": true,
        "fallback_serial_headed": false
      }
    }
  },
  "phase": "dynamic",
  "completed": ["store"],
  "pending": ["dynamic", "analyze", "verify"],
  "pages": [
    {
      "slug": "vcr-list",
      "url": "/vcr/list",
      "kind": "page",
      "surface_type": null,
      "url_pattern": null,
      "params": [],
      "parent_slug": null,
      "open_path": null,
      "dynamic": {
        "status": "done",
        "doc": "pages/vcr-list/dynamic.md",
        "test_cases": "pages/vcr-list/test-cases.md",
        "screenshots": "pages/vcr-list/screenshots/",
        "needs_headed_shot": false,
        "list_empty_state": "resolved-by-data",
        "endpoints": [
          { "url": "/api/40084/yqn_video/video/search", "method": "POST", "trigger": "页面初始化/搜索", "kind": "java", "source": "runtime" }
        ],
        "child_dialogs": [
          { "name": "导入摄像头", "surface_type": "drawer", "trigger": "点击工具栏「导入」按钮", "open_path": "open /vcr/list → 点击工具栏「导入」按钮 → 抽屉打开", "slug": "import-camera-drawer" }
        ],
        "linked_pages": [
          { "name": "录像详情", "trigger": "点击列表「录像名称」", "navigation_type": "route", "url": "/vcr/detail", "url_pattern": "/vcr/detail?id=<id>", "params": ["id"], "open_path": "open /vcr/list → 点击任一录像名称", "slug": "vcr-detail" }
        ]
      },
      "analyze": {
        "status": "pending",
        "files": [],
        "conditional_captures": [
          {
            "target": "「作废」按钮",
            "condition": "订单 status==5（已审核）且当前用户有 video:void 权限",
            "satisfy_hint": "用筛选选一条 status=已审核 的订单；或测试环境造一条审核态订单",
            "status": "pending",
            "shot": null,
            "reason": null,
            "new_endpoints": []
          }
        ],
        "discovered_linked_pages": [],
        "discovered_child_dialogs": []
      },
      "confidence": null
    },
    {
      "slug": "vcr-detail",
      "url": "/vcr/detail",
      "kind": "linked-page",
      "surface_type": null,
      "url_pattern": "/vcr/detail?id=<id>",
      "params": ["id"],
      "parent_slug": "vcr-list",
      "open_path": "open /vcr/list → 点击任一录像名称",
      "dynamic": {
        "status": "pending",
        "doc": "pages/vcr-detail/dynamic.md",
        "test_cases": "pages/vcr-detail/test-cases.md",
        "screenshots": "pages/vcr-detail/screenshots/",
        "needs_headed_shot": false,
        "endpoints": [],
        "child_dialogs": [],
        "linked_pages": []
      },
      "analyze": {
        "status": "pending",
        "files": [],
        "conditional_captures": [],
        "discovered_linked_pages": [],
        "discovered_child_dialogs": []
      },
      "confidence": null
    },
    {
      "slug": "vcr-list/import-camera-drawer",
      "url": null,
      "kind": "dialog",
      "surface_type": "drawer",
      "url_pattern": null,
      "params": [],
      "parent_slug": "vcr-list",
      "open_path": "open /vcr/list → 点击工具栏「导入」按钮 → 抽屉打开",
      "dynamic": {
        "status": "done",
        "doc": "pages/vcr-list/import-camera-drawer/dynamic.md",
        "test_cases": "pages/vcr-list/import-camera-drawer/test-cases.md",
        "screenshots": "pages/vcr-list/import-camera-drawer/screenshots/",
        "needs_headed_shot": false,
        "endpoints": [
          { "url": "/api/40098/api/call/video_camera/nas_camera_import", "method": "POST", "trigger": "导入摄像头-确定（提交）", "kind": "low-code", "source": "runtime" }
        ],
        "child_dialogs": []
      },
      "analyze": {
        "status": "pending",
        "files": [],
        "conditional_captures": [],
        "discovered_linked_pages": [],
        "discovered_child_dialogs": []
      },
      "confidence": null
    }
  ],
  "endpoint_registry": [
    {
      "key": "POST /api/40084/yqn_video/video/search",
      "url": "/api/40084/yqn_video/video/search",
      "method": "POST",
      "kind": "java",
      "app_id": "40084",
      "scope": "shared",
      "used_by": ["vcr-list", "vcr-detail"],
      "owner_slug": "vcr-list",
      "doc_path": "apis/yqn_video-video-search.md"
    },
    {
      "key": "POST /api/40098/api/call/video_camera/nas_camera_import",
      "url": "/api/40098/api/call/video_camera/nas_camera_import",
      "method": "POST",
      "kind": "low-code",
      "app_id": "40098",
      "scope": "exclusive",
      "used_by": ["vcr-list/import-camera-drawer"],
      "owner_slug": "vcr-list/import-camera-drawer",
      "process_id": "5488302480884224",
      "flow_dir": "composer/api/nas_camera_import",
      "doc_path": "pages/vcr-list/import-camera-drawer/apis/video_camera-nas_camera_import.md"
    },
    {
      "key": "POST /api/50001/external/oms/order/sync",
      "url": "/api/50001/external/oms/order/sync",
      "method": "POST",
      "kind": "java",
      "app_id": "50001",
      "scope": "external",
      "used_by": ["vcr-list"],
      "owner_slug": "vcr-list",
      "doc_path": "pages/vcr-list/apis/external-oms-order-sync.md"
    }
  ],
  "barriers": {
    "barrier_dyn": { "reached_at": null, "pages_done": 0, "failures": [] },
    "barrier_code": { "reached_at": null, "pages_done": 0, "failures": [] },
    "barrier_recapture": { "reached_at": null, "captured": 0, "data_unavailable": [] },
    "barrier_verify": { "reached_at": null, "pages_done": 0, "failures": [] }
  },
  "pending_confirmations": [
    {
      "id": "C1",
      "unit": "vcr-list",
      "type": "inferred",
      "category": "needs-user-confirm",
      "topic": "「作废」按钮触发条件",
      "statement": "推断：仅 status==5 且有 video:void 权限时可见（代码 v-if 推断，运行时未造出该状态截图）",
      "evidence": "frontend: VcrList.tsx:142 v-if; runtime: 未截到",
      "status": "pending",
      "user_decision": null
    }
  ],
  "ops_resolve": {
    "logged_in_at": null,
    "cookie_path": "~/.cache/yqn-composer/cookie.txt",
    "resolved": 0,
    "unresolved": []
  },
  "checkpoints": {
    "store": { "completed_at": "2026-06-25T00:00:00Z" }
  },
  "created_files": [
    ".yqn_refactor_pipeline/state.json",
    ".yqn_refactor_pipeline/plan.md"
  ]
}
```

## 字段说明

| 字段 | 类型 | 说明 |
|---|---|---|
| `repos` | object | 三类代码仓库根；缺失项 `null`，对应资产标 🔴 缺口 |
| `max_parallel` | int | 每个 fan-out（tracer/analyze/reviewer 第一段）的并发上限，默认 **2**；页面超过则分批 |
| `table_refactor` | `"yes"`\|`"no"` | 第1步询问用户：重构是否重新设计库表。**test-cases 只写自然语言功能验收、不写接口细节、不写死数据值**；该值只决定验收 compare 是否做"新旧实时数据 diff"（`no` 复用表→可做并跑取数对比；`yes` 重构表→旧数据不可比、只比功能行为，接口契约由 compare 单独校验）。详见 `yqn-rf-analyze` 技能下的 `references/shared-rules.md` R3。随第2步 fan-out 传给 tracer |
| `refactor_app_ids` | string[] | 本次重构覆盖的 appId 列表，**第1步默认自动扫描当前项目**各模块 `*.properties` 的 `app.id`（用户确认可增删）。**外部接口判定主依据**——接口 URL 的 appId（`/api/<appId>/`）不在此列表 → 判为外部接口（其他系统/服务） |
| `runtime` | object | playwright 访问目标：`base_url`、`env`（强制 qa 环境）、`login_mode`（manual/auto）、`auth_states`（第2步前置按业务站域名集中登录后的登录态引用，tracer 复用，不再各自登录） |
| `runtime.auth_states[域名].share_verified` | bool | **登录态共享自检结果**：集中登录导出后，编排器起一个 headless 探针加载该登录态、打开受保护 URL，**未被踢回登录页**即 `true`。`false`→该域降级 |
| `runtime.auth_states[域名].fallback_serial_headed` | bool | `share_verified=false` 时置 `true`：该域名下所有页面**不并行 headless**，改由编排器在**单个 headed 会话里串行**依次采集 |
| `phase` | string\|null | 当前步骤：`null`→未开始 |
| `pages[]` | object[] | **调度单元清单**：用户输入 URL 为 `kind:"page"`；运行时发现的路由跳转详情/子页为 `kind:"linked-page"`；弹窗/抽屉为 `kind:"dialog"`。tracer/analyze/reviewer 每次只处理**一个单元** |
| `pages[].kind` | `"page"`\|`"linked-page"`\|`"dialog"` | 单元类型。`page`=用户输入 URL 页面；`linked-page`=从页面内链接/表格可点击字段跳转出来的独立路由页面；`dialog`=页面内弹窗/抽屉子页面 |
| `pages[].surface_type` | `"modal"`\|`"drawer"`\|null | 视觉形态。`page`/`linked-page` 为 `null`；`dialog` 从父单元 `dynamic.child_dialogs[].surface_type` 继承。用于原型/对比/展示时区分居中弹窗与贴边抽屉 |
| `pages[].slug` | string | 单元目录（相对 `pages/`）。`page`：`62100-home`；`linked-page`：`62100-home-detail` 或按目标路由生成的 `vcr-detail`；`dialog`：`62100-home/import-camera-drawer`（父 slug + 子页面 slug，天然递归） |
| `pages[].url` | string\|null | 可直接打开的页面路径。`page` 为用户输入 URL；`linked-page` 为已知目标路径或路由基路径（若必须从来源页带真实参数进入，可为 `null`，使用 `url_pattern/open_path`）；`dialog` 为 `null` |
| `pages[].url_pattern` | string\|null | linked-page 的参数化路由模式（如 `/rms/employee/detail?id=<id>`），用于去重和 compare/rebuild 的入口映射；`page`/`dialog` 默认为 `null` |
| `pages[].params` | string[] | linked-page 路由依赖的动态参数名（如 `["id"]`、`["employeeId"]`）。直接打开 URL 不需要动态参数时为空数组 |
| `pages[].parent_slug` | string\|null | 发现来源。`page` 为 `null`；`linked-page` 为发现它的列表/入口页 slug；`dialog` 为父单元 slug |
| `pages[].open_path` | string\|null | 打开路径。`linked-page` 记录「打开来源页 → 点击链接/姓名/编号」；`dialog` 记录「打开父页 → 点开弹窗/抽屉」；用户输入的 `page` 为 `null` |
| `pages[].dynamic.doc` | string | 第2步 tracer 产的 `dynamic.md` 路径 |
| `pages[].dynamic.test_cases` | string | **第2步 tracer 产的 `test-cases.md` 路径**（端到端验收用例，与 dynamic 同步产出；第4步 reviewer 据 requirements §3 补反例） |
| `pages[].dynamic.needs_headed_shot` | bool | headless 渲染不全（地图/canvas/图表/懒加载等），需第2步收尾的串行 headed 补截；默认 `false` |
| `pages[].dynamic.list_empty_state` | `"resolved-by-data"`\|`"resolved-by-widen"`\|`"unresolved"`\|null | **列表/表格空态处理结果（见 `yqn-rf-analyze` 技能下的 `references/shared-rules.md` R5）**：本就有数据=`resolved-by-data`；放宽筛选/换日期/换仓库后出数据=`resolved-by-widen`；非破坏手段都取不到=`unresolved`（编排器据此在第3步收尾 recapture 取数/造数补行依赖功能）。非列表单元为 `null` |
| `pages[].dynamic.endpoints[]` | object[] | **tracer 采到的原始运行时接口**：`url`(去噪)/`method`/`trigger`/`kind`/`source`(runtime\|source-only)。**不在此存 `process_id`/`flow_dir`**——低代码解析结果统一落在 `endpoint_registry`（去重后只解析一次）。接口归属"实际触发它的那个单元"：linked-page 里触发的接口归 linked-page，弹窗/抽屉里触发的接口归 dialog，不归父页 |
| `pages[].dynamic.child_dialogs[]` | object[] | 本单元采集中**发现的弹窗/抽屉**（`name`/`surface_type`=`modal|drawer`/`trigger`/`open_path`/`slug`）。编排器据此把每个追加为新的 `dialog` 单元（带 `open_path`）并安排下一波 fan-out（直到无新弹窗/抽屉）。注意 `kind:"dialog"` 是调度类型，`surface_type` 才是视觉形态；贴边滑出的大面板用 `drawer` 和 `-drawer` slug，居中浮层用 `modal` 和 `-dialog` slug。 |
| `pages[].dynamic.linked_pages[]` | object[] | 本单元采集中发现的**路由跳转页面**（如点击表格姓名/编号/标题进入详情页），字段：`name`/`trigger`/`navigation_type`=`route|new-tab|same-page`/`url` 或 `url_pattern`/`params[]`/`open_path`/`slug`。编排器据此追加新的 `kind:"linked-page"` 单元并单独 fan-out；去重优先按规范化后的 `url_pattern`/`url`，再按 `slug`；若只是外链或全局导航，不纳入 |
| `endpoint_registry[]` | object[] | **第3步前置由编排器构建的全局接口登记表**（去重所有单元 endpoints，按 `key=method+url`）。是「外部判定 + 低代码批量解析(`process_id`/`flow_dir` 只存这里) + 跨页去重」的唯一依据。**仅覆盖第2步运行时命中的接口**；analyze 阶段前端静态发现的 `source-only` 接口不在此表（处理见下注） |
| `endpoint_registry[].scope` | `"external"`\|`"shared"`\|`"exclusive"` | `external`=appId 不在 `refactor_app_ids`；`shared`=本项目接口且 `used_by≥2` 单元；`exclusive`=本项目接口且仅 1 单元用 |
| `endpoint_registry[].used_by` | string[] | 用到此接口的单元 slug 列表 |
| `endpoint_registry[].owner_slug` | string | **去重 owner**：负责产出该接口 `apis/*.md` 的单元。规则——`used_by` 中按 slug 升序取第一个（确定性、无竞态） |
| `endpoint_registry[].doc_path` | string | 该接口文档落点：`exclusive`/`external`→owner 单元的 `pages/<owner>/apis/<接口>.md`；`shared`→**全局** `apis/<接口>.md`。非 owner 单元只**按名引用**此路径，不重复产文档 |
| `ops_resolve` | object | 第3步前置：ops 集中登录时间、cookie 路径、批量解析低代码 URL 的统计（`resolved` 数 / `unresolved` 清单），并入 `barrier-dyn` 之后执行 |
| `pages[].analyze.files[]` | string[] | 第3步产出的产物相对路径：requirements/tables + 本单元 owner 的接口篇（独占→`pages/<slug>/apis/<x>.md`，shared→全局 `apis/<x>.md`） |
| `pages[].analyze.conditional_captures[]` | object[] | **条件可见/可点的入口**（analyze 读源码发现、运行时没截到的）：`target`（按钮/区域）/`condition`（出现或可点的条件，含特殊值/状态/权限）/`satisfy_hint`（如何满足：URL 入参·筛选·选已有数据·切角色·测试造数）/`status`(pending\|captured\|data-unavailable)/`shot`（补采截图路径）/`reason`（造不出数据时的原因）/`new_endpoints[]`（补采中新增触发的真实业务接口）。第3步收尾"条件补采"据此逐项处理；有 `new_endpoints` 时必须走 recapture registry delta + targeted analyze 后才能进 verify。**列表空态行依赖缺口（R5）也用本字段承载**：analyze 据 dynamic 空态回填 `target`=行操作/行跳转/批量可用态、`condition`=列表至少一行数据、`satisfy_hint`=放宽筛选/换仓库/qa造数，属 `needs-recapture` 必须补采 |
| `pages[].analyze.discovered_linked_pages[]` | object[] | analyze 静态读前端代码发现、但第2步运行时没采到的路由跳转页入口（`name`/`trigger`/`navigation_type`/`url|url_pattern`/`params[]`/`open_path`/`slug`/`evidence`）。编排器在 barrier-code 后去重追加为新的 `linked-page` 单元，回到 tracer/analyze 小循环补齐产物 |
| `pages[].analyze.discovered_child_dialogs[]` | object[] | analyze 静态读前端代码发现、但第2步运行时没采到的弹窗/抽屉入口（`name`/`surface_type`/`trigger`/`open_path`/`slug`/`evidence`）。编排器在 barrier-code 后去重追加为新的 `dialog` 单元，回到 tracer/analyze 小循环补齐产物 |
| `barriers` | object | `barrier_dyn`（动态完成）、`barrier_code`（代码分析完成）、`barrier_recapture`（条件补采完成；`data_unavailable` 记造不出数据的项）、`barrier_verify`（逐页校验完成）；`failures` 记失败单元 |
| `pending_confirmations[]` | object[] | **交付前待处理项**：`id`/`unit`/`type`(inferred\|conflict\|data-unavailable)/**`category`**(needs-recapture\|needs-user-confirm)/`topic`/`statement`（结论）/`evidence`（证据来源）/`status`(pending\|confirmed\|rejected\|corrected)/`user_decision`（用户结论，回写文档）。**分流（R5）**：`needs-recapture`（功能缺口，尤其列表行依赖空态）先回 recapture 取数/造数补采、**不在 confirm 问用户**；`needs-user-confirm`（🟡 推断 / 未解冲突 / 确属无法造数的 data-unavailable）交付前逐条确认 |
| `checkpoints` | object | 各步骤完成记录，用于断点恢复 |

## 有效的 `phase` 值

`store`（收集）→ `dynamic`（动态分析）→ `analyze`（代码分析）→ `recapture`（条件补采，第3步收尾）→ `verify`（校验修正）→ `confirm`（推断确认，交付前人在回路）

## 写入规则

- 只新增/更新字段，绝不删除已有字段。
- 状态只由主编排器在 barrier 与步骤边界统一写入；子代理不写。
- **调度单元 = `pages[]` 全部条目**（page + linked-page + dialog）。tracer/analyze/reviewer 第一段都按单元 fan-out，并发≤`max_parallel`。linked-page 与 dialog 单元由第2步分波发现后追加。
- **跨页接口去重**：第3步前置建 `endpoint_registry`，每个本项目接口选一个 `owner_slug`，**只 owner 单元产 `apis/*.md`**（`shared`→全局 `apis/`、`exclusive`→owner 页 `apis/`）；其余单元在 `requirements.md` 按名引用，不重复深挖。
- **`source-only` 接口（registry 未覆盖）**：analyze 阶段读前端代码才发现、运行时没命中的接口，**默认按 `exclusive` 在本单元 `apis/` 产文档**（registry 里没有它的 owner 归属）。若多个单元都静态发现同一接口 → 各自先产，**第4步第二段 reviewer 按 `key` 检测重复并合并去重**（保留信息最全的一份，其余改为按名引用）。
