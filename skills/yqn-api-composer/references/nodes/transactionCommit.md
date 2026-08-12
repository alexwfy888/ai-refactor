# TransactionCommit 节点

## 作用
`TransactionCommit` 节点用于显式提交当前的数据库事务。通常在 `TransactionBegin` 之后使用，或者在流程结束前确保数据持久化。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |

## 脚本作用与编写
无脚本。仅作为事务控制指令。

## 真实示例

### 示例 1: 标准提交
**节点 JSON**:
```json
{
  "id": "Commit_1",
  "type": "transactionCommit",
  "name": "提交事务",
  "code": "Commit_1"
}
```
