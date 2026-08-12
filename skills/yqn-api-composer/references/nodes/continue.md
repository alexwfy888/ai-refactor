# Continue 节点

## 作用
`continue` 节点用于在 loop 循环结构中跳过当前迭代的剩余部分，直接进入下一次迭代。类似于编程语言中的 `continue` 关键字。

与 `break` 的区别是：`continue` 只结束本轮循环，`break` 直接退出整个 loop。

## 字段说明

| 字段名 | 说明 |
| :--- | :--- |
| `name` | 节点名称。 |

## 脚本作用与编写
无脚本。

## 真实示例

### 示例 1: 标准继续节点
**节点 JSON**:
```json
{
  "id": "Continue_1BM",
  "type": "continue",
  "name": "循环继续",
  "code": "Continue_1BM"
}
```