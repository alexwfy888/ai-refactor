# YQN 重构 Pipeline 执行计划（4 步版）

> 由 `yqn-rf-pipeline` 维护。每步完成后打勾并记检查点。状态明细见 `.yqn_refactor_pipeline/state.json`。

## 输入

- 项目：`<项目名>`
- 仓库：be=`<be_repo>` / fe=`<fe_repo>` / schema=`<schema_root>`
- 运行环境：`<base_url>`（env=`qa`，登录=`<manual/auto>`）
- 待重构页面 URL：见下表

## 步骤进度

- [ ] **第1步 收集（store）** — URL 列表落成 `pages[]`（kind=page），建 `_yqn_refactor_sdd/` 骨架 + index 骨架
- [ ] **第2步前置** — 业务站每域 headed 集中登录一次 + 登录态共享自检 gate（通过→并行 headless；否则→串行 headed）
- [ ] **第2步 动态分析（dynamic）** — 按单元分波 fan-out（并发≤2）：wave1 跑 page 单元 + 上报关联跳转页/弹窗/抽屉清单 → 编排器追加 linked-page / dialog 单元 → wave2..N 跑新增单元，直到无新增；产各单元 `dynamic.md` + **`test-cases.md`（端到端验收用例）** + 截图 + 真实后端 URL；🚧 barrier-dyn
- [ ] **第3步前置** — ops 集中登录 + 建 `endpoint_registry`（去重/定 owner/标 external）+ 批量解析低代码
- [ ] **第3步 代码分析（analyze）** — 按单元 fan-out（并发≤2）：定位+分析前后端 → 需求/表（校验规则全集进 requirements §3）；apis 按 owner 去重（shared 落全局 `apis/`，重单元按接口分批）；标出「条件可见/可点」入口→ `conditional_captures`
- [ ] **第3步收尾 条件补采（recapture）** — 串行 headed，仅 qa 环境：按条件构造状态补截图；造不出数据→ `data-unavailable` 记报告；🚧 barrier-recapture
- [ ] **第4步 校验修正（verify）** — 第一段每单元 reviewer（mode=unit）用运行时（含补采）校验并修正；第二段-A（mode=global-reconcile）跨页对账 + 产 index/verify-report + 收齐 `pending_confirmations`；第二段-B（mode=global-aggregate×3，并发≤2）分别产 tables-global/enums-global/dependencies-global
- [ ] **交付前 推断确认（confirm）** — 编排器把 🟡 推断 / 未解冲突 / data-unavailable 逐条交用户确认 → 回写文档

## 调度单元清单（page + linked-page + dialog）

| slug | kind | URL / open_path | 真实后端接口数 | 动态分析 | 代码分析 | 置信度 |
|---|---|---|---|---|---|---|
| `<slug>` | page | `<url>` | — | ⬜ | ⬜ | — |
| `<linked-page-slug>` | linked-page | `<url/open_path>` | — | ⬜ | ⬜ | — |
| `<slug>/<子页面-slug>` | dialog | `<open_path>` | — | ⬜ | ⬜ | — |

## 检查点 / 恢复

- 最近完成步骤：`<phase>`
- 失败单元：`<failures>`
- 恢复方式：新会话输入 `/yqn-rf-pipeline`，从未完成单元/步骤继续。
