# FileService 节点

## 作用
`FileService` 节点专门用于文件相关的服务操作，例如批量获取文件信息。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |
| `methodType` | 服务类型，例如 `3` 表示批量获取文件信息。 |
| `parameterBulidType` | 参数构建方式（`dsl` / `input`）。注意 `Bulid` 是平台 JSON 的历史真实拼写，文档按原字段名记录。 |
| `inputScriptId` | 获取文件键或 ID 的实际脚本。 |

## 脚本作用与编写

### 作用
脚本用于返回文件服务所需的参数（如文件 ID 列表）。

### 如何编写（Java 脚本）
类似于 `ServiceTask` 或 `AssembleTask`，编写 Java 脚本返回 `List<String>` 或 `List<Long>` 等文件标识符。

## 真实示例
*(结构示例，字段以真实 `processDefine.json` 为准。)*

### 示例 1: 批量获取文件
**节点 JSON**:
```json
{
  "id": "Http_1OQ",
  "type": "fileService",
  "name": "批量获取文件URL信息",
  "parameterBulidType": "input",
  "inputScriptId": 3065663324096512
}
```
**关联脚本 (Script_3065663324096512.java)**:
```java
public class Script_3065663324096512 implements IScript {
    @YqnResource("Model_2PN")
    private List<com.yqn.framework.composer.domain.Forklift> forklift;

    @Override
    public List<Long> run() {
        return forklift.stream()
                .map(Forklift::getForkliftCategory)
                .map(ForkliftCategory::getFileId)
                .collect(Collectors.toList());
    }
}
```
