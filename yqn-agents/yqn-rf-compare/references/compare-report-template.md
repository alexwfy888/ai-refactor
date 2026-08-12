# 对比测试报告模板（`04-qa/compare-report.md`）

```markdown
# 重建对比验收报告 — <模块/REQ 名>

- REQ: <docs/requirements/REQ-*>
- 逆向基线: `_yqn_refactor_sdd/`
- 新系统: <base_url>   旧系统(实时对比): <base_url / 未用>
- 对比口径: table_refactor=<no/yes>，api_refactor=<no/yes>，url_refactor=<no/yes>，实时数据对比=<是/否>，旧契约对比=<是/否>，旧URL对比=<是/否>
- 执行时间: <date>

## 逐单元结果
| slug | kind | 结论 | 失败条数 | 关联缺陷 | 迭代轮次 | 报告 |
|---|---|---|---|---|---|---|
| <slug> | page | PASS | 0 | — | 1 | 04-qa/compare/<slug>.md |
| <linked-page-slug> | linked-page | PASS | 0 | — | 1 | 04-qa/compare/<linked-page-slug>.md |
| <slug>/<子页面> | dialog | FAIL→PASS | 2 | CMP-<slug-safe>-1,CMP-<slug-safe>-2 | 2 | 04-qa/compare/<slug>/<子页面>.md |
| <slug> | page | BLOCKED | 1 | CMP-<slug>-3 | — | 04-qa/compare/<slug>.md |

> `slug` 含 `/` 时报告路径保留目录层级；缺陷 ID 使用 `slug-safe`（将 `/` 替换为 `-`）。

## 缺陷汇总（按归因）
### 前端
| ID | 单元 | 现象 | 修复状态 | 修复任务/agent | 复测 |
|---|---|---|---|---|---|
### 后端
| ID | 单元 | 接口/契约 | 现象 | 修复状态 | 复测 |
|---|---|---|---|---|---|
### 数据 / 环境 / 需求（BLOCKED / 待确认）
| ID | 单元 | 类型 | 说明 | 交用户结论 |
|---|---|---|---|---|

## 覆盖度
- 单元: <N PASS / M 总>（page A + linked-page B + dialog C）
- 接口契约对比: <已对比 X / 总 Y>
- 未覆盖 / 跳过: <项 + 原因；含基线行依赖缺口（R5 `needs-recapture` 未补回 → 无基线可比，记 BLOCKED）>

## 结论
- 验收结论: 通过 / 有条件通过 / 不通过
- 是否可进入发布: <是/否 + 依据>
- 待用户决策: <BLOCKED 项 / 基线 🟡 待确认项清单>
```
