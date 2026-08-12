# 失败回派与复测闭环

对比失败项按固定闭环处理：补证据 → 归因 → 选 subagent → fix 提示派发 → 必要评审 → 复测 → 迭代/通过/阻塞。测试编排器本身不写业务代码。

## 1. 归因（先证据后回派）

按失败维度与证据定位归因，归因不清先补证据（请求/响应、console、pageerror、失败请求、对比差异、截图）再派：

| 归因 | 典型现象 | 回派 |
|---|---|---|
| 前端 | 页面/字段/列/按钮缺失或错位、前端校验/联动/显隐不对、交互不通、纯展示态错误 | `subagent yqn-agent-frontend` |
| 后端 | 接口缺失/契约不符、字段/枚举/默认值错、数据/状态不对、JOB/MQ/集成异常 | `subagent yqn-agent-backend` |
| 数据 | 环境数据缺失/不满足前置（非代码问题） | 造数（仅 qa 环境、非破坏优先）后复测；造不出 → BLOCKED |
| 环境 | 登录态失效、服务未起、配置缺失 | 修环境后复测；不可达 → BLOCKED |
| 需求 | 基线本身 🟡/待确认/data-unavailable，新旧都说不准 | 不强判，记开放问题交用户 |

跨端混合缺陷：拆成前端项、后端项分别回派，避免一个 agent 改两端。

## 2. fix 提示格式（派给前端/后端 agent）

```text
请基于当前需求包 `<REQ_DIR>` 的 `03-development/tasks.md`，修复重建对比测试发现的问题。

修复边界：
- 只修复下方 compare defects；不顺手处理列表外问题，不做无关重构。
- 不改另一端（<前端/后端> 的对端）业务代码；不改已通过部分行为（必须涉及时在回报说明）。
- 不直接勾选或改写 `tasks.md` 状态。
- 不手工编辑 `docs/product/changelog.md`。

定位：
- 关联任务 ID（按模块标签 [FE]/[BE]/[API]… 对照）：<Txxx 或 未定位>
- 任务正文：<粘贴 tasks.md 该任务，或说明无直接任务>
- 对比基线来源：_yqn_refactor_sdd/pages/<slug>/{test-cases.md, dynamic.md, requirements.md, apis/*.md}
- 三维开关：table_refactor=<yes|no>, api_refactor=<yes|no>, url_refactor=<yes|no>

待修复失败项（逐条）：
- DefectId <CMP-...> · 单元 <slug> · 维度 <功能行为/接口契约/URL映射/数据/环境/需求> · 预期(基线) <…> · 实际 <…> · 证据 <截图/trace/请求响应/console> · 修复目标 <…>
```

期望回报：

```text
FixResult: DONE | PARTIAL | BLOCKED
REQ: <docs/requirements/REQ-* 或 未定位>
Tasks: <Txxx 或 未定位>
FixedIssues: <逐条对应 DefectId 和修复方式>
FilesChanged: <修改文件路径>
Validation: <本 agent 执行的验证命令/页面/API 结果>
RemainingIssues: <未修复项和原因；没有写“无”>
Risks: <修复引入的新风险或波及面；没有写“无”>
Next: <建议主 Agent 评审 / 复测 / 补环境数据>
```

## 3. 复测闭环

```text
单元 FAIL
 → 归因 + 收证据
 → 回派对应 subagent（fix 提示）
 → 回报 DONE/PARTIAL（必要时 subagent yqn-agent-code-review 任务级评审）
 → 再派 test 子代理重跑该单元 E2E（按 e2e-compare.md 二维：功能 + 接口）
 → PASS：更新 04-qa/compare/<slug>.md 为 PASS（slug 含 `/` 时保留目录层级），记修复轮次
 → 仍 FAIL：带新证据再迭代（连续 2 轮不收敛则升级 BLOCKED 交用户）
```

## 4. 并发与写回纪律

- **测试可并发 ≤2**（不同单元）。
- **修复可并行**仅当：不同页面主路由、不同后端领域模块、不修改同一接口契约/同一批核心文件；否则**串行**。
- 同一接口契约被多页共用（基线 shared 接口）→ 该契约的后端修复**串行一次**，再复测所有相关单元。
- **报告与 tasks.md 写回始终串行**；测试/修复 subagent 不直接改 tasks.md 状态，由主 Agent 串行更新。

## 5. 必须评审的修复

以下修复在复测前必须派 `subagent yqn-agent-code-review` 做任务级或缺陷级评审：

- shared API、后端契约、枚举、权限、状态机、JOB/MQ、第三方集成。
- 公共前端组件、公共表格/表单封装、跨多个调度单元的修复。
- 一次修复影响多个 `DefectId` 或多个 `Txxx`。

只改文案、选择器、样式对齐且复测覆盖充分时可以跳过评审，但必须把跳过原因写进单元 compare 报告。
