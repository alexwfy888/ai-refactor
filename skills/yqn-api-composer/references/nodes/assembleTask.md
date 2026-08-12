# AssembleTask 节点

## 作用
`assembleTask`（组装任务节点）用于执行自定义 Java 逻辑。它通常用于数据组装、复杂业务计算、日志记录或构建返回结果。它不直接与数据库交互，而是处理内存中的数据。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点显示名称。平台默认名常见为 `"脚本组件"`，语义仍是 `assembleTask`（组装任务节点）。 |
| `scriptId` | 对应的 Java 脚本文件的 ID。 |

## 脚本作用与编写

### 作用
执行任意 Java 代码。可以读取上下文中的数据（如请求参数、数据库查询结果），进行处理后返回结果，或者修改上下文中的对象。

### 如何编写 (Java 脚本)

脚本类需实现 `com.yqn.framework.composer.language.annotation.IScript` 接口。

#### 示例 1: 组装返回结果
**场景**: 根据查询结果组装最终的响应对象。
**脚本**: `Script_3480795830565376.java`

```java
package com.yqn.framework.composer.api.abnormal_location_recommend.script;

import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.YqnResource;
// ... imports

public class Script_3480795830565376 implements IScript {
    @YqnResource
    private Context context;

    @YqnResource
    private AbnormalLocationRecommendRequest requestModel; // 入参

    @YqnResource
    private AbnormalLocationRecommendResponse responseModel; // 出参对象

    @Autowired
    private IWarehouseAbstractClient iWarehouseAbstractClient; // 注入 Spring Bean

    @Override
    public Object run() {
        // 执行业务逻辑，调用外部服务等
        PickingErrorReturnResponse response = iWarehouseAbstractClient.ErrorPickingReturn(...);
        
        // 处理数据并设置到 responseModel
        List<Content> contents = ...;
        responseModel.setContent(contents);
        
        return responseModel;
    }
}
```
**关键点**:
1.  支持 `@Autowired` 注入 Spring 容器中的 Bean。
2.  支持 `@YqnResource` 注入上下文数据。
3.  `run()` 方法返回执行结果，该结果可以在后续节点中被引用。

#### 示例 2: 简单的逻辑处理或默认值
**脚本**: `Script_3806823216199168.java`

```java
public class Script_3806823216199168 implements IScript {
    @Override
    public OperationLog run() {
        return new OperationLog(); // 返回一个新对象
    }
}
```

## 真实示例

### 示例 1: 复杂逻辑与数据组装
**节点 JSON**:
```json
{
  "id": "Script_2QR",
  "type": "assembleTask",
  "name": "脚本组件",
  "code": "Script_2QR",
  "scriptId": 3480795830565376
}
```
**关联脚本 (Script_3480795830565376.java)**:
```java
package com.yqn.framework.composer.api.abnormal_location_recommend.script;

import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.language.annotation.YqnResource;
import org.springframework.beans.factory.annotation.Autowired;
// ...

public class Script_3480795830565376 implements IScript {
    @YqnResource
    private AbnormalLocationRecommendRequest requestModel;
    @YqnResource
    private AbnormalLocationRecommendResponse responseModel;
    @Autowired
    private IWarehouseAbstractClient iWarehouseAbstractClient;

    @Override
    public Object run() {
        // 业务逻辑：调用外部接口，处理返回数据，填充 responseModel
        PickingErrorReturnResponse pickingErrorReturnResponse = Optional.ofNullable(iWarehouseAbstractClient.ErrorPickingReturn(
                RPCContext.createRequest(PickingErrorReturnRequest.builder()
               .warehouseId(requestModel.getWarehouseId())
                .pickingOrderId(requestModel.getPickOrderId())
                // ...
                .build())))
        .map(Result::getData)
        .orElseGet(PickingErrorReturnResponse::new);

        // ... 数据处理逻辑 ...
        
        return responseModel;
    }
}
```

### 示例 2: 搜索与过滤逻辑
**节点 JSON**:
```json
{
  "id": "Script_3TR",
  "type": "assembleTask",
  "name": "脚本组件",
  "scriptId": 3583536658894848
}
```
**关联脚本 (Script_3583536658894848.java)**:
```java
public class Script_3583536658894848 implements IScript {
    @YqnResource
    private AllSearchRequest requestModel;
    @YqnResource
    private AllSearchResponse responseModel;
    @YqnResource("es_1WY")
    private com.yqn.model.PageList<com.yqn.framework.composer.es.domain.AsnOrderList> asnOrderListList;    //ASN单查询

    @Override
    public Object run() {
        if(asnOrderListList != null && CollUtil.isNotEmpty(asnOrderListList.getData())){
            String keyword = requestModel.getKeyword();
            List<Item> items = asnOrderListList.getData().stream().map(x -> {
                        List<Item> itemList = new ArrayList<>();
                        // 匹配逻辑...
                        if (Optional.ofNullable(x.getCode()).orElse("").toLowerCase().contains(keyword.toLowerCase())) {
                            Item codeItem = new Item();
                            // ...
                            itemList.add(codeItem);
                        }
                        return itemList;
                    })
                    .flatMap(x -> x.stream())
                    .collect(Collectors.toList());

            if(CollUtil.isNotEmpty(items)){
                AllSearchOrderDTO allSearchOrderDTO = new AllSearchOrderDTO();
                allSearchOrderDTO.setQty(items.size());
                allSearchOrderDTO.setItems(items);
                responseModel.setInboundList(allSearchOrderDTO);
            }
        }
        return responseModel;
    }
}
```

### 示例 3: 数据校验与分布式锁 (inventory_synchronization)
**场景**: 校验库位、商品数据有效性，并使用 Redis 分布式锁防止并发冲突。
**节点 JSON**:
```json
{
    "id": "Script_1",
    "type": "assembleTask",
    "name": "库位/仓库/数据校验/以及整仓锁定",
    "code": "Script_1",
    "scriptId": 4670972235149827
}
```
**关联脚本 (Script_4670972235149827.java)**:
```java
package com.yqn.framework.composer.process.inventory_synchronization.script;

import com.yqn.framework.composer.domain.SkuInfo;
import com.yqn.framework.composer.domain.WarehouseLocation;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.language.annotation.YqnResource;
import com.yqn.framework.composer.process.inventory_synchronization.req.InventorySynchronizationRequest;
import com.yqn.model.exception.ApplicationException;
import com.yqn.wms.common.util.RedissonLockUtil;
import org.apache.commons.collections.map.CaseInsensitiveMap;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.stream.Collectors;

public class Script_4670972235149827 implements IScript {
    @YqnResource
    private Context context;

    @YqnResource("Model_1")
    private com.yqn.framework.composer.domain.Warehouse warehouse;    //查询仓库

    @YqnResource("Model_2")
    private java.util.List<com.yqn.framework.composer.domain.WarehouseLocation> warehouseLocationList;    //查询库位

    @YqnResource("Model_13")
    private java.util.List<com.yqn.framework.composer.domain.SkuInfo> skuInfoList;    //查询商品

    @YqnResource
    private InventorySynchronizationRequest requestModel;

    @Override
    public Object run() {
        // 构建大小写不敏感的查找 Map
        final Map<String, WarehouseLocation> originCodeToLocation =
                warehouseLocationList.stream().collect(Collectors.toMap(e -> e.getCode().toUpperCase(), Function.identity()));
        CaseInsensitiveMap codeToLocation = originCodeToLocation.entrySet().stream()
                .collect(Collectors.toMap(entry -> entry.getKey().toLowerCase(), Map.Entry::getValue,
                        (existing, replacement) -> existing, CaseInsensitiveMap::new));

        final Map<String, SkuInfo> originSkuToSkuInfo = skuInfoList.stream().collect(Collectors.toMap(SkuInfo::getCode, Function.identity()));
        CaseInsensitiveMap skuToSkuInfo = originSkuToSkuInfo.entrySet().stream()
                .collect(Collectors.toMap(entry -> entry.getKey().toLowerCase(), Map.Entry::getValue,
                        (existing, replacement) -> existing, CaseInsensitiveMap::new));

        for (com.yqn.framework.composer.process.inventory_synchronization.req.inventoryChangeDetail inventoryChangeDetail : requestModel.getInventoryChangeDetailList()) {
            final String warehouLocationCode = Optional.ofNullable(inventoryChangeDetail.getWarehouLocationCode())
                    .orElse("").replaceAll("\\s", "").toUpperCase();
            
            // 校验库位存在性
            if (null == codeToLocation.get(warehouLocationCode)) {
                throw new ApplicationException(String.format("库位编码:%s系统内不存在", warehouLocationCode));
            }
            final WarehouseLocation warehouseLocation = (WarehouseLocation) codeToLocation.get(warehouLocationCode);
            if (warehouseLocation.getWarehouseId().compareTo(warehouse.getId()) != 0) {
                throw new ApplicationException(String.format("库位编码:%s仓库内不存在", warehouLocationCode));
            }
            
            // 校验商品存在性
            final String sku = Optional.ofNullable(inventoryChangeDetail.getSku()).orElse("").trim();
            if (null == skuToSkuInfo.get(sku)) {
                throw new ApplicationException(String.format("sku:%s在系统内不存在", sku));
            }
            
            // 获取分布式锁防止并发冲突
            RedissonLockUtil.lockCustomKey(String.format(RedissonLockUtil.ConstantKey.CUSTOM_KEY_INVENTORY_CREATE,
                    inventoryChangeDetail.getSku(), warehouse.getId()));
        }
        return null;
    }
}
```
**关键点**:
1. 使用 `@YqnResource("NodeId")` 引用多个前序节点的查询结果。
2. 使用 `ApplicationException` 抛出业务校验异常。
3. 使用 `RedissonLockUtil.lockCustomKey()` 获取分布式锁。
4. 使用 `CaseInsensitiveMap` 实现大小写不敏感的数据匹配。

### 示例 4: BO 集合构建 (inventory_synchronization)
**场景**: 构建批量操作所需的业务对象 (BO) 集合。
**节点 JSON** (多个并行的 BO 构建节点):
```json
{
    "id": "Script_6",
    "type": "assembleTask",
    "name": "商品库位库存BO集合",
    "code": "Script_6",
    "scriptId": 4670972235280896
},
{
    "id": "Script_7",
    "type": "assembleTask",
    "name": "批次库位库存BO集合",
    "code": "Script_7",
    "scriptId": 4670972235051522
},
{
    "id": "Script_8",
    "type": "assembleTask",
    "name": "批次整仓库存BO集合",
    "code": "Script_8",
    "scriptId": 4670972234953218
}
```
**说明**: 这些脚本节点分别构建不同维度的库存 BO 集合，供后续 Model 节点的 `batchInsert` / `batchUpdate` 操作使用。典型模式：
```java
public class Script_XXXXXX implements IScript {
    @YqnResource("Model_X")
    private List<SomeEntity> existingData;  // 查询已有数据
    
    @YqnResource
    private SomeRequest requestModel;  // 请求参数
    
    @Override
    public List<SomeBO> run() {
        List<SomeBO> boList = new ArrayList<>();
        // 根据请求数据和已有数据构建 BO 集合
        for (Detail detail : requestModel.getDetails()) {
            SomeBO bo = new SomeBO();
            // 填充字段...
            boList.add(bo);
        }
        return boList;
    }
}
```
