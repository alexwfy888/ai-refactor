# CatchStarted 节点

## 作用
`catchStarted` 节点标志着 `try / catch / finally` 异常处理结构的开始。当 `try` 分支内流程发生异常时，流程会跳转到与之关联的 `catch` 分支，并按配置执行 `finally` 分支。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `choiceValueDef` | 定义分支类型：`try`、`catch`、`finally`。出边的 `choiceValue` 必须与这些值对应。 |

## 脚本作用与编写
无执行脚本。它是异常处理结构的控制节点。

## 真实示例

### 示例 1: 定义异常处理结构（`Try-Catch-Finally`）
**节点 JSON**:
```json
{
  "id": "CatchStarted_1TG",
  "type": "catchStarted",
  "name": "",
  "choiceValueDef": "[\"{\"name\":\"try\",\"value\":\"try\"},\"{\"name\":\"catch\",\"value\":\"catch\"},\"{\"name\":\"finally\",\"value\":\"finally\"}\"]",
  "code": "CatchStarted_1TG"
}
```
