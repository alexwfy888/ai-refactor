# 第1步 PRD 输入组织（喂给 `yqn-prd` skill）

目标：用逆向 `_yqn_refactor_sdd/` 作为"现有输入"，驱动 yqn-prd 以**创建意图**产出忠实复述存量功能的 `00-product/prd.md`。yqn-prd 自己负责建 REQ 包、写前置元数据、推 changelog——本步只负责把素材整理清楚交给它。

> **路径基准**：下文输入清单里的 `_yqn_refactor_sdd/...`、`pages/**`、`index.md` 等，均相对**逆向产物根 `<sdd_path>`（老项目，绝对路径，编排器激活时确定）**，不是当前新项目目录。

## 交给 yqn-prd 的固定话术（要点）

> 这是**存量系统重建**，不是产品再设计。事实源是逆向重构产物 `_yqn_refactor_sdd/`：里面已按"页面/弹窗/抽屉可重建单元"拆好了**功能清单、业务规则全集（校验/联动/显隐/权限/状态流转）、按钮→接口映射、界面截图**。请据此重述为 PRD 的功能需求与验收标准，保持与各单元 1:1 可追溯；**不要发明新功能、新字段、新规则**。数据库是否重构属架构阶段事项（按 table_refactor 决定），PRD 不写库表设计；接口契约与 URL 是否重设计（按 api_refactor / url_refactor，激活时确认、不以表是否重构为前提）同属架构阶段事项，PRD 只写功能与验收、不写接口契约与接口 URL。逆向标注的 🟡 推断 / data-unavailable / 待确认项请作为开放问题暴露，不要当成既定事实。

## 输入清单（提取，不整体灌入；大文件交子代理提取）

| 素材 | 来源 | 用途 |
|---|---|---|
| 调度单元清单 / 接口总览 / 待确认项 | `_yqn_refactor_sdd/index.md` | PRD 范围、功能分组、开放问题 |
| 功能清单 + 业务规则全集 | 各单元 `pages/**/requirements.md` 第2、3节 | FR 主体 + 验收口径来源 |
| 可见/可点条件、状态流转 | `requirements.md` F* 的"可见/可点条件" / 第3.4节 | 边界与权限/状态需求 |
| 界面截图 | `pages/**/screenshots/*.png` | 帮 PRD 校准页面与字段事实（截图为准） |
| 交互/布局/空错态 | `pages/**/dynamic.md` | 补充交互与异常路径需求 |

## 映射约定（逆向 → PRD）

- 一个 **page / linked-page 单元** → PRD 里一个功能分组/页面；其每个 **F\<n\> 功能** → 一条或一组 FR（沿用稳定 ID 思路）。linked-page 需保留来源 `parent_slug/open_path`，说明它由哪个列表/入口页跳转进入。
- **dialog 单元**（弹窗/抽屉）→ 归并到其父 page / linked-page 的功能分组下，作为子功能 FR。
- `requirements.md` 第3节业务规则 → PRD 的校验/规则与验收标准；**Gherkin 验收**已在逆向 `test-cases.md`，可作为验收来源参考，PRD 仅写验收口径不写 Gherkin。
- 外部接口/第三方依赖属技术实现 → 不写进 PRD 正文，留给架构阶段（必要时进 `addendum.md`）。

## decision-log 必记

1. 数据库重构策略（据上游 `table_refactor`）：`no`=不重构、复用现有库表；`yes`=重新设计库表（具体设计在架构阶段）。按第1步读到的值如实记录。
2. 接口/URL 重设计（`api_refactor` / `url_refactor`）：激活时确认（不以表是否重构为前提），默认 `no`=复用逆向契约与老 URL；`yes`=对应维度在原型/架构阶段**放开自由重设计**。如实记录用户取值（只记新项目、不回写老项目）。
3. 功能基线 = `_yqn_refactor_sdd/`，逐单元可追溯；PRD 为存量重述，非新设计。
