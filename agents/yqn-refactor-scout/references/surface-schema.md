# Schema — .yqn-refactor/context/surface.json

由侦察员（Scout）生成。供其他代理作为结构化上下文来源使用。

## 完整结构

```json
{
  "generated_at": "2026-04-26T10:00:00Z",
  "project_root": "/项目/路径",
  "languages": [
    { "name": "TypeScript", "extensions": [".ts", ".tsx"], "file_count": 142 },
    { "name": "JavaScript", "extensions": [".js", ".mjs"], "file_count": 23 }
  ],
  "primary_language": "TypeScript",
  "frameworks": [
    { "name": "Next.js", "version": "14.2.0", "source": "package.json" },
    { "name": "Prisma", "version": "5.10.0", "source": "package.json" }
  ],
  "package_manager": "npm",
  "entry_points": [
    { "path": "src/app/layout.tsx", "type": "app_entry" },
    { "path": "src/server.ts", "type": "server_entry" }
  ],
  "config_files": [
    "next.config.js", ".env.example", "tsconfig.json"
  ],
  "ci_cd": [
    ".github/workflows/deploy.yml"
  ],
  "docker": {
    "dockerfile": "Dockerfile",
    "compose": "docker-compose.yml"
  },
  "database_hints": [
    { "path": "prisma/schema.prisma", "type": "prisma_schema" },
    { "path": "prisma/migrations/", "type": "migrations_dir" }
  ],
  "test_framework": "Jest",
  "test_file_count": 47,
  "modules": [
    "auth", "orders", "payments", "users", "notifications"
  ],
  "total_files": 312,
  "organization_suggestion": {
    "granularity": "module",
    "rationale": "顶层目录结构按业务领域组织：auth/、orders/、payments/、users/、notifications/。",
    "signals": [
      { "type": "top_level_domain_folders", "evidence": ["src/auth/", "src/orders/", "src/payments/"] }
    ],
    "features": []
  }
}
```

## 必填字段

`generated_at`、`languages`、`primary_language`、`frameworks`、`entry_points`、`modules`、`organization_suggestion`

## 可选字段

其余字段全部可选；只填写实际探测到的内容。

## `organization_suggestion` 字段

针对该项目 specs 组织方式的建议。由 YQN-Refactor 编排器读取，用于在 specs 组织菜单中预选默认项。

### 子字段

| 字段 | 类型 | 必填 | 说明 |
|-------|------|-------------|-----------|
| `granularity` | string | 是 | 取值之一：`module`、`use-case`、`endpoint`、`hybrid`、`feature`、`custom`。Scout 永远不会建议 `custom`，该值仅来自用户选择。 |
| `rationale` | string | 是 | 一句话说明为何选择该粒度。会作为 Scout 的"理由："出现在菜单中。 |
| `signals` | array | 是 | 触发该建议的检测信号列表。每项含 `type` 与 `evidence`（路径列表）。当走 `feature` 兜底时可为空。 |
| `features` | array | 当 `granularity = "feature"` 时为是 | Scout 探测到的 feature 名称列表。每个名称将作为一级目录。 |

### `granularity` 判定启发式

| 检测到的信号 | 建议 `granularity` |
|-----------------|------------------------|
| 集中式路由（`routes.*`、`urls.py`、`*Controller.cs`、`@RestController`） | `endpoint` |
| 顶层目录使用业务领域名（`auth/`、`orders/`、`payments/`） | `module` |
| 行为驱动的 Gherkin / E2E 规格（`features/*.feature`、BDD 风格 `*.spec.*`） | `use-case` |
| 多种信号权重相近共存 | `hybrid` |
| 没有任何明确的组织信号 | `feature`（兜底，把可识别的内容填入 `features`） |

### 不可变性

首次执行后，编排器把建议的 `granularity` 持久化到 `.yqn-refactor/config.toml` 的 `scout_suggestion` 字段。后续重跑时，Scout 可重新生成 `surface.json`（旧代码可能已变化），但编排器**不会**再去更新 `config.toml` 中的 `scout_suggestion`（参见 specs 组织规约 RF-14）。

## 备注

把本 schema 当作指引：未涉及的字段可省略，但上文列出的必填字段必须保留。
