# EndEvent 节点

## 作用
`EndEvent` 节点表示流程的结束。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `id` | 节点唯一标识。 |
| `type` | 固定为 `endEvent`。 |
| `code` | 节点编码。 |
| `diagram` | 节点在流程图中的位置和尺寸。 |

## 脚本作用与编写
`EndEvent` 节点本身通常不包含执行脚本，它标志着流程执行路径的终止。

## 真实示例

### 示例 1: 标准结束节点
**节点 JSON**:
```json
{
  "id": "Event_0xuehwo",
  "type": "endEvent",
  "code": "Event_0xuehwo",
  "diagram": {
    "x": "592",
    "y": "562",
    "width": "36",
    "height": "36"
  }
}
```

### 示例 2: 另一流程中的结束节点
**节点 JSON**:
```json
{
  "id": "EndEvent_70a72",
  "type": "endEvent",
  "code": "EndEvent_70a72"
}
```

### 示例 3: 带入边连接的结束节点 (inventory_synchronization)
**场景**: 流水记录插入完成后，流程结束。
**节点 JSON**:
```json
{
    "id": "Event_0xuehwo",
    "type": "endEvent",
    "diagram": {
        "x": "592",
        "y": "2292",
        "width": "36",
        "height": "36"
    },
    "code": "Event_0xuehwo"
}
```
**关联连线（入边）**:
```json
{
    "id": "Flow_abc123",
    "type": "sequenceFlow",
    "code": "Flow_abc123",
    "sourceRef": "ComplexGateway_d4c1a",
    "targetRef": "Event_0xuehwo"
}
```
**说明**:
- `targetRef` 指向 `EndEvent` 的 `id`。
- `EndEvent` 通常接收来自聚合网关的连接，表示所有并行分支都已完成。

### 流程完整连线示例
**典型的结束流程**:
```
... → Model_22 (新增商品整仓库存流水) → ComplexGateway_d4c1a → EndEvent
... → Model_23 (新增批次整仓库存流水) ↗
... → Model_24 (新增批次库位库存流水) ↗
... → Model_25 (新增商品库位库存流水) ↗
```
**说明**:
- 4 个流水插入操作并行执行。
- `ComplexGateway_d4c1a` 等待所有操作完成。
- 最后连接到 `EndEvent` 结束流程。
