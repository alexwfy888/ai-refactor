# Schema —— .yqn-refactor/state.json

该文件在多次会话之间持久化完整的分析状态。YQN-Refactor 同时负责读取与写入该文件。

## 完整结构

```json
{
  "version": "1.0.0",
  "project": "项目名称",
  "user_name": "用户姓名",
  "chat_language": "zh-cn",
  "doc_language": "中文",
  "answer_mode": "chat",
  "doc_level": null,
  "output_folder": "_yqn_refactor_sdd",
  "phase": "侦察",
  "completed": ["侦察"],
  "pending": ["深挖", "诠释", "生成", "评审"],
  "engines": ["claude-code"],
  "agents": ["yqn-refactor", "yqn-refactor-scout", "yqn-refactor-archaeologist"],
  "checkpoints": {
    "scout": {
      "completed_at": "2026-04-26T10:00:00Z",
      "files": [
        "_yqn_refactor_sdd/inventory.md",
        "_yqn_refactor_sdd/dependencies.md",
        ".yqn-refactor/context/surface.json"
      ]
    },
    "archaeologist": {
      "completed_at": "2026-04-26T11:00:00Z",
      "modules_analyzed": ["auth", "orders", "payments"],
      "files": [
        "_yqn_refactor_sdd/code-analysis.md",
        "_yqn_refactor_sdd/data-dictionary.md",
        ".yqn-refactor/context/modules.json"
      ]
    }
  },
  "writer_progress": null,
  "created_files": [
    "CLAUDE.md",
    ".agents/skills/yqn-refactor/SKILL.md",
    ".yqn-refactor/state.json",
    ".yqn-refactor/plan.md"
  ]
}
```

## 字段说明

| 字段 | 类型 | 说明 |
|-------|------|-----------|
| `version` | string | 已安装的 YQN-Refactor 版本 |
| `project` | string | 遗留项目名称 |
| `user_name` | string | 用户姓名（用于交互） |
| `chat_language` | string | 交互语言（例：zh-cn、pt-br、en-us） |
| `doc_language` | string | 生成 Spec 的语言（例：中文、English） |
| `answer_mode` | string | 用户回答缺口问题的方式：`chat` 或 `file` |
| `doc_level` | string \| null | 文档生成量：`基础`、`完整` 或 `详尽`。初始为 `null` —— 必须在 Scout 完成后由用户选择填入。 |
| `output_folder` | string | Spec 输出目录（默认：`_yqn_refactor_sdd`） |
| `phase` | string \| null | 当前阶段。`null` = 尚未开始 |
| `completed` | string[] | 已完成阶段 |
| `pending` | string[] | 待执行阶段 |
| `checkpoints` | object | 各 Agent 的完成记录 |
| `engines` | string[] | 已配置的 engine（例：`["claude-code", "codex"]`） |
| `agents` | string[] | 已安装的 Agent |
| `writer_progress` | object \| null | Writer 增量生成进度，用于记录最后完成的 unit 与文件；未运行 Writer 时可为 `null` 或缺失 |
| `created_files` | string[] | YQN-Refactor 创建的全部文件（用于安全卸载） |

## 有效的阶段值

`侦察` → `深挖` → `诠释` → `生成` → `评审`

## 写入规则

切勿删除已有字段，只新增或更新。

## 不应在此写入的内容

Spec 组织决策（粒度、自定义文件夹、Scout 原始建议、选择时间戳）**不**写入 `state.json`。它持久化在 `.yqn-refactor/config.toml` 的 `[specs]` 节，详见 `references/step-03-specs-organization.md`。`state.json` 是 runtime 状态，`config.toml` 才是长期决策。
