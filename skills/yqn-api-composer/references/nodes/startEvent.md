# StartEvent 节点

## 作用
`StartEvent` 节点表示流程的开始。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `id` | 节点唯一标识。 |
| `type` | 固定为 `startEvent`。 |
| `code` | 节点编码。 |
| `diagram` | 节点在流程图中的位置和尺寸。 |

## 脚本作用与编写
`StartEvent` 节点本身通常不包含执行脚本，它是流程图的入口点。

## 流程元数据
流程的元数据定义在 `process` 对象中，与 StartEvent 节点配合使用：

```json
{
    "process": {
        "id": "4670972150739456",
        "type": "process",
        "packageName": "inventory_synchronization",
        "requestClassName": "InventorySynchronizationRequest",
        "responseClassName": "InventorySynchronizationResponse",
        "name": "库存同步-子流程（调拨用-无白名单）",
        "desc": "库存同步-子流程"
    }
}
```

| 字段名 | 说明 |
| :--- | :--- |
| `packageName` | 流程包名，用于生成 Java 包路径 `com.yqn.framework.composer.process.<packageName>` |
| `requestClassName` | 请求模型类名，生成在 `req/` 目录下 |
| `responseClassName` | 响应模型类名，生成在 `resp/` 目录下 |
| `name` | 流程名称（中文） |
| `desc` | 流程描述 |

## 真实示例

### 示例 1: 标准开始节点
**节点 JSON**:
```json
{
  "id": "StartEvent_1p6e9s6",
  "type": "startEvent",
  "code": "StartEvent_1p6e9s6",
  "diagram": {
    "x": "592",
    "y": "42",
    "width": "36",
    "height": "36"
  }
}
```

### 示例 2: 带连接的开始节点 (inventory_synchronization)
**场景**: 流程开始后立即进入并行网关。
**节点 JSON**:
```json
{
    "id": "StartEvent_1p6e9s6",
    "type": "startEvent",
    "diagram": {
        "x": "592",
        "y": "-528",
        "width": "36",
        "height": "36"
    },
    "code": "StartEvent_1p6e9s6"
}
```
**关联连线（出边）**:
```json
{
    "id": "Flow_1lffc75",
    "type": "sequenceFlow",
    "code": "Flow_1lffc75",
    "name": "",
    "diagram": [
        {"x": "610", "y": "-492"},
        {"x": "610", "y": "-425"}
    ],
    "sourceRef": "StartEvent_1p6e9s6",
    "targetRef": "parallelGatewayV2_15964"
}
```
**说明**:
- `sourceRef` 指向 `StartEvent` 的 `id`。
- `targetRef` 指向下一个节点（此例为并行网关）。
- `diagram` 数组定义连线的路径点。
