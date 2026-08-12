# Unlock 节点

## 作用
`unlock` 节点用于释放之前由 `lock` 节点获取的分布式锁。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `inputScriptId`（或 DSL） | 用于计算要解锁的键。 |

## 脚本作用与编写

### 作用
脚本返回需要解锁的键列表，通常与 `Lock` 节点的逻辑一致。

### 如何编写 (DSL 脚本)
**脚本**: `Script_3704400994122240.json`

```json
{
  "Object": {
    "lockKeys@expr": "[\"SMALL_SUBMIT_\" + $.request.asnId]"
  }
}
```
**注意**: 仍建议显式配置 `unlock`，并确保解锁键与 `lock` 使用的键一致。是否存在流程结束自动释放能力以引擎行为为准，不应依赖它替代显式解锁。

## 真实示例

### 示例 1: 使用 DSL 解锁
**节点 JSON**:
```json
{
  "id": "Unlock_2LP",
  "type": "unlock",
  "name": "解锁",
  "parameterBulidType": "dsl",
  "dslBulidData": {
    "dslScriptId": 3704400994122240
  }
}
```
**关联脚本 (Script_3704400994122240.json)**:
```json
{"Object":{"lockKeys@expr":"[\"SMALL_SUBMIT_\" +$.request.asnId]"}}
```
