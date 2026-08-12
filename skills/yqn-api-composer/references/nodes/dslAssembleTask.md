# DslAssembleTask 节点

## 作用
`dslAssembleTask` 节点用于通过 JSON DSL 做数据转换和组装。它是历史遗留节点，新流程禁止新增；仅维护存量 DSL 流程时使用。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `dslBulidData` | 包含 `schemaScriptId` (结构定义), `dslScriptId` (映射逻辑), `classValue` (目标类名)。 |

## 脚本作用与编写

### 作用
DSL 脚本定义了如何把源数据（上下文数据）映射到目标对象字段。

### 如何编写 (JSON DSL)

**脚本**: `Script_2421987229912065.json`

```json
{
  "Object": {
    "code@expr": "$.Model_1.result.code",
    "ownerVO": {
      "id@expr": "$.Model_1.result.ownerVO.id",
      "name@expr": "$.Model_1.result.ownerVO.name"
    },
    "weight@expr": "$.Model_1.result.weight",
    "succes@expr": "true"
  }
}
```
**语法说明**:
*   `Object`: 根节点或嵌套对象。
*   `fieldName@expr`: 指定字段的值来源于表达式。
*   `$.Model_1.result.code`: 平台表达式，访问名为 `Model_1` 的节点执行结果 (`result`) 中的 `code` 字段。
*   `succes@expr`: 示例源自存量 DSL 字段拼写，若新字段可控，不要模仿该拼写。
*   `"true"` / `"1"`: 字面量值。

这种方式比 Java 脚本更轻量，适合纯粹的字段映射。

## 真实示例

### 示例 1: 组装 ResponseModel
**节点 JSON**:
```json
{
  "id": "Dsl_3",
  "type": "dslAssembleTask",
  "name": "DSL数据组装",
  "dslBulidData": {
    "dslScriptId": 2421987229912065,
    "classValue": "com.yqn.framework.composer.api.api_2419603593284608.resp.ResponseModel"
  }
}
```
**关联脚本 (Script_2421987229912065.json)**:
```json
{"Object":{"code@expr":"$.Model_1.result.code","asnCode@expr":"$.Model_2.result.code","containerNo@expr":"$.Model_1.result.containerNo","ownerVO":{"id@expr":"$.Model_1.result.ownerVO.id","code@expr":"$.Model_1.result.ownerVO.code","name@expr":"$.Model_1.result.ownerVO.name"}}}
```

### 示例 2: 简单字段提取
**节点 JSON**:
```json
{
  "id": "Dsl_1",
  "type": "dslAssembleTask",
  "name": "反参",
  "dslBulidData": {
    "dslScriptId": 2455994355568642
  }
}
```
> "反参" 是低代码平台常用缩写，指响应或返回参数组装；正文优先使用"组装响应"。

**关联脚本 (Script_2455994355568642.json)**:
```json
{"Object":{"forkliftId@expr":"$.Model_1.result[0].id"}}
```
