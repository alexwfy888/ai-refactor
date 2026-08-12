# ServiceTask 节点

## 作用
ServiceTask 节点用于调用外部或内部的 HTTP/RPC 服务。它是流程编排中与外部系统集成的关键节点，支持调用其他应用提供的 RESTful API 或 RPC 接口。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `id` | 节点唯一标识。 |
| `type` | 固定为 `serviceTask`。 |
| `name` | 节点名称，描述调用的服务功能。 |
| `code` | 节点编码。 |
| `methodObj` | 描述被调用服务的详细信息对象。 |
| `methodObj.appName` | 目标应用名称（如"用户中台"、"库存服务"）。 |
| `methodObj.name` | 服务接口的功能名称。 |
| `methodObj.path` | 服务接口的 URL 路径（如 `/api/v1/user/query`）。 |
| `methodObj.dependencyReqClassName` | 请求参数的完整类名。 |
| `methodObj.dependencyRespClassName` | 响应结果的完整类名。 |
| `parameterBulidType` | 参数构建方式：`input` (Java 脚本) 或 `dsl` (JSON 配置)。 |
| `inputScriptId` | 当类型为 `input` 时，用于构建请求参数的脚本 ID。 |
| `dslBulidData` | 当类型为 `dsl` 时，包含 DSL 脚本配置。 |
| `dslBulidData.dslScriptId` | DSL 脚本的 ID。 |
| `dslBulidData.schemaScriptId` | Schema 定义脚本的 ID。 |
| `dslBulidData.tempDtoId` | 临时 DTO 类的 ID。 |
| `executeScriptId` | (可选) 条件判断脚本，返回布尔值以决定是否执行此服务调用。 |
| `assertScriptId` | (可选) 响应结果断言脚本，用于验证返回结果是否符合预期。 |
| `ignoreError` | 是否忽略调用错误（默认 false），true 时即使调用失败流程仍继续。 |
| `timeout` | 超时时间（毫秒），默认通常为 30000ms (30秒)。 |


## 脚本作用与编写

### 作用
ServiceTask 的脚本主要用于构建服务调用的请求参数。脚本需要返回与 `methodObj.dependencyReqClassName` 定义的请求类型相匹配的对象。

### 如何编写 (Java 脚本)

#### 脚本模板
```java
package com.yqn.framework.composer.api.<api_name>.script;

import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.YqnResource;
// 导入请求参数类型
import <依赖服务的请求类>;

public class Script_XXXXX implements IScript {
    @YqnResource
    private Context context;
    
    @YqnResource
    private <RequestModel> requestModel;  // 当前流程的请求参数
    
    @YqnResource("NodeId")
    private <SomeType> nodeResult;  // 引用前序节点的输出
    
    @Override
    public <依赖服务的请求类> run() {
        <依赖服务的请求类> param = new <依赖服务的请求类>();
        // 从上下文中提取数据，填充请求参数
        param.setSomeField(requestModel.getSomeValue());
        param.setAnotherField(nodeResult.getAnotherValue());
        return param;
    }
}
```

#### 条件执行脚本 (executeScriptId)
**场景**: 只有当满足特定条件时才执行此 ServiceTask。
**返回值**: 布尔值，`true` 表示执行，`false` 表示跳过。

```java
public class Script_XXXXX implements IScript {
    @YqnResource
    private Context context;
    
    @YqnResource("Model_1")
    private SomeType previousResult;
    
    @Override
    public Boolean run() {
        // 返回 true 表示执行此 ServiceTask，false 则跳过
        return someCondition;
    }
}
```

### 如何编写 (DSL 脚本)
**场景**: 简单的参数映射或常量填充，不需要复杂逻辑。

```json
{
  "Object": {
    "isActive@expr": "1",
    "key@expr": "\"businessType\"",
    "page@expr": "1",
    "size@expr": "100"
  }
}
```

**DSL 语法说明**:
- `Object`: 构建一个对象。
- `key@expr`: 字段名 + `@expr` 后缀，表示该字段使用表达式赋值。
- 表达式类型:
  - 字符串常量: `"\"text\""` (需要双重引号)
  - 数字常量: `1` 或 `123`
  - 引用前序节点: `"$.NodeId.result.fieldName"`
  - 数组: `"[$.Model_1.result.id, $.Model_2.result.id]"`
  
**DSL 示例 - 从前序节点获取数据**:
```json
{
  "Object": {
    "warehouseId@expr": "$.Model_1.result.id",
    "skuIds@expr": "[$.Model_2.result[*].skuId]",
    "operatorName@expr": "$.requestModel.operatorName",
    "isActive@expr": "true"
  }
}
```
**说明**:
- `$.Model_1.result.id`: 引用 Model_1 节点返回结果中的 `id` 字段。
- `[$.Model_2.result[*].skuId]`: 从 Model_2 返回的列表中提取所有 `skuId` 字段，构建数组。
- `$.requestModel.operatorName`: 引用当前流程请求参数中的 `operatorName` 字段。

## 真实示例

### 示例: 使用 Java 脚本调用用户中台

**来源**: `api_2419603593284608` - 入库单详情

**节点 JSON** (`Http_1`):
```json
{
    "id": "Http_1",
    "type": "serviceTask",
    "name": "通过身份ids获取身份信息",
    "diagram": {
        "x": "560",
        "y": "580",
        "width": "100",
        "height": "80"
    },
    "code": "Http_1",
    "parameterBulidType": "input",
    "inputScriptId": 2724974181763584,
    "dslBulidData": {
        "schemaScriptId": 2724974181796352,
        "dslScriptId": 2724974181796354,
        "tempDtoId": 2724974181796353
    },
    "executeScriptId": 2730414148307456,
    "methodObj": {
        "appId": "40088",
        "appName": "用户中台",
        "applicationCode": "user-center-wms",
        "name": "通过身份ids获取身份信息",
        "path": "/user_center/identity/v2/get_by_ids",
        "dependencyReqClassName": "com.yqn.model.request.IdsParam",
        "dependencyRespClassName": "java.util.List<com.yqn.center.user.dto.identity.IdentityDTO>",
        "groupId": "com.yqn.center",
        "artifactId": "user-center-wms-api",
        "businessDomain": "用户"
    }
}
```

**inputScriptId 脚本** (`Script_2724974181763584.java`) - 构建请求参数:
```java
package com.yqn.framework.composer.api.api_2419603593284608.script;

import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.language.annotation.YqnResource;
import com.yqn.model.request.IdsParam;
import org.apache.commons.lang.StringUtils;

import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;

public class Script_2724974181763584 implements IScript {
    @YqnResource
    private Context context;

    @YqnResource("Model_1")
    private com.yqn.framework.composer.domain.InboundOrder inboundOrder;    //查询入库单

    @Override
    public IdsParam run() {
        IdsParam idsParam = new IdsParam();
        // 从入库单的 shelfUserId 字段（逗号分隔的 ID 字符串）提取用户身份 ID 列表
        List<Long> userIdList = Arrays.stream(inboundOrder.getShelfUserId().split(","))
                .filter(StringUtils::isNotBlank)
                .distinct()
                .map(Long::valueOf)
                .collect(Collectors.toList());
        idsParam.setIds(userIdList);
        idsParam.setIsActive(1);
        return idsParam;
    }
}
```

**executeScriptId 脚本** (`Script_2730414148307456.java`) - 条件判断（仅当有用户 ID 时执行）:
```java
package com.yqn.framework.composer.api.api_2419603593284608.script;

import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.YqnResource;
import cn.hutool.core.util.StrUtil;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang.StringUtils;

import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

public class Script_2730414148307456 implements IScript {
    @YqnResource
    private Context context;

    @YqnResource("Model_1")
    private com.yqn.framework.composer.domain.InboundOrder inboundOrder; // 查询入库单

    @Override
    public Boolean run() {
        // 解析 shelfUserId，只有当存在有效的用户 ID 时才执行 ServiceTask
        List<Long> userIdList = Arrays
                .stream(Optional.ofNullable(inboundOrder.getShelfUserId())
                        .filter(StrUtil::isNotBlank)
                        .orElse("")
                        .split(","))
                .filter(StringUtils::isNotBlank)
                .distinct()
                .map(Long::valueOf)
                .collect(Collectors.toList());
        return CollectionUtils.isNotEmpty(userIdList);
    }
}
```

**dslScriptId 脚本** (`Script_2724974181796354.json`) - DSL 备用配置:
```json
{"Object":{"isActive@expr":"1"}}
```

**后续节点使用返回结果**:
```java
// 在后续 AssembleTask 中可以通过 @YqnResource 获取服务调用结果
@YqnResource("Http_1")
private java.util.List<com.yqn.center.user.dto.identity.IdentityDTO> identityList;
```

## 最佳实践

### 1. 参数构建选择
- **简单映射/常量**: 使用 DSL，代码简洁
- **复杂逻辑/数据转换**: 使用 Java 脚本，灵活性高
- **需要数据聚合/过滤**: 必须使用 Java 脚本

### 2. 条件执行 (executeScriptId)
- 用于控制是否执行此服务调用
- 返回 `true` 执行，返回 `false` 跳过
- 适合场景：数据校验、空值检查、业务条件判断

### 3. 引用服务返回结果
后续节点可以通过 `@YqnResource("ServiceTaskNodeId")` 获取服务调用的返回结果：
```java
@YqnResource("Http_1")
private List<IdentityDTO> serviceResponse;
```

### 4. 常见场景
- 用户信息查询 (用户中台)
- 库存操作 (库存服务)
- 物流信息查询 (物流服务)
- 支付接口调用 (支付服务)
- 消息通知 (通知服务)
- 外部 API 集成 (第三方服务)
