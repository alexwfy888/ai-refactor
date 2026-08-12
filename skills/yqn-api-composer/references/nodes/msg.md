# Msg 节点

## 作用
Msg 节点用于发送 MQ（消息队列）消息。通常用于触发异步事件，如订单创建、状态变更等。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `connection` | MQ 连接名称，例如 `yqnc_wms`。 |
| `exchange` | 消息交换机，例如 `40081_wms_exchange`。 |
| `routingKey` | 路由键，例如 `wms.asnOrder.create`。 |
| `scriptId` | 用于构建消息体（Payload）的脚本 ID。 |
| `enableAfterCommit` | 是否在事务提交后发送（`true` / `false`）。 |
| `modelId` | MQ 模型在 ops 平台的注册 ID，建议通过 `/mq/model/list` 在线获取。 |
| `modelName` | MQ 模型名称，例如 `过会状态通知业务需求`。 |

## 脚本作用与编写

### 作用
脚本负责构建并返回要发送的消息对象（DTO）。

优先返回 MQ 模型对应的真实类型；若节点上已有 `modelName` / `modelId`，应先解析该模型的 `classPath`，不要直接把 `run()` 写成 `Object`。

### 如何编写 (Java 脚本)

脚本类需实现 `com.yqn.framework.composer.language.annotation.IScript` 接口。

#### 示例: 构建消息 DTO
**场景**: 发送 ASN 创建事件。
**脚本**: `Script_2828109808159232.java`

```java
public class Script_2828109808159232 implements IScript {
    @YqnResource("Model_7.request")
    private com.yqn.framework.composer.domain.AsnOrder asnOrder; // 获取上下文数据

    @Override
    public AsnOrderCreateDTO run() {
        AsnOrderCreateDTO param = new AsnOrderCreateDTO();
        param.setId(asnOrder.getId());
        return param;
    }
}
```
**关键点**: 返回的对象类型必须与 MQ 消费者预期的消息格式一致。

## 真实示例

### 示例 1: ASN 创建事件
**节点 JSON**:
```json
{
  "id": "Msg_1",
  "type": "msg",
  "name": "消息发送",
  "connection": "yqnc_wms",
  "exchange": "40081_wms_exchange",
  "routingKey": "wms.asnOrder.create",
  "scriptId": 2828109808159232,
  "enableAfterCommit": true
}
```
**关联脚本**: (如上所示 `Script_2828109808159232.java`)

### 示例 2: 入库单更新事件
**节点 JSON**:
```json
{
  "id": "Msg_1",
  "type": "msg",
  "name": "消息发送",
  "connection": "yqnc_wms",
  "exchange": "40081_wms_exchange",
  "routingKey": "wms.inboundOrder.update",
  "scriptId": 2677292329636864,
  "enableAfterCommit": true
}
```
**关联脚本 (Script_2677292329636864.java)**:
```java
public class Script_2677292329636864 implements IScript {
    @YqnResource("Model_1.request")
    private com.yqn.framework.composer.domain.InboundOrder inboundOrder;

    @Override
    public InboundOrderUpdateDTO run() {
        InboundOrderUpdateDTO param = new InboundOrderUpdateDTO();
        param.setInboundOrderIdList(Lists.newArrayList(inboundOrder.getId()));
        return param;
    }
}
```
