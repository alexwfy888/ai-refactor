# TransactionBegin 节点

## 作用
`transactionBegin` 节点用于开启一个新的数据库事务。在此节点之后的操作将处于该事务中；应与 `transactionCommit` 显式配对，未提交时的行为以引擎为准。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |

## 脚本作用与编写
无脚本。

## 真实示例

### 示例 1: 标准开启事务
**节点 JSON**:
```json
{
  "id": "Begin_1",
  "type": "transactionBegin",
  "name": "开启事务",
  "code": "Begin_1"
}
```
