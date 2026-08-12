# ChildProcess 节点

## 作用
`ChildProcess` 节点用于调用另一个已定义好的子流程。这允许把复杂业务逻辑拆分为可复用模块。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 子流程的名称。 |
| `processId` | 被调用的子流程（接口）的 ID。 |
| `requestType` | 子流程的请求参数类型（全限定类名）。 |
| `responseType` | 子流程的返回结果类型。 |
| `executeScriptId` | (可选) 是否执行该子流程的判断脚本。 |
| `inputScriptId` | 用于构建传递给子流程的请求参数的脚本 ID。 |
| `parameterBulidType` | 参数构建方式 (`input` 为 Java 脚本, `dsl` 为 JSON 配置)。 |

## 脚本作用与编写

### 作用
`ChildProcess` 的主要脚本（`inputScriptId`）用于构建子流程的入参对象。

### 如何编写 (Java 脚本)

脚本类需实现 `com.yqn.framework.composer.language.annotation.IScript` 接口。

#### 示例: 构建子流程入参
**场景**: 调用 `AmrCancelSubprocess` 子流程，需要构建 `AmrCancelSubprocessRequest` 对象。
**脚本**: `Script_3843999129227264.java`

```java
package com.yqn.framework.composer.api.amrCancel.script;

import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.YqnResource;
// ... imports
import com.yqn.framework.composer.process.amrCancelSubprocess.req.AmrCancelSubprocessRequest;

public class Script_3843999129227264 implements IScript {
    @YqnResource
    private Context context;

    @YqnResource
    private AmrCancelRequest requestModel; // 当前流程的入参

    @Override
    public AmrCancelSubprocessRequest run() {
        AmrCancelSubprocessRequest param = new AmrCancelSubprocessRequest();
        // 将当前流程的数据传递给子流程请求对象
        param.setIds(requestModel.getIds());
        return param;
    }
}
```

#### 示例: 使用 DSL 构建入参
如果是 `parameterBulidType: "dsl"`，则使用 JSON 脚本。
**脚本**: `Script_3840721802088448.json`
```json
{"Object":{"status@expr":"false","idList@expr":"[$.Model_1RJ.result.originLocationId]"}}
```
**说明**:
*   `Object`: DSL 根对象键，固定写 `Object`。
*   `key@expr`: 字段名及表达式。
*   表达式中使用 `$.NodeId.result.field` 获取前序节点的结果。

## 真实示例

### 示例 1: 使用 Java 脚本构建入参
**节点 JSON**:
```json
{
  "id": "ChildProcess_1WW",
  "type": "childProcess",
  "name": "AMR 运输单取消子流程",
  "processId": 3829082181292032,
  "requestType": "com.yqn.framework.composer.process.amrCancelSubprocess.req.AmrCancelSubprocessRequest",
  "responseType": "com.yqn.framework.composer.process.amrCancelSubprocess.resp.AmrCancelSubprocessResponse",
  "parameterBulidType": "input",
  "inputScriptId": 3843999129227264
}
```
**关联脚本 (Script_3843999129227264.java)**:
```java
public class Script_3843999129227264 implements IScript {
    @YqnResource
    private AmrCancelRequest requestModel;

    @Override
    public com.yqn.framework.composer.process.amrCancelSubprocess.req.AmrCancelSubprocessRequest run() {
        com.yqn.framework.composer.process.amrCancelSubprocess.req.AmrCancelSubprocessRequest param = new com.yqn.framework.composer.process.amrCancelSubprocess.req.AmrCancelSubprocessRequest();
        param.setIds(requestModel.getIds());
        return param;
    }
}
```

### 示例 2: 使用 DSL 构建入参
**节点 JSON**:
```json
{
  "id": "ChildProcess_3VO",
  "type": "childProcess",
  "name": "库位占用/释放",
  "processId": 3840687053361152,
  "requestType": "com.yqn.framework.composer.process.warehouseLocationTakeRelease.req.WarehouseLocationTakeReleaseRequest",
  "responseType": "com.yqn.framework.composer.process.warehouseLocationTakeRelease.resp.WarehouseLocationTakeReleaseResponse",
  "parameterBulidType": "dsl",
  "dslBulidData": {
    "schemaScriptId": 3840721802022912,
    "dslScriptId": 3840721802088448,
    "tempDtoId": 3840721802055680
  }
}
```
**关联脚本 (Script_3840721802088448.json)**:
```json
{"Object":{"status@expr":"false","idList@expr":"[$.Model_1RJ.result.originLocationId]"}}
```

### 示例 3: 批次号生成子流程 (inventory_synchronization)
**场景**: 调用批次号生成子流程，使用 `@Autowired` 注入 Spring 配置类。
**节点 JSON**:
```json
{
    "id": "ChildProcess_1",
    "type": "childProcess",
    "name": "批次号生成子流程",
    "code": "ChildProcess_1",
    "scripts": {
        "executeScriptId": {
            "type": "view"
        }
    },
    "processId": 2676743259671040,
    "requestType": "com.yqn.framework.composer.api.api_2676743259671040.req.RequestModel",
    "responseType": "com.yqn.framework.composer.api.api_2676743259671040.resp.ResponseModel",
    "parameterBulidType": "input",
    "inputScriptId": 4670972235149826
}
```
**关联脚本 (Script_4670972235149826.java)**:
```java
package com.yqn.framework.composer.process.inventory_synchronization.script;

import cn.hutool.core.util.StrUtil;
import com.google.common.collect.Lists;
import com.yqn.framework.composer.api.api_2676743259671040.req.LotAttribute;
import com.yqn.framework.composer.domain.SkuInfo;
import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.YqnResource;
import com.yqn.framework.composer.process.inventory_synchronization.req.InventorySynchronizationRequest;
import com.yqn.wms.common.enums.SaleTypeEnum;
import com.yqn.wms.layout.config.ApolloConfig;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

public class Script_4670972235149826 implements IScript {
    @YqnResource
    private Context context;

    @YqnResource
    private InventorySynchronizationRequest requestModel;

    @YqnResource("Model_1")
    private com.yqn.framework.composer.domain.Warehouse warehouse;    //查询仓库

    @YqnResource("Model_13")
    private java.util.List<com.yqn.framework.composer.domain.SkuInfo> skuInfoList;    //查询商品

    @Autowired
    private ApolloConfig apolloConfig;  // 注入 Apollo 配置

    private static final String spiltString = ":";

    @Override
    public com.yqn.framework.composer.api.api_2676743259671040.req.RequestModel run() {
        // 构建 SKU -> 实体的映射
        final Map<String, SkuInfo> skuToEntity = skuInfoList.stream()
                .collect(Collectors.toMap(SkuInfo::getCode, Function.identity()));
        
        com.yqn.framework.composer.api.api_2676743259671040.req.RequestModel param = 
                new com.yqn.framework.composer.api.api_2676743259671040.req.RequestModel();
        param.setWarehouseId(warehouse.getId());
        
        final List<LotAttribute> lotAttributeList = Lists.newArrayList();
        param.setLotAttributeList(lotAttributeList);
        
        // 按 SKU + 商品形态分组构建批属性
        requestModel.getInventoryChangeDetailList().stream()
                .collect(Collectors.groupingBy(item -> item.getSku() + spiltString + item.getSkuForm()))
                .forEach((logicKey, items) -> {
                    final String[] split = logicKey.split(spiltString);
                    LotAttribute lotAttribute = new LotAttribute();
                    lotAttributeList.add(lotAttribute);
                    lotAttribute.setSkuForm(Integer.valueOf(split[1]));
                    lotAttribute.setSku(split[0]);
                    lotAttribute.setInboundDate(System.currentTimeMillis());
                    
                    // 从 Apollo 配置读取 2C 货主编码
                    final String use2cOwnerCode = apolloConfig.getUse2cOwnerCode();
                    final SkuInfo skuInfo = skuToEntity.get(split[0]);
                    
                    // 根据货主编码设置销售类型
                    if (StrUtil.isNotBlank(use2cOwnerCode) && null != skuInfo && null != skuInfo.getOwnerIdVO()) {
                        if (use2cOwnerCode.equalsIgnoreCase(skuInfo.getOwnerIdVO().getCode())) {
                            lotAttribute.setSaleType(SaleTypeEnum.TO_C.getCode());
                        }
                    }
                });
        return param;
    }
}
```
**关键点**:
1. 使用 `@Autowired` 注入 Spring 管理的配置类 (`ApolloConfig`)。
2. 使用 `@YqnResource("NodeId")` 引用多个前序节点的查询结果。
3. 使用 `Collectors.groupingBy()` 对请求数据进行分组处理。
4. 返回值类型必须与 `requestType` 中定义的类型匹配。
5. 子流程的 `processId` 对应被调用流程的 ID。
