# 模板 — _yqn_refactor_sdd/questions.md

本文件由 Reviewer 生成、由用户填写。

---

## Reviewer 如何创建本文件

对每个只有用户能解决的 🔴 缺口，创建一条记录：

```markdown
## 问题 [N]

**上下文：** [问题在系统中出现的位置——模块、函数、行号]
**受影响 Spec：** [`_yqn_refactor_sdd/<unit>/{requirements|design|tasks}.md`]
**问题：** [直接、无歧义的提问]
**影响：** [回答不同会让 spec 如何变化]

**回答：** <!-- 在此填写 -->
```

---

## 用户如何作答

用户操作：
1. 在每个问题的 `**回答：**` 字段填写答案
2. 完成后通知 Reviewer（输入 `yqn-refactor` 或"我已答完问题"）

---

## Reviewer 如何处理回答

收到用户通知后：
1. 通读全文
2. 对每个已填回答的问题：
   - 更新对应 spec
   - 按答案重新分级（🔴→🟢 或 🔴→🟡）
   - 在"回答"字段上方标注 `✅ 已回答`
3. 对未作答的问题：在最终报告中保留 🔴
4. 用新的占比更新 `confidence-report.md`

---

## 生成文件示例

```markdown
# 待确认问题 — [项目名]

> 由 Reviewer 于 [日期] 生成
> 请逐题作答，完成后告知我。

---

## 问题 1

**上下文：** 模块 `auth` —— `src/auth/session.ts:47` 中的 `validateSession()` 函数
**受影响 Spec：** [`_yqn_refactor_sdd/auth/requirements.md`]
**问题：** session 是因不活跃而过期，还是仅按绝对时间过期？代码使用了 `lastActivity`，但看不到过期逻辑。
**影响：** 若是按不活跃过期，spec 需要补充最大空闲时间与续期行为。

**回答：** <!-- 在此填写 -->

---

## 问题 2

**上下文：** 模块 `orders` —— `src/orders/constants.ts:12` 中的常量 `MAX_ITEMS_PER_ORDER = 50`
**受影响 Spec：** [`_yqn_refactor_sdd/orders/requirements.md`]
**问题：** 每单 50 项的限制是业务规则，还是临时技术上限？是否计划提升？
**影响：** 若属业务规则，需作为 🟢 写进约束；若属技术限制，则应是 🟡 并记入未来复核。

**回答：** <!-- 在此填写 -->
```
