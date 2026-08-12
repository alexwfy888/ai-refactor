# Lock 节点

## 作用
`lock` 节点用于实现分布式锁。在流程执行期间锁定某些资源（如库存 ID、单据 ID），防止并发冲突。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `inputScriptId`（或 DSL） | 用于计算要加锁的键。 |

## 脚本作用与编写

### 作用
脚本需要返回一个或多个字符串，作为锁键。

### 如何编写 (DSL 脚本)
**脚本**: `Script_3704400585412609.json`

```json
{
  "Object": {
    "lockKeys@expr": "[\"SMALL_SUBMIT_\" + $.request.asnId]"
  }
}
```
**说明**:
返回一个包含锁键的列表，例如 `["SMALL_SUBMIT_12345"]`。
当流程执行到此节点时，会尝试获取这些键对应的分布式锁。如果获取失败，可能会重试或报错。

## 真实示例

### 示例 1: 使用 DSL 加锁
**节点 JSON**:
```json
{
  "id": "Lock_2LD",
  "type": "lock",
  "name": "加锁",
  "parameterBulidType": "dsl",
  "dslBulidData": {
    "dslScriptId": 3704400585412609
  }
}
```
**关联脚本 (Script_3704400585412609.json)**:
```json
{"Object":{"lockKeys@expr":"[\"SMALL_SUBMIT_\" +$.request.asnId]"}}
```
