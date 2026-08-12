# YQN-Refactor

> YQN-Refactor 工程框架已安装到本项目。

## 使用方法

在聊天中使用对应的流程：

- `/yqn-refactor` — 探索并文档化一个已有系统
- `/yqn-refactor-agents-help` — 查阅当前可用的代理目录

## 激活行为

当用户在消息中单独输入 `/yqn-refactor` 或 `yqn-refactor` 时：

1. 激活位于以下路径的 skill `yqn-refactor`： `.claude/skills/yqn-refactor/SKILL.md`
2. 若未在上述路径找到，尝试 `.agents/skills/yqn-refactor/SKILL.md`
3. 完整阅读 SKILL.md 并严格遵循 YQN-Refactor 指令

## 不可协商的规则

绝不删除、修改或覆盖遗留项目中已存在的文件。
YQN-Refactor **仅**写入 `.yqn-refactor/` 和 `_yqn_refactor_sdd/`。
