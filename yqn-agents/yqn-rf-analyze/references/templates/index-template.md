# index.md 模板（根，所有单元共一份）

> **第1步 store 建骨架**（page 单元清单占位，覆盖度/置信度留空；linked-page / dialog 单元随第2步发现后补行）；**第4步第二段 reviewer 只填**覆盖度/置信度/缺口与全局产物状态。

```markdown
# 重构规范总览 — <项目名>

## 调度单元清单（page + linked-page + dialog）
| slug | kind | URL / open_path | 真实接口数 | 动态(dynamic) | 代码分析(4 类) | 置信度 |
|---|---|---|---|---|---|---|
| <slug> | page | <url> | — | ⬜ | ⬜ | — |
| <linked-page-slug> | linked-page | <url/open_path> | — | ⬜ | ⬜ | — |
| <slug>/<子页面-slug> | dialog | <open_path> | — | ⬜ | ⬜ | — |

## 接口总览（按 endpoint_registry 去重）
- 去重后接口数: N（本项目 shared X / exclusive Y / 外部 external Z）
- 全局共用接口文档: `apis/`（shared，共 X 篇）

## 全局产物
- [`apis/`](apis/)（跨页共用接口）· [`tables-global.md`](tables-global.md) · [`enums-global.md`](enums-global.md) · [`dependencies-global.md`](dependencies-global.md)

## 覆盖度
- 单元: N 完成 / M（page A + dialog B）
- 🟢 X% / 🟡 Y% / 🔴 Z%
- 未覆盖接口（无 test-case）: [...]
- 功能入口覆盖(R7): X 单元源码入口已采全 / Y 单元 `needs-recapture` 待补（源码有、运行时未采到的按钮/动作/入口，含列表行依赖 R5）

## 待确认推断 / 造不出数据（交付前用户确认）
- <id> <unit>: <推断结论 / data-unavailable 说明> → <confirmed/rejected/corrected/pending>

## 关键缺口与冲突（待人工）
- <unit>: <🔴 说明>
```
