# Schema — .yqn-refactor/context/modules.json

由考古员（Archaeologist）生成。被侦探（Detective）、架构师（Architect）与撰写者（Writer）消费。

## 完整结构

```json
{
  "generated_at": "2026-04-26T11:00:00Z",
  "modules": [
    {
      "name": "auth",
      "path": "src/modules/auth",
      "purpose": "用户身份认证与授权",
      "primary_files": [
        "src/modules/auth/auth.service.ts",
        "src/modules/auth/auth.controller.ts"
      ],
      "functions": [
        {
          "name": "login",
          "file": "src/modules/auth/auth.service.ts",
          "params": ["email: string", "password: string"],
          "returns": "Promise<AuthToken>",
          "confidence": "confirmed"
        }
      ],
      "entities": [
        {
          "name": "User",
          "fields": [
            { "name": "id", "type": "string", "required": true },
            { "name": "email", "type": "string", "required": true },
            { "name": "password_hash", "type": "string", "required": true },
            { "name": "role", "type": "UserRole", "required": true }
          ],
          "confidence": "confirmed"
        }
      ],
      "business_rules": [
        {
          "description": "密码长度至少 8 个字符",
          "location": "src/modules/auth/auth.service.ts:45",
          "confidence": "confirmed"
        }
      ],
      "dependencies": ["users", "notifications"],
      "algorithms": [],
      "complexity": "medium"
    }
  ]
}
```

## 置信度等级

| 取值 | 等价标识 | 含义 |
|-------|-------------|-------------|
| `"confirmed"` | 🟢 | 直接从源代码中提取得到 |
| `"inferred"` | 🟡 | 基于既有模式推断 |
| `"unknown"` | 🔴 | 无法判定 |

## 模块必填字段

`name`、`path`、`purpose`、`primary_files`

## 备注

每分析完一个模块后，先把 checkpoint 写入 `.yqn-refactor/state.json`，再进入下一个。
