# 第2步 原型输入（派发 `subagent yqn-agent-prototype`）

目标：按 `00-product/prd.md` + **动态分析截图**逐页还原旧系统 UI，产出 `01-ux/prototype.html`（多文件，每页一个 HTML）。动态分析截图是旧界面实拍，是最强还原参照。

> **路径基准**：下文 `_yqn_refactor_sdd/...`（截图、`dynamic.md` 等）均相对**逆向产物根 `<sdd_path>`（老项目，绝对路径，由编排器激活时确定）**，不是当前新项目目录；派发时替换成实际绝对路径。`docs/requirements/...` 才是当前新项目路径。

## 派发提示固定结构

```text
任务：基于本 REQ 的 PRD 与逆向重构截图，生成忠实还原旧系统的 HTML 原型。

事实源（按此还原，不臆造）：
- PRD: docs/requirements/<REQ>/00-product/prd.md
- 旧界面布局截图（每个布局视图一张：首屏 + 多 Tab/步骤/模式）: <sdd_path>/pages/<slug>/screenshots/*.png
- 字段/列/分区/状态/交互: <sdd_path>/pages/<slug>/dynamic.md（§2 区域、§4 控件含『区域』列）+ requirements.md（业务项）；截图给整体布局/样式，各数据态以文字说明为准

还原约束：
- 每个 page / linked-page 单元 → 一个全页面 HTML；每个 dialog 单元 → 对应页内的子页，**按老系统实际形态还原：弹窗就做弹窗、抽屉就做抽屉，不可混用或互相替代**；入口固定 prototype.html。
- **布局/样式**以截图为参照，**字段/列/按钮/筛选/状态（空/错/加载等）**以 `dynamic.md` + `requirements.md` 文字说明为准（截图不逐态，不要因为某态没截图就省略它）；都没覆盖处标「待确认」，不自行扩写。
- 只表达页面结构与轻量交互，不接真实接口、不实现真实鉴权（接口在架构阶段处理）。
- 平台规范按 yqn-html-prototype-generate 的目标平台规范执行；如未确定平台先问用户。

输出：docs/requirements/<REQ>/01-ux/ 下多文件 HTML（含批注系统），入口 prototype.html。
```

## 还原映射（逆向 → 原型）

| 原型要素 | 逆向来源 |
|---|---|
| 页面/弹窗/抽屉清单 | `index.md` 调度单元清单（page + linked-page + dialog） |
| 页面布局/区块/样式 | 各单元 `screenshots/` 布局截图（每个布局视图一张：首屏 + 多 Tab/步骤/模式各一张）+ `dynamic.md` §2 区域说明（只看主体区，忽略全局左侧/顶部导航除非 PRD 要求） |
| 字段/列/表单项 + **分区/分组/版式** | `requirements.md` F* 输入字段与展示结果（业务项）+ `dynamic.md` §4「可见控件」的『区域』列（字段属哪个区/分组）+ 布局截图（版式参照） |
| 按钮/操作/行操作 | `requirements.md`「按钮→接口映射」的按钮列（接口本身原型不接） |
| 状态/空态/错误态/加载态 | `dynamic.md` 的初始化与各态文字说明（截图只给布局、不逐态；gated 态若补采到则附图） |
| 路由跳转/弹窗/抽屉触发 | linked-page / dialog 单元的 `open_path`（从父页哪个入口打开/跳转） |

## 注意

- 原型阶段**不引入接口与数据真值**，只还原界面与交互骨架。
- 若还原中发现 PRD 缺字段/状态（截图有、PRD 漏），按 prototype agent 规则：**先回 yqn-prd 补 PRD**，再继续原型，不只改 HTML。
- **动态截图对齐衔接**：原型初稿交回后，编排器会用 `screenshot-html-prototype-parity-repair` 以 `_yqn_refactor_sdd/pages/**/screenshots/*.png` 为基准逐页修复 UI/交互差异，并用 `dynamic.md` 补充状态/控件/open_path 说明；本阶段仅做截图基准对比。因此初稿要尽量把**页面/弹窗/抽屉结构、字段、列、状态（空/错/加载/hover/选中）齐全**，便于截图对齐；缺的标 `待确认`，不臆造。
