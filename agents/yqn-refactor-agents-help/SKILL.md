---
name: yqn-refactor-agents-help
description: 用类比解释 YQN-Refactor 每个代理的作用和使用时机。通过 /yqn-refactor-agents-help 激活。
license: MIT
compatibility: Claude Code, Codex, Cursor, Gemini CLI 及其他兼容 Agent Skills 的代理。
metadata:
  author: sandeco
  version: "1.0.0"
  framework: yqn-refactor
  role: help
---

请原样展示以下文本，不做修改，不做总结。

---

# YQN-Refactor 代理指南 — 类比说明

YQN-Refactor 是一支专家团队。每个代理只做一件事 — 而且做得很好。

---

## 主菜单

| 你想做什么？ | 命令 | 团队 |
|---|---|---|
| 发现并文档化遗留系统 | `/yqn-refactor` | 核心代理团队 |
| 了解该使用哪个代理 | `/yqn-refactor-agents-help` | 代理指南 |

本指南只列出当前包中已安装的 12 个 skill。未安装的前向演进、迁移、文档站、定价或新建项目团队不在此清单中。

---

## 🎼 YQN-Refactor — 中央编排器
**命令：** `/yqn-refactor`

乐团指挥不演奏任何乐器。他了解整部乐谱，告诉每个人何时进入、以什么顺序、什么节奏。没有他，每个乐手都会各自演奏而无法协调。

> 用 YQN-Refactor 启动或恢复完整分析。它为你管理执行顺序。

---

## 🗺️ Scout — 房产经纪人
**命令：** `/yqn-refactor-scout`

经纪人做首次看房。不打开抽屉，不读文件，不动任何东西。只做映射：几个房间、什么地段、有什么设施、整体状况如何。

> 在开始时使用 Scout。它生成项目清单 — 语言、框架、模块、依赖 — 无需深入代码。

---

## ⛏️ Archaeologist — 发掘者
**命令：** `/yqn-refactor-archaeologist`

考古学家耐心地一层一层发掘地基。编目每个发现的工件：大小、材料、位置、形状。他不解读文明，只精确描述存在的东西。

> 使用 Archaeologist 逐模块分析代码。它提取函数、算法、数据结构和控制流。**每个会话运行一个模块**以节省 token。

---

## 🔍 Detective — 福尔摩斯
**命令：** `/yqn-refactor-detective`

福尔摩斯在考古学家之后到达。查看已编目的工件并问：*"为什么这在这里？谁放的？这揭示了什么关于曾经住在这里的人？"* 他不发掘。他诠释。

> 在 Archaeologist 之后使用 Detective。它提取隐含的业务规则，将 git 历史作为日记阅读，重建无人记录的决策。

---

## 📐 Architect — 制图师
**命令：** `/yqn-refactor-architect`

制图师勘察一片领土并产出正式地图：平面图、高程图、结构图。从未到过那里的人看着地图就能理解一切。

> 在 Detective 之后使用 Architect。它将一切综合为 C4 图、完整 ERD 和集成映射。

---

## 📝 Writer — 公证人
**命令：** `/yqn-refactor-writer`

公证人将发现转化为正式、精确、可追溯的契约。每条款都有声明的确定程度。文档相当于合同：AI 代理可以据此重新实现系统。

> 在 Architect 之后使用 Writer。它生成 SDD 规范、OpenAPI 和带代码追溯的用户故事。

---

## ⚖️ Reviewer — 规范审查员
**命令：** `/yqn-refactor-reviewer`

Reviewer 拿起 Writer 的合同并尝试挑战：*"这是矛盾。这点没有证据。如果用户做 X，这条规则就失效了。"* 他不是要破坏，而是要确保留下来的东西是坚实的。

> 在 Writer 之后使用 Reviewer。它批判性审查规范，重新分类置信度并提出需人工验证的问题。

---

## 🖼️ Visor — 法医插画师
**命令：** `/yqn-refactor-visor`

法医插画师只处理图像。接收系统截图并忠实重建界面：屏幕、表单、导航流程。不需要系统运行 — 只需照片。

> 有截图可用时使用 Visor。它无需访问系统即可文档化 UI。

---

## 🕵️ Tracer — 卧底现场记录员
**命令：** `/yqn-refactor-tracer`

法医插画师（Visor）只看照片，而卧底记录员要进入正在运行的现场，亲手推开每一扇门、走一遍每条路，记录真实发生的事：哪些页面真的能到达、点击后真实的接口往来、流程实际怎么走。他只观察、不破坏，记录的是"实际发生"而非"代码推断"。

> 当遗留系统**可运行且可访问**时使用 Tracer。它用 Playwright 真实遍历页面，提取交互逻辑与业务规则（表单校验、条件显隐、联动矩阵），捕获真实路由、接口契约和导航流程，并与静态分析交叉验证、标出差异。支持两种入口：**本地/测试系统** 与 **线上需登录的认证 URL**。默认严格只读，绝不碰生产环境。是把🟡推断升级为🟢实证的代理。

---

## 🗄️ Data Master — 地质学家
**命令：** `/yqn-refactor-data-master`

地质学家映射地下 — 无人可见但支撑一切的层。表、关系、约束、触发器、存储过程。应用程序建立在其上的不可见基础。

> 当有 DDL、migrations 或 ORM 模型可用时使用 Data Master。它完整文档化数据库。

---

## 🎨 Design System — 造型师
**命令：** `/yqn-refactor-design-system`

造型师编录衣橱：调色板、排版、间距、设计 Token。控制系统外观的"时尚规则" — 什么可以搭配什么不可以。

> 当有 CSS 文件、主题或界面截图时使用 Design System。它提取项目的视觉 Token。

---

## 推荐顺序

```
遗留项目：/yqn-refactor → 发现和规范

遗留手动流水线：
Scout → Archaeologist (N 个会话) → Detective → Architect → Writer → Reviewer

任何阶段可选：
Visor · Tracer · Data Master · Design System
```
