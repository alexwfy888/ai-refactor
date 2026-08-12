# 交付物模板索引（page 与 dialog 通用）

各模板已拆成独立文件，放在 `templates/`。本页只放**公共说明**（目录结构 / 职责边界）与**索引**；写产物时打开对应模板文件照抄结构。
> 产出分工：单元级 requirements/tables/apis 由**第3步 analyze** 写 `pages/<slug>/`；`test-cases.md` 由**第2步 tracer** 产；全局产物由**第4步 reviewer** 聚合。

## 模板清单

**单元级**（每个 page / linked-page / dialog 单元一份，写入 `pages/<slug>/` 或其 dialog 子目录）：

| 产物 | 模板 | 一句话职责 |
|---|---|---|
| `requirements.md` | [`templates/requirements-template.md`](templates/requirements-template.md) | 要建什么：功能清单 + 业务规则全集 |
| `tables.md` | [`templates/tables-template.md`](templates/tables-template.md) | 本单元读写的存储对象（MySQL/ES/Redis），只含存储不含外部调用 |
| `apis/<接口>.md` | [`templates/apis-template.md`](templates/apis-template.md) | 一个接口一篇：请求格式/鉴权 + 契约 + 错误码/失败响应 + 固定参数 + 枚举 + 第三方依赖 + 中间件 |

> `test-cases.md`（端到端验收用例）**不在第3步产**——它是 E2E、由**第2步 tracer 跑 playwright 时一并产出**（模板使用 `yqn-rf-tracer` 技能下的 `references/test-cases-template.md`）。本步只把校验规则全集写进 requirements §3，第4步 reviewer 据此把缺的反例补进 test-cases。

**全局产物**（根 `_yqn_refactor_sdd/`，第4步第二段 reviewer 汇总产出）：

| 产物 | 模板 | 一句话职责 |
|---|---|---|
| `tables-global.md` | [`templates/tables-global-template.md`](templates/tables-global-template.md) | 全局存储清单 + 字段说明 + 表间关系 |
| `enums-global.md` | [`templates/enums-global-template.md`](templates/enums-global-template.md) | 全局枚举与静态变量去重汇总 |
| `dependencies-global.md` | [`templates/dependencies-global-template.md`](templates/dependencies-global-template.md) | 全局后端第三方依赖（跨进程/远程，带 Maven 坐标） |
| `index.md` | [`templates/index-template.md`](templates/index-template.md) | 重构规范总览：单元清单 + 接口总览 + 覆盖度 |

---

## 公共说明

三类**单元级代码分析产物**（第3步 analyze 产）：`requirements.md`（要建什么）/ `tables.md`（表）/ `apis/<接口>.md`（后端接口，**一个接口一篇文档**：请求格式/鉴权+契约+错误码+固定参数+枚举+依赖+中间件）。另有 `test-cases.md`（怎么验证）由**第2步 tracer** 产、`dynamic.md` 也在第2步产，本步只读引用。

> **目录结构（每个调度单元一份，自包含）**：page 单元 = 用户输入的 URL（`pages/<slug>/`）；linked-page 单元 = 页面内点击跳转出的独立路由页（`pages/<linked-page-slug>/`）；弹窗/抽屉是**独立 dialog 单元**（第2步编排器拆出），写在子文件夹 `pages/<slug>/<弹窗或抽屉-slug>/`。各单元都产**同结构、自包含**的 `dynamic.md` / `requirements.md` / `tables.md` / `apis/` / `test-cases.md` + 自己的 `screenshots/`；纯确认类（无独立接口）并入主页面。**每级自包含、不跨目录引用**（截图用本级 `screenshots/`，靠目录递归被发现，无需父子互相引用）。**apis 按 owner 归属**：shared 接口落全局 `_yqn_refactor_sdd/apis/`，独占接口落本单元 `apis/`。各模板对 page / linked-page / dialog 单元通用。

每条标置信度 🟢/🟡/🔴 与证据来源。功能描述用自然语言 + 复杂时配 mermaid，实现细节（节点 id / 代码行 / 类方法）只作证据附注。

**文档职责边界（别重复）：**
- 页面**交互过程/布局/截图** → 已在第2步 `dynamic.md`，这里只引用。
- `requirements.md` = **要建什么**：功能清单（可重建单元）+ 业务规则全集。
- `test-cases.md` = **怎么验证**：验收场景 + 断言（**第2步 tracer 产**）。**Gherkin 只写在 test-cases，requirements 不写 Gherkin。**
- `tables.md` = **只含存储对象**（MySQL/ES/Redis），外部调用/第三方接口绝不进此文件。
