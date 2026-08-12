# GeneralDataQueryService 节点

## 作用
通用数据查询节点。通常用于执行标准化的、无需编写特定 Mapper 的通用数据查询操作，或者访问基础数据服务。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `code` / `id` | 节点唯一标识，通常以 `GeneralDataQueryService_` 或类似前缀开头。 |
| `name` | 节点名称，用于描述查询目的。 |
| `objectId` | 平台标准化查询对象或数据模型 ID。 |
| `methodType` | 查询或操作类型，语义由平台查询层定义。 |
| `returnType` | 查询结果类型。 |
| `inputScriptIds` | 入参脚本映射，键为平台方法入参名，值为 `Script_<id>.java` 的数字 ID。 |
| `executeScriptId` | 可选的前置条件脚本；返回 `false` 时跳过当前查询。 |

## 脚本作用与编写
脚本负责组装标准化查询层所需的入参，整体思路与 `model` 节点相近：先用 `inputScriptIds` 返回查询参数，再由平台查询层执行。

与 `model` 的主要区别是：`model` 直接声明 Mapper 全限定名和方法名；`generalDataQueryService` 通过平台对象 ID 与方法类型访问标准化查询能力。补脚本前应先读取真实节点 JSON，确认 `objectId`、`methodType`、`returnType` 和入参键名。

## 真实示例
### 示例 1：标准化列表查询

**节点 JSON**:

```json
{
  "id": "GeneralDataQueryService_1",
  "type": "generalDataQueryService",
  "name": "查询基础数据",
  "objectId": 1234567890,
  "methodType": "list",
  "returnType": "java.util.List",
  "inputScriptIds": {
    "query": 1234567890123456
  },
  "executeScriptId": 1234567890123457
}
```

**关联脚本**:

```java
public class Script_1234567890123456 implements IScript {
    @YqnResource
    private RequestModel requestModel;

    @Override
    public Object run() {
        // 返回平台标准化查询层要求的 query 对象。
        return requestModel.getQuery();
    }
}
```

> 该示例用于说明字段关系；实际字段名、`objectId`、`methodType` 与返回类型必须以当前流程的 `processDefine.json` 为准。
