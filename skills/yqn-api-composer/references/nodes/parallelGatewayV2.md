# ParallelGatewayV2 节点

## 作用
`parallelGatewayV2`（并行分叉网关）用于开启并行执行路径，或根据脚本返回值激活多条后续路径。

*注意：并行网关下的所有分支必须配套 [`complexGateway`](complexGateway.md) 聚合。*
*提示：并行网关支持通过脚本决定激活哪些路径，也可以作为简单的并行分叉使用。*

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `scriptId` | (可选) 用于决策的脚本 ID。 |
| `choiceValueDef` | 定义返回值与路径的映射。 |

## 脚本作用与编写

### 作用
如果配置了脚本，脚本可以返回一个状态码或列表，决定哪些后续分支被激活。

### 如何编写 (Java 脚本)

#### 示例: 返回状态列表
**场景**: 根据请求状态返回对应的状态码列表。
**脚本**: `Script_3829458962200064.java`

```java
public class Script_3829458962200064 implements IScript {
    @YqnResource
    private AmrUpdateRequest requestModel;

    @Override
    public List<Integer> run() {
        List<Integer> statusLists = Lists.newArrayList();
        if (null != requestModel.getStatus())
            statusLists.add(requestModel.getStatus());
        else
            statusLists.add(-1);
        return statusLists; // 返回值决定后续走向
    }
}
```
如果没有脚本，通常表示无条件并行执行所有连接的后续节点。

## 真实示例

### 示例 1: 带脚本的多路选择
**节点 JSON**:
```json
{
  "id": "parallelGatewayV2_d9aea",
  "type": "parallelGatewayV2",
  "name": "并行网关",
  "choiceValueDef": "[{\"name\":\"待运输\",\"value\":\"1\"},{\"name\":\"运输中\",\"value\":\"2\"},{\"name\":\"已完成\",\"value\":\"3\",\"id\":1726296626136},{\"name\":\"其它\",\"value\":\"-1\",\"id\":1726296665116},{\"name\":\"取货中\",\"value\":\"5\",\"id\":1726713656452}]",
  "scriptId": 3829458962200064
}
```
**关联脚本 (Script_3829458962200064.java)**:
```java
public class Script_3829458962200064 implements IScript {
    @YqnResource
    private AmrUpdateRequest requestModel;

    @Override
    public List<Integer> run() {
        List<Integer> statusLists = Lists.newArrayList();
        if (null != requestModel.getStatus())
            statusLists.add(requestModel.getStatus());
        else
            statusLists.add(-1);
        return statusLists;
    }
}
```

### 示例 2: 无脚本并行
**节点 JSON**:
```json
{
  "id": "parallelGatewayV2_aeae2",
  "type": "parallelGatewayV2",
  "name": "并行网关",
  "choiceValueDef": "[{\"name\":\"是\",\"value\":\"true\"},{\"name\":\"否\",\"value\":\"false\"}]"
}
```

### 示例 3: 无条件并行分叉 (inventory_synchronization)
**场景**: 流程开始后并行查询仓库和商品信息，无需条件判断。

> 存量流程中可能出现 `id` 前缀为 `parallelGatewayV2_`，但 `type` 为 `parallelGateway` 的情况。以当前 `processDefine.json` 中的真实 `type` 为准。

**节点 JSON**:
```json
{
    "id": "parallelGatewayV2_15964",
    "type": "parallelGateway",
    "name": "并行网关",
    "diagram": {
        "x": "585",
        "y": "-425",
        "width": "50",
        "height": "50"
    },
    "code": "parallelGatewayV2_15964"
}
```
**关联连线（连接定义）**:
```json
{
    "id": "Flow_1tby7qk",
    "type": "sequenceFlow",
    "sourceRef": "parallelGatewayV2_15964",
    "targetRef": "Model_1"
},
{
    "id": "Flow_0abc123",
    "type": "sequenceFlow",
    "sourceRef": "parallelGatewayV2_15964",
    "targetRef": "Model_13"
}
```
**说明**:
- 当 `parallelGateway` 没有 `scriptId` 时，所有从该网关出发的路径都会**并行执行**。
- 上例中，`Model_1` (查询仓库) 和 `Model_13` (查询商品) 会同时执行。
- 使用 `parallelGateway` (无 V2 后缀) 表示标准的无条件并行。
- 使用 `parallelGatewayV2` 表示支持条件脚本的并行网关。

### 示例 4: 多路并行数据处理 (inventory_synchronization)
**场景**: 并行执行多种库存的查询和 BO 集合构建。
**节点 JSON**:
```json
{
    "id": "parallelGatewayV2_06a6c",
    "type": "parallelGatewayV2",
    "name": "并行网关",
    "diagram": {
        "x": "585",
        "y": "865",
        "width": "50",
        "height": "50"
    },
    "code": "parallelGatewayV2_06a6c",
    "choiceValueDef": "[{\"name\":\"是\",\"value\":\"true\"},{\"name\":\"否\",\"value\":\"false\"}]"
}
```
**说明**:
- 该网关后连接了 8 个 AssembleTask 节点 (Script_6 ~ Script_13)，分别构建不同维度的库存 BO 集合。
- 所有 8 个脚本节点并行执行，提高处理效率。
- 执行完成后汇聚到 `ComplexGateway_c9644` 聚合网关。
