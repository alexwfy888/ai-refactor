# 探索计划 — {{PROJECT}}

> 由 YQN-Refactor 于 {{DATE}} 创建
> 完成后在每项任务前标记 ✅。
> 开始前可自由编辑此计划：添加、删除或重排任务。

---

## 阶段 1：侦察 🔍

- [ ] **Scout** — 目录结构与技术栈映射
- [ ] **Scout** — 依赖分析与包管理器识别
- [ ] **Scout** — 入口点、CI/CD 与配置识别

## 规约组织方式决策 🗂️

> 在 Scout 和 Archaeologist 之间，YQN-Refactor 会询问你希望如何组织规约（按模块、用例、端点、混合、功能或自定义）。选择将持久化到 `.yqn-refactor/config.toml` 的 `[specs]` 节中，后续执行不会再次询问。如需重新选择，手动删除该节即可。

## 阶段 2：深挖 🏗️

> Scout 完成侦察后，YQN-Refactor 会用实际模块填充此部分。

- [ ] **Archaeologist** — 分析 Scout 识别的模块

## 阶段 3：诠释 🧠

- [ ] **Detective** — Git 考古与回溯性 ADR
- [ ] **Detective** — 隐含业务规则与状态机
- [ ] **Detective** — 权限矩阵（RBAC/ACL）
- [ ] **Architect** — C4 图（Context、Containers、Components）
- [ ] **Architect** — 完整 ERD 与外部集成
- [ ] **Architect** — Spec Impact Matrix

## 阶段 4：生成 📝

- [ ] **Writer** — 按组件生成 SDD 规约
- [ ] **Writer** — OpenAPI（如适用）
- [ ] **Writer** — User Stories（如适用）
- [ ] **Writer** — Code/Spec Matrix

## 阶段 5：评审 ✅

- [ ] **Reviewer** — 规约交叉审核
- [ ] **Reviewer** — 与用户协同解决缺口
- [ ] **Reviewer** — 最终置信度报告

---

## 独立 Agent

> 这些 agent 在资源就绪后可随时执行——可在任何阶段运行。

- [ ] **Visor** — 通过截图分析界面
- [ ] **Tracer** — 通过 Playwright 进行动态分析（只读；需系统运行/可访问）。运行时证据：真实路由、真实 API 契约及与静态分析的差异。
- [ ] **Data Master** — 完整数据库分析
- [ ] **Design System** — 设计令牌提取
