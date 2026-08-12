# CatchEnded 节点

## 作用
`catchEnded` 节点标志着 `try / catch / finally` 异常处理结构结束。异常处理分支结束后，流程回到 catch 结构之后的主线节点。

`catchEnded` 必须与 `catchStarted` 成对出现；流程校验应检查数量和结构是否一致。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |

## 脚本作用与编写
无脚本。

## 真实示例

### 示例 1: 结束节点
**节点 JSON**:
```json
{
  "id": "CatchEnded_1CF",
  "type": "catchEnded",
  "name": "",
  "code": "CatchEnded_1CF"
}
```