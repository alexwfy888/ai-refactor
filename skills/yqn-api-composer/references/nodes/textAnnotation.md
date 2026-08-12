# TextAnnotation 节点

## 作用
`TextAnnotation` 用于在流程图中添加注释或备注信息，不参与流程的实际执行。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `textAnnotation` | 备注的具体文本内容。 |

## 脚本作用与编写
无脚本。仅作为文档说明。

## 真实示例

### 示例 1: 业务逻辑说明
**节点 JSON**:
```json
{
  "id": "TextAnnotation_1fzvsgr",
  "type": "textAnnotation",
  "name": "备注",
  "textAnnotation": "本质上运输和上架是两回事,放上架这里主要是因为运输简单做，如果后面运输复杂化。需要单独抽子流程"
}
```
