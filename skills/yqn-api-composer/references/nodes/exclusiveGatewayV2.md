# ExclusiveGatewayV2 节点

## 作用
`exclusiveGatewayV2`（单路分支网关）用于根据条件选择单一的执行路径。类似于代码中的 `if-else` 或 `switch` 结构。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `scriptId` | 用于计算分支条件的脚本 ID。 |
| `choiceValueDef` | 定义脚本返回值与分支名称的映射。例如 `[{"name":"是","value":"true"},{"name":"否","value":"false"}]`。 |

## 脚本作用与编写

### 作用
脚本执行逻辑判断，并返回一个值（通常是布尔值或字符串）。流程引擎会根据这个返回值，匹配 `choiceValueDef` 中的定义，决定走哪条连线。

### 如何编写 (Java 脚本)

脚本类需实现 `com.yqn.framework.composer.language.annotation.IScript` 接口。

#### 示例 1: 返回布尔值
**场景**: 判断是否满足查询条件。
**脚本**: `Script_3583505115271168.java`

```java
public class Script_3583505115271168 implements IScript {
    @YqnResource
    private AllSearchRequest requestModel;

    @Override
    public Object run() {
        if(StrUtil.isNotBlank(requestModel.getKeyword()) 
           && requestModel.getKeyword().trim().length() >= 2){
            // ... 逻辑处理
            return true; // 对应 choiceValueDef 中的 "true"
        }
        return false; // 对应 choiceValueDef 中的 "false"
    }
}
```

#### 示例 2: 集合判断
**场景**: 判断文件列表是否为空。
**脚本**: `Script_2419444111657984.java`

```java
public class Script_2419444111657984 implements IScript {
    @YqnResource("Script_3")
    private List<File> files;

    @Override
    public Object run() {
        return CollectionUtils.isNotEmpty(files);
    }
}
```
**注意**: 脚本的返回值（`true`/`false` 或其他字符串）必须与流程图中连线配置的值一致。

## 真实示例

### 示例 1: 关键词长度判断
**节点 JSON**:
```json
{
  "id": "exclusiveGatewayV2_fc08c",
  "type": "exclusiveGatewayV2",
  "name": "关键词",
  "choiceValueDef": "[{"name":"存在","value":"true"},{"name":"不存在","value":"false"}]",
  "scriptId": 3583505115271168
}
```
**关联脚本 (Script_3583505115271168.java)**:
```java
public class Script_3583505115271168 implements IScript {
    @YqnResource
    private AllSearchRequest requestModel;

    @Override
    public Object run() {
        if(StrUtil.isNotBlank(requestModel.getKeyword())
                && StrUtil.isNotBlank(requestModel.getKeyword().trim())
                && requestModel.getKeyword().trim().length() >= 2){
            String keyword = requestModel.getKeyword().trim();
            if(keyword.length() > 30){
                keyword = keyword.substring(0, 30);
            }
            requestModel.setKeyword(keyword);
            return true;
        }
        return false;
    }
}
```

### 示例 2: 对象判空
**节点 JSON**:
```json
{
  "id": "exclusiveGatewayV2_d9659",
  "type": "exclusiveGatewayV2",
  "name": "是否结束",
  "choiceValueDef": "[{"name":"是","value":"true"},{"name":"否","value":"false"}]",
  "scriptId": 3164308953780224
}
```
**关联脚本 (Script_3164308953780224.java)**:
```java
public class Script_3164308953780224 implements IScript {
    @YqnResource
    private RequestModel requestModel;

    @Override
    public Object run() {
        if (requestModel == null) {
            return Boolean.TRUE;
        }
        if (requestModel.getAsn() == null) {
            return Boolean.TRUE;
        }
        if (CollectionUtils.isEmpty(requestModel.getSkuInfo())) {
            return Boolean.TRUE;
        }
        return Boolean.FALSE;
    }
}
```
