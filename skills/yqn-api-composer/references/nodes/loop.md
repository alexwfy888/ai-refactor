# Loop 节点

## 作用
`loop` 节点用于对集合进行遍历（`foreach`）或执行指定次数的循环（`fori`）。循环体内的节点会被重复执行。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `loopType` | 循环类型：`foreach`（遍历集合）或 `fori`（计数循环）。 |
| `expression` | 指定循环的来源集合。通常是一个表达式，指向前序节点的返回结果。 |
| `classValue` | 集合中元素的类型，例如 `com.yqn.framework.composer.domain.AsnOrder`。 |


## 如何编写循环
loop 需连两条出边：`choiceValue=next` 进入循环体，`choiceValue=end` 退出循环。
例如以下 JSON，`Loop_1XR` 是循环节点，定义了"下一项"和"结束"两条线：
```json
 {
            "id": "Loop_1XR",
            "type": "loop",
            "name": "循环",
            "code": "Loop_1XR",
            "loopType": "foreach",
            "expression": "$.Model_3CZ.result",
            "classValue": "com.yqn.framework.composer.domain.AgentTaskDetail"
  }

{
            "id": "Flow_1nlmmrs",
            "type": "sequenceFlow",
            "code": "Flow_1nlmmrs",
            "sourceRef": "Loop_1XR",
            "targetRef": "ChildProcess_1WY",
            "name": "下一项",
            "choiceValue": "next"
        },
        {
            "id": "Flow_0kjkb1s",
            "type": "sequenceFlow",
            "code": "Flow_0kjkb1s",
            "name": "结束",
            "sourceRef": "Loop_1XR",
            "targetRef": "Script_1CF",
            "choiceValue": "end"
        }
```



## 脚本作用与编写

### 作用
Loop 节点本身通常不需要编写复杂的执行脚本，而是通过 `expression` 字段引用已有的数据。
例如 `$.Script_3` 表示引用名为 `Script_3` 的节点的返回结果（该结果应该是一个 List）。

### 示例配置
*   `loopType`: "foreach"
*   `expression`: "$.Script_3" (引用 Script_3 返回的 List)
*   `classValue`: "com.yqn.framework.composer.domain.AsnOrder" (List 中元素的类型)

循环体内部如何引用当前元素需以引擎上下文约定为准；未确认前不要写死 `loopItem` 这类变量名。

## 真实示例

### 示例 1: 遍历 ASN 列表
**节点 JSON**:
```json
{
  "id": "Loop_2",
  "type": "loop",
  "name": "循环组件",
  "loopType": "foreach",
  "expression": "$.Script_3",
  "classValue": "com.yqn.framework.composer.domain.AsnOrder"
}
```
**说明**:
`$.Script_3` 表达式引用了 `Script_3` 节点的输出结果，该结果应该是一个 `List<AsnOrder>`。

### 示例 2: 遍历 Long 列表
**节点 JSON**:
```json
{
  "id": "Loop_1SX",
  "type": "loop",
  "name": "循环",
  "loopType": "foreach",
  "expression": "$.Script_8BY",
  "classValue": "Long"
}
```
