# es 节点（Elasticsearch 查询）

## 作用
`es` 节点用于执行 Elasticsearch 查询，封装了对 ES Repository 的调用。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `repositoryClassPath` | 使用的 ES Repository 类全路径，例如 `com.yqn.framework.composer.es.repository.AsnOrderListRepository`。 |
| `methodName` | 调用的方法名，例如 `searchForPage`、`findById`。 |
| `inputScriptIds` | 参数映射。通常包含 `queryBuilder`（查询条件）和 `pageParam`（分页排序）。 |

## 脚本作用与编写

### 作用
需要编写脚本来构建 ES 查询所需的 `QueryBuilder` 和 `PageParam` 对象。

### 如何编写 (Java 脚本)

#### 示例 1: 构建 QueryBuilder
**场景**: 根据请求参数构建复杂的布尔查询。
**脚本**: `Script_3585614562592768.java`

```java
public class Script_3585614562592768 implements IScript {
    @YqnResource
    private AllSearchRequest requestModel;

    @Override
    public QueryBuilder run() {
        BoolQueryBuilder queryBuilder = QueryBuilders.boolQuery();
        queryBuilder.must(QueryBuilders.termQuery("isActive", true));
        
        // 嵌套查询
        queryBuilder.filter(QueryBuilders.nestedQuery("warehouseVO",
                QueryBuilders.boolQuery()
                        .must(QueryBuilders.termQuery("warehouseVO.id", requestModel.getWarehouseId())),
                ScoreMode.None));

        // 模糊查询（Wildcard）
        BoolQueryBuilder keywordBuilder = QueryBuilders.boolQuery();
        keywordBuilder.should(QueryBuilders.wildcardQuery("code", "*" + requestModel.getKeyword() + "*"));
        queryBuilder.must(keywordBuilder);

        return queryBuilder;
    }
}
```

#### 示例 2: 构建 PageParam
**场景**: 设置分页和排序。
**脚本**: `Script_3585615622309888.java`

```java
public class Script_3585615622309888 implements IScript {
    @Override
    public PageParam run() {
        PageParam pageParam = new PageParam();
        pageParam.setSize(5);
        pageParam.setPage(1);

        FieldSortBuilder idSort = SortBuilders.fieldSort("id").order(SortOrder.DESC);
        pageParam.setSortBuilders(Lists.newArrayList(idSort));
        return pageParam;
    }
}
```

## 真实示例

### 示例 1: ASN 单查询 (searchForPage)
**节点 JSON**:
```json
{
  "id": "es_1WY",
  "type": "es",
  "name": "ASN 单查询",
  "repositoryClassPath": "com.yqn.framework.composer.es.repository.AsnOrderListRepository",
  "methodName": "searchForPage",
  "inputScriptIds": {
    "queryBuilder": 3585614562592768,
    "pageParam": 3585615622309888
  },
  "parameterBulidTypes": [
    {
      "name": "queryBuilder",
      "type": "input",
      "classpath": "org.elasticsearch.index.query.QueryBuilder"
    },
    {
      "name": "pageParam",
      "type": "input",
      "classpath": "com.yqn.framework.composer.common.dto.es.PageParam"
    }
  ]
}
```
**关联脚本**: (如上所示 `Script_3585614562592768` 和 `Script_3585615622309888`)

### 示例 2: 根据 ID 查询 (findById)
**节点 JSON**:
```json
{
  "id": "es_1QN",
  "type": "es",
  "name": "查询装车单 ES",
  "repositoryClassPath": "com.yqn.framework.composer.es.repository.LoadingOrderListRepository",
  "methodName": "findById",
  "inputScriptIds": {
    "id": 3427639221782016
  }
}
```
**关联脚本 (Script_3427639221782016.java)**:
```java
public class Script_3427639221782016 implements IScript {
    @YqnResource("Model_1")
    private com.yqn.framework.composer.domain.LoadingOrder loadingOrder;

    @Override
    public Long run() {
        return loadingOrder.getId();
    }
}
```
