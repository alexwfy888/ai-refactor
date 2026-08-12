# ValidTask 节点

## 作用
`validTask` 节点用于数据校验。如果校验失败，新流程应优先抛出业务异常中断流程；存量流程中也可能存在返回布尔值并写入响应对象的写法。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `scriptId` | 执行校验逻辑的脚本 ID。 |

## 脚本作用与编写

### 作用
脚本检查上下文中的数据是否符合业务规则。如果不符合，推荐直接抛出 `ApplicationException` 或项目内等价业务异常。

### 如何编写 (Java 脚本)

#### 示例 1: 抛出异常
**脚本**: `Script_2784373661814272.java`

```java
public class Script_2784373661814272 implements IScript {
    @YqnResource
    private RequestModel requestModel;

    @Override
    public Object run() {
        if (StringUtils.isEmpty(requestModel.getSourceNo())) {
            // 直接抛出异常，中断流程
            throw WmsMultiLanguageUtil.SOURCE_ORDER_NUMBER_CANNOT_BE_EMPTY.instanceException();
        }
        return null;
    }
}
```

#### 示例 2: 返回布尔值（legacy 写法，配合后续判断）
**脚本**: `Script_2513569607797248.java`

```java
public class Script_2513569607797248 implements IScript {
    @YqnResource
    private RequestModel requestModel;

    @YqnResource
    private ResponseModel responseModel;

    @Override
    public Boolean run() {
        if (CollUtil.isEmpty(requestModel.getPlanItem())) {
            responseModel.setSucces(false); // 存量生成类中的历史拼写，勿擅自改名。
            responseModel.setMsg("出库明细为空,不能创建!");
            return true;
        }
        return false;
    }
}
```
*注：返回布尔值并写响应对象是存量写法。新流程应优先在 `validTask` 中抛出业务异常来阻止流程继续。*

## 真实示例

### 示例 1: 校验必填项
**节点 JSON**:
```json
{
  "id": "Check_1",
  "type": "validTask",
  "name": "数据校验",
  "scriptId": 2784373661814272
}
```
**关联脚本 (Script_2784373661814272.java)**:
```java
public class Script_2784373661814272 implements IScript {
    @YqnResource
    private RequestModel requestModel;

    @Override
    public Object run() {
        if (StringUtils.isEmpty(requestModel.getSourceNo())) {
            throw WmsMultiLanguageUtil.SOURCE_ORDER_NUMBER_CANNOT_BE_EMPTY.instanceException();
        }
        return null;
    }
}
```
