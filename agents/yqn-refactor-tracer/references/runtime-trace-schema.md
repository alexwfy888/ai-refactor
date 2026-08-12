# Schema — `<output_folder>/runtime/runtime-trace.json`

由 Tracer（追踪者）生成。记录系统真实运行时的观测结果，供其他代理（Detective、Reviewer、Writer、Visor）作为实证上下文交叉验证。

## 完整结构

```json
{
  "generated_at": "2026-06-23T12:00:00Z",
  "mode": "local",
  "base_url": "http://localhost:3000",
  "environment": "local",
  "authenticated": true,
  "auth_method": "auto",
  "tool": "playwright-cli",
  "coverage": {
    "routes_visited": 18,
    "routes_total_discovered": 21,
    "flows_recorded": 4,
    "interaction_rules_extracted": 12,
    "linkage_controls_observed": 5,
    "blocked_paths": 2,
    "write_operations_authorized": false
  },
  "routes": [
    {
      "url": "/orders",
      "title": "订单列表",
      "purpose": "展示并筛选订单",
      "page_shape": ["list"],
      "unit": "orders",
      "states_observed": ["filled", "empty", "error"],
      "screenshot": "screenshots/orders-list.png",
      "evidence": "observed",
      "confidence": "🟢"
    }
  ],
  "network_contracts": [
    {
      "method": "GET",
      "path": "/api/orders",
      "request_query": { "page": "number", "status": "string" },
      "request_body": null,
      "response_status": 200,
      "response_shape": {
        "data": "Order[]",
        "total": "number",
        "page": "number"
      },
      "observed_on_route": "/orders",
      "confidence": "🟢"
    }
  ],
  "flows": [
    {
      "name": "登录 → 订单列表 → 订单详情",
      "steps": ["/login", "/orders", "/orders/:id"],
      "mermaid_ref": "flows.md#登录到详情",
      "confidence": "🟢"
    }
  ],
  "interactions": [
    {
      "route": "/orders/new",
      "element": "金额输入框",
      "category": "validation",
      "rule": "必填；必须为正数；超过 2 位小数时报错『最多两位小数』",
      "trigger": "blur",
      "evidence_level": "simulated-safe",
      "evidence": "screenshots/orders-new-amount-error.png",
      "static_source": "code-analysis.md#orders (Zod schema)",
      "confidence": "🟢"
    },
    {
      "route": "/orders/new",
      "element": "提交按钮",
      "category": "element_state",
      "rule": "仅当所有必填字段有效时启用，否则置灰",
      "trigger": "form_change",
      "evidence_level": "observed",
      "evidence": "snapshot_diff",
      "static_source": null,
      "confidence": "🟡"
    },
    {
      "route": "/orders/new",
      "element": "客户类型 = 企业",
      "category": "conditional_render",
      "rule": "选择『企业』后额外显示『税号』字段且变为必填",
      "trigger": "change",
      "evidence_level": "observed",
      "evidence": "screenshots/orders-new-company-taxid.png",
      "static_source": null,
      "confidence": "🟢"
    }
  ],
  "linkage_matrix": [
    {
      "route": "/orders",
      "control": "状态筛选下拉",
      "control_type": "dropdown",
      "options_source": {
        "loading": "remote-once",
        "api": "GET /api/dict/order-status",
        "response_path": "data[]",
        "label_field": "name",
        "value_field": "code"
      },
      "options": [
        { "label": "草稿", "value": "draft", "selectable": true, "on_select": "列表按 status=draft 刷新（GET /api/orders?status=draft）" },
        { "label": "已提交", "value": "submitted", "selectable": true, "on_select": "列表刷新；显示『撤回』行操作" }
      ],
      "evidence_level": "simulated-safe",
      "confidence": "🟢"
    }
  ],
  "discrepancies": [
    {
      "type": "inferred_shape_mismatch",
      "description": "code-analysis 推断 /api/orders 返回 Order[]，实际包裹在 { data, total, page } 分页结构中。",
      "static_source": "code-analysis.md#orders",
      "runtime_evidence": "network_contracts[0]",
      "severity": "medium"
    }
  ]
}
```

## 字段说明

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `generated_at` | string | 是 | ISO 8601 时间戳 |
| `mode` | string | 是 | `local`（本地/测试系统）或 `url`（线上认证 URL） |
| `base_url` | string | 是 | 探查的根地址 / 目标 URL |
| `environment` | string | 是 | `local` / `test` / `staging` / `production`（生产仅允许只读观察） |
| `authenticated` | boolean | 是 | 本次会话是否已登录 |
| `auth_method` | string | 否 | `auto`（自动登录）/ `manual`（用户手动登录复用会话）/ `none` |
| `tool` | string | 是 | `playwright-cli`（默认，通过 Tracer 自带的 `playwright_cli.sh` 包装脚本驱动） |
| `coverage` | object | 是 | 覆盖度统计，用于评估结论完整性 |
| `routes` | array | 是 | 实际可达路由/页面，每项含 `page_shape`、`unit`、`evidence`、`confidence` |
| `network_contracts` | array | 是 | 真实接口契约（请求体/响应体已脱敏，只保留结构形状） |
| `flows` | array | 否 | 录制的用户流程 |
| `interactions` | array | 是 | 交互逻辑与业务规则。`category` 取值：`validation`（表单验证）、`conditional_render`（条件显隐）、`element_state`（元素启用/禁用/只读）、`client_calc`（客户端计算/联动）、`feedback`（操作反馈/副作用）、`state_machine`（状态流转）。每项含 `evidence_level`、`evidence` 与 `static_source`（无静态佐证则为 null） |
| `linkage_matrix` | array | 否 | 选项型控件逐项切换观察。每项含 `control_type`、`options_source`（选项数据源接口）、`options[]`（含 `on_select` 联动结果） |
| `discrepancies` | array | 否 | 静态分析与运行时观测的差异清单（`type` 含 `source-only`/`runtime-only`/`conflict`/`inferred_shape_mismatch`） |

## 证据等级 `evidence_level`

标注观测方式，区分"亲手验证"与"只是看到"，并映射到框架置信度：

| 取值 | 含义 | 映射 |
|------|------|------|
| `observed` | 亲自点击/操作并观察到结果 | 🟢 |
| `simulated-safe` | 安全边界内模拟输入/选择，未提交业务变更 | 🟢 |
| `visible` | 页面可见但未执行操作 | 🟡 |
| `inferred` | 从 UI 文本、页面资料或接口推断 | 🟡 |
| `blocked` | 因权限/登录/MFA/数据缺失无法验证 | 🔴 |

## 置信度取值

- `🟢` 直接观测到运行时行为（含截图/网络证据）
- `🟡` 路径/流程未完整覆盖，或仅可见未操作
- `🔴` 系统未运行、无法访问或被阻塞

## 脱敏要求

`request_body`、`response_shape` 只保留**字段名与类型形状**，绝不写入真实业务数据值、token、密码或个人信息。
