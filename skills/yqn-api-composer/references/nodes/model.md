# Model 节点

## 作用
`Model` 节点用于执行数据库查询或更新操作。它通过调用 MyBatis Mapper 接口的方法与数据库交互。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `code` | 节点唯一键，与 `id` 字段一致，通常以节点类型开头，例如 `Model_xx`。 |
| `name` | 节点名称，用于标识该节点的功能（如“查询-盘点明细”）。 |
| `classFullName` | 对应 Mapper 接口的全限定类名，例如 `com.yqn.framework.composer.dao.StocktakingOrderItemMapper`。 |
| `methodName` | 调用的 Mapper 方法名，例如 `selectByPrimaryKey`、`selectByExample`、`updateByPrimaryKey`。 |
| `inputScriptIds` | 参数映射配置。键是 Mapper 方法的参数名，值是脚本 ID。 |
| `targetTables` | (可选) 要关联查询的其他表。 |
| `parameterBulidTypes` | 参数构建类型说明，定义参数是通过 DSL 还是 Java 脚本（`input`）获取。DSL 相关功能目前已不维护，开发时尽量使用 Java 脚本。 |
| `executeScriptId` | **前置条件脚本**。在执行 SQL 前运行；若返回 `false`，则**跳过**当前数据库操作（常用于条件更新）。 |


## 节点 JSON 示例

```json
{
          
            "type": "model",
            "name": "查询-商品库位库存",
            "diagram": {
                "x": "560",
                "y": "280",
                "width": "100",
                "height": "80"
            },
            "code": "Model_2FA",
            "classFullName": "com.yqn.framework.composer.dao.InventorySkuItemMapper",
            "methodName": "selectByExample",
            "inputScriptIds": {
                "example": 3798211834651136
            }
}
```




## 脚本作用与编写

### 作用
`Model` 节点的脚本主要用于准备 Mapper 方法所需的参数。例如，如果 Mapper 方法需要一个 ID，脚本就负责返回这个 ID；如果需要一个 `Example` 对象（用于复杂查询），脚本就负责构建并返回这个对象。

### 如何编写 (Java 脚本)

脚本类需实现 `com.yqn.framework.composer.language.annotation.IScript` 接口。


#### 示例 1: 返回复杂对象（如 `Example`）
**场景**: `selectByExample(InventorySkuItemExample example)`
**脚本**: `Script_3798211834651136.java`

```java
package com.yqn.framework.composer.api.adjustItem.script;

import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.YqnResource;
// ... imports

public class Script_3798211834651136 implements IScript {
    @YqnResource
    private Context context;
    
    // 引用其他节点的执行结果
    @YqnResource("Model_1SE")
    private com.yqn.framework.composer.domain.StocktakingOrderItem stocktakingOrderItem; 

    @Override
    public InventorySkuItemExample run() {
        InventorySkuItemExample example = new InventorySkuItemExample();
        // 构建查询条件
        example.or().andWarehouseLocationIdEqualTo(stocktakingOrderItem.getWarehouseLocationId())
                .andSkuEqualTo(stocktakingOrderItem.getSku());
        return example;
    }
}
```
**关键点**:
1.  使用 `@YqnResource` 注入上下文和其他节点的返回结果（通过节点 ID 引用，如 `"Model_1SE"`）。
2.  `run()` 方法返回 Mapper 方法所需的参数类型。

#### 示例 2: 返回实体对象（用于 Update/Insert）
**场景**: `updateByPrimaryKey(StocktakingOrderItem record)`
**脚本**: `Script_3798214711707648.java`

```java
public class Script_3798214711707648 implements IScript {
    @YqnResource("Model_1SE")
    private com.yqn.framework.composer.domain.StocktakingOrderItem stocktakingOrderItem;
    @YqnResource
    private AdjustItemRequest requestModel; // 注入接口入参

    @Override
    public StocktakingOrderItem run() {
        // 修改对象属性
        stocktakingOrderItem.setActualQuantity(requestModel.getActualQuantity());
        // ... 其他逻辑
        return stocktakingOrderItem;
    }
}
```

## 真实示例

### 示例 1: 根据 `Example` 查询
**节点 JSON**:
```json
{
          
            "type": "model",
            "name": "查询-商品库位库存",
            "diagram": {
                "x": "560",
                "y": "280",
                "width": "100",
                "height": "80"
            },
            "code": "Model_2FA",
            "classFullName": "com.yqn.framework.composer.dao.InventorySkuItemMapper",
            "methodName": "selectByExample",
            "inputScriptIds": {
                "example": 3798211834651136
            }
}
```
**关联脚本 (Script_3798211834651136.java)**:
```java
package com.yqn.framework.composer.api.adjustItem.script;

import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.YqnResource;
import com.yqn.framework.composer.domain.InventorySkuItemExample;

public class Script_3798211834651136 implements IScript {
    @YqnResource
    private Context context;
    @YqnResource("Model_1SE")
    private com.yqn.framework.composer.domain.StocktakingOrderItem stocktakingOrderItem; // 查询-盘点明细

    @Override
    public InventorySkuItemExample run() {
        InventorySkuItemExample example = new InventorySkuItemExample();
        example.or().andWarehouseLocationIdEqualTo(stocktakingOrderItem.getWarehouseLocationId())
                .andSkuEqualTo(stocktakingOrderItem.getSku());
        return example;
    }
}
```

### 示例 2: 批量插入 (batchInsert)
**来源**: `inventory_synchronization` 流程

**节点 JSON**:
```json
{
            "type": "model",
            "name": "新增商品整仓库存",
            "diagram": {
                "x": "260",
                "y": "1410",
                "width": "100",
                "height": "80"
            },
            "code": "Model_14",
            "classFullName": "com.yqn.framework.composer.dao.InventoryMapper",
            "methodName": "batchInsert",
          
            "inputScriptIds": {
                "recordList": 4670972235313667
            },
            
            "executeScriptId": 4670972235215360
        
}
```

**关键字段说明**:
- `executeScriptId`: 控制是否执行此节点的脚本（返回布尔值，`true` 则执行）
- `batchInsert`: 批量插入方法，参数为 List 类型
- 返回值通常为插入记录数，具体类型以 Mapper 方法签名为准。

### 示例 3: 批量更新 (batchUpdate)
**来源**: `inventory_synchronization` 流程

**节点 JSON**:
```json
{
       
            "type": "model",
            "name": "更新商品整仓库存",
            "diagram": {
                "x": "870",
                "y": "1400",
                "width": "100",
                "height": "80"
            },
            "code": "Model_27",
            "classFullName": "com.yqn.framework.composer.dao.InventoryMapper",
            
            "methodName": "batchUpdate",
          
            "inputScriptIds": {
                "recordList": 4670972235149825
            },
        
            "executeScriptId": 4670972234985986
        
}
```

### 示例 4: 引用多个前序节点构建复合查询条件
**来源**: `inventory_synchronization` 流程

**关联脚本** (`Script_4670972235313666.java`):
```java
package com.yqn.framework.composer.process.inventory_synchronization.script;

import com.yqn.framework.composer.domain.InventoryExample;
import com.yqn.framework.composer.domain.InventoryExample.Criteria;
import com.yqn.framework.composer.domain.SkuInfo;
import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.language.annotation.YqnResource;

import java.util.List;
import java.util.stream.Collectors;

public class Script_4670972235313666 implements IScript {
    @YqnResource("Model_1")
    private com.yqn.framework.composer.domain.Warehouse warehouse;    // 引用仓库查询结果

    @YqnResource("Model_13")
    private List<com.yqn.framework.composer.domain.SkuInfo> skuInfoList;    // 引用商品查询结果

    @Override
    public InventoryExample run() {
        // 从商品列表提取 SKU 编码
        List<String> skuList = skuInfoList.stream()
            .map(SkuInfo::getCode)
            .collect(Collectors.toList());
        
        // 构建复合查询条件
        InventoryExample example = new InventoryExample();
        Criteria criteria = example.createCriteria();
        criteria.andSkuIn(skuList);                           // SKU 在列表中
        criteria.andWarehouseIdEqualTo(warehouse.getId());    // 仓库ID匹配
        return example;
    }
}
```

**关键点**: 
- 脚本可以通过 `@YqnResource("NodeId")` 引用**多个**前序节点的结果
- 组合多个查询结果构建复杂的 `Example` 条件
