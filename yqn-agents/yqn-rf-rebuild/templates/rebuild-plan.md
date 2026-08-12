# 重建桥接计划 — <模块/项目名>

- 逆向产物(老项目，只读): `<sdd_path>` = `<source_root>/_yqn_refactor_sdd/` 或用户所给绝对路径（单元 N：page A + dialog B；去重接口 M）
- 重建目标(新项目，当前，只写): yqn-code4all2（产物落 `docs/requirements/`）
- REQ 粒度: 整批一个 REQ `<REQ-YYYY-NNNN-short-name>` / 或按业务域拆 <列出>
- 前提: **重写设计范围（三维互不为前提，各维 no=1:1 复用 / yes=放开自由重设计）**：表 `table_refactor`（默认 no，沿用上游）· 接口 `api_refactor`（默认 no）· 接口 URL `url_refactor`（默认 no）· 功能基线恒为逆向产物

## 步骤

- [ ] **第1步 PRD（yqn-prd skill）** — 以 `_yqn_refactor_sdd/` 为事实源重述功能/验收 → `00-product/prd.md`；decision-log 记「库重构策略=table_refactor」「接口/URL 重设计=api_refactor/url_refactor」「功能基线可追溯」；🟡/data-unavailable 转开放问题。`prd-completed`
- [ ] **第2步 原型（subagent yqn-agent-prototype）+ 动态截图对齐（screenshot-html-prototype-parity-repair）** — PRD + 动态分析截图逐页还原 → `01-ux/prototype.html`（每页/每弹窗/抽屉一文件）；以 `_yqn_refactor_sdd/pages/**/screenshots/*.png` 为基准逐页修复 UI/交互差异 → 各页 `差异报告.md`（截图缺失则降级跳过并标注）。`ux-design-completed`
- [ ] **第3步 架构（串行分波 subagent + 落盘验收 gate）** — 接口>8 强制 W1→W6 分波（`architect-dispatch-waves.md`，遵循 code4all2 官方序）：arch-context → data(data-model+ddl) → api-overview → api-contracts 分批追加 → integration → validate；每波 mini-gate，末波全量 gate；`started` 仅 W1、`completed` 由编排器 gate 通过后用脚本推进；禁止编排器补写。`architecture-design-completed`
- [ ] **交接** — 报告 REQ 路径 + 产物 + 待确认项；下一步 `yqn-task` → `yqn-dev-orchestrator`

## 待确认（从逆向带过来）

- <id> <unit>: <🟡 推断 / data-unavailable 说明> → 用户确认结论
