# ComplexGateway 节点

## 作用
`complexGateway`（聚合网关）通常用于同步并行执行的路径。当多个并行分支汇聚到此时，该节点会等待所有分支（或满足特定条件的分支）执行完毕，再继续向下执行。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `code` | 节点编码，用于连接引用。 |

## 脚本作用与编写
通常不需要编写脚本。它的行为由流程引擎控制，用于同步等待。

## 真实示例

### 示例 1: 标准聚合
**节点 JSON**:
```json
{
  "id": "ComplexGateway_bb6ee",
  "type": "complexGateway",
  "name": "聚合网关",
  "code": "ComplexGateway_bb6ee"
}
```

### 示例 2: 并行查询后聚合 (inventory_synchronization)
**场景**: 并行查询仓库和商品信息后，等待两者都完成再继续执行。
**流程结构**:
```
StartEvent → ParallelGateway → Model_1 (查询仓库) → ComplexGateway_300df → Model_2 (查询库位)
                            ↘ Model_13 (查询商品) ↗
```
**节点 JSON**:
```json
{
    "id": "ComplexGateway_300df",
    "type": "complexGateway",
    "name": "聚合网关",
    "diagram": {
        "x": "585",
        "y": "-195",
        "width": "50",
        "height": "50"
    },
    "code": "ComplexGateway_300df"
}
```
**关联连线（入边）**:
```json
{
    "id": "Flow_0nlea3f",
    "type": "sequenceFlow",
    "sourceRef": "Model_1",
    "targetRef": "ComplexGateway_300df"
},
{
    "id": "Flow_xyz789",
    "type": "sequenceFlow",
    "sourceRef": "Model_13",
    "targetRef": "ComplexGateway_300df"
}
```
**关联连线（出边）**:
```json
{
    "id": "Flow_1580ptr",
    "type": "sequenceFlow",
    "sourceRef": "ComplexGateway_300df",
    "targetRef": "Model_2"
}
```
**说明**:
- `ComplexGateway_300df` 等待 `Model_1` 和 `Model_13` 都执行完成。
- 两者完成后，流程继续执行 `Model_2` (查询库位)。
- 后续脚本可以通过 `@YqnResource("Model_1")` 和 `@YqnResource("Model_13")` 访问两个查询的结果。

### 示例 3: 多层并行聚合 (inventory_synchronization)
**场景**: 8 个并行的 BO 构建脚本执行完成后聚合。
**节点 JSON**:
```json
{
    "id": "ComplexGateway_c9644",
    "type": "complexGateway",
    "name": "聚合网关",
    "diagram": {
        "x": "585",
        "y": "1135",
        "width": "50",
        "height": "50"
    },
    "code": "ComplexGateway_c9644"
}
```
**说明**:
- 该聚合网关接收来自 8 个 AssembleTask 节点 (Script_6 ~ Script_13) 的输出。
- 所有脚本执行完成后，流程继续执行 `Script_3` (数据变更)。
- 这是典型的“分叉后汇聚”并行模式。

### 示例 4: 数据库操作后聚合 (inventory_synchronization)
**场景**: 多个 batchInsert/batchUpdate 操作并行执行后聚合。
**节点 JSON**:
```json
{
    "id": "ComplexGateway_71f89",
    "type": "complexGateway",
    "name": "聚合网关",
    "diagram": {
        "x": "585",
        "y": "1815",
        "width": "50",
        "height": "50"
    },
    "code": "ComplexGateway_71f89"
}
```
**说明**:
- 等待多个库存表的 batchInsert 和 batchUpdate 操作完成。
- 完成后继续执行流水记录的批量插入。
