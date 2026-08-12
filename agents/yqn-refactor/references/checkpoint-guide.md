# Checkpoints 指南 —— .yqn-refactor/state.json

YQN-Refactor 是唯一**写入** state.json 的 Agent。其他 Agent 只读。

## 绝对规则

1. **绝不删除已有字段。** 只新增或更新。
2. **写入前务必先读取文件** —— 其他 Agent 可能已经更新 `checkpoints`。
3. **每完成一个阶段就保存**，而非最后才保存。
4. **遇到上下文溢出时**，立即保存再暂停。

## 各阶段应保存什么

### 进入某阶段时
```json
{
  "phase": "侦察"
}
```

### 某个 Agent 完成时
```json
{
  "checkpoints": {
    "scout": {
      "completed_at": "2026-04-26T10:30:00Z",
      "files": [
        "_yqn_refactor_sdd/inventory.md",
        "_yqn_refactor_sdd/dependencies.md",
        ".yqn-refactor/context/surface.json"
      ]
    }
  }
}
```

### 完整阶段完成时
```json
{
  "phase": "深挖",
  "completed": ["侦察"],
  "pending": ["深挖", "诠释", "生成", "评审"]
}
```

### Archaeologist 部分进度标记
```json
{
  "checkpoints": {
    "archaeologist": {
      "modules_analyzed": ["auth", "orders"],
      "modules_pending": ["payments", "users"]
    }
  }
}
```

## 阶段顺序

```
null → 侦察 → 深挖 → 诠释 → 生成 → 评审
```

切换阶段时：
- 从 `pending` 移除已完成阶段，添加到 `completed`
- 将 `phase` 更新为下一阶段

## 分析进行中的 state.json 示例

```json
{
  "version": "1.0.0",
  "project": "示例系统",
  "user_name": "用户",
  "chat_language": "zh-cn",
  "doc_language": "中文",
  "answer_mode": "chat",
  "output_folder": "_yqn_refactor_sdd",
  "phase": "深挖",
  "completed": ["侦察"],
  "pending": ["深挖", "诠释", "生成", "评审"],
  "checkpoints": {
    "scout": {
      "completed_at": "2026-04-26T10:30:00Z",
      "files": [
        "_yqn_refactor_sdd/inventory.md",
        "_yqn_refactor_sdd/dependencies.md",
        ".yqn-refactor/context/surface.json"
      ]
    },
    "archaeologist": {
      "modules_analyzed": ["auth", "orders"],
      "modules_pending": ["payments", "users"]
    }
  },
  "engines": ["claude-code"],
  "agents": ["yqn-refactor", "yqn-refactor-scout", "yqn-refactor-archaeologist"],
  "created_files": []
}
```

## 上下文溢出的暂停话术

如果上下文即将耗尽，保存当前 checkpoint 并说：

> "[姓名]，为保护上下文我先暂停在这里。所有进度均已保存在 `.yqn-refactor/state.json`。新会话中输入 `yqn-refactor` 即可从断点继续。"
