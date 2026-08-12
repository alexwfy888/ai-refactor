# YQN-Refactor 项目整体流程详解

> 版本：1.0.0 | 作者：yqn | 许可：MIT

## 1. 项目定位

YQN-Refactor 是一个**逆向文档工程框架**，核心使命：将遗留系统的代码转化为 AI 编码代理可执行的、可追溯的**操作性规范（operational contracts）**。

它不是给人类读的文档，而是让 AI 代理能够安全地演进系统的**操作契约**。

### 解决什么问题

大多数生产系统积累了多年的隐性知识：隐含的业务规则、未文档化的架构决策、埋藏在没人敢碰的代码中的关键逻辑。AI 代理依赖规范才能安全运行，但对于遗留系统没有规范。**YQN-Refactor 是遗留系统和 AI 代理之间的桥梁。**

---

## 2. 核心架构

### 2.1 技术栈

| 层级 | 技术 |
|------|------|
| 运行时 | Node.js >= 18.20.2，ESM 模块 |
| CLI 框架 | 原生 process.argv 解析 + 动态 import |
| 交互 | inquirer（问答提示）、chalk（终端着色）、ora（进度动画） |
| 版本管理 | semver |
| AI 代理 | 纯 Markdown 指令文件（SKILL.md），不依赖任何 LLM SDK |
| 可视化 | Three.js（3D Code City）、D3.js（力导向图）、Highcharts（图表） |

### 2.2 设计哲学

- **零密钥依赖**：不请求、不存储、不传输任何 LLM API 密钥，所有智能委托给用户环境中已有的 AI 代理
- **严格隔离**：所有写入仅限 `.yqn-refactor/`、`_yqn_refactor_sdd/`，绝不修改原始项目文件
- **幂等安装**：SHA-256 manifest 跟踪文件，更新时检测用户修改，永不覆盖自定义内容
- **多引擎兼容**：支持 13 种 AI 编码引擎（Claude Code、Codex、Cursor、Gemini CLI 等）

---

## 3. CLI 命令与安装流程

### 3.1 可用命令

```bash
npx yqn-refactor install          # 在项目中安装 YQN-Refactor
npx yqn-refactor status           # 显示当前分析状态
npx yqn-refactor update           # 更新代理到最新版本
npx yqn-refactor add-agent        # 添加代理
npx yqn-refactor add-engine       # 添加引擎支持
npx yqn-refactor uninstall        # 移除 YQN-Refactor
npx yqn-refactor export-diagrams  # 导出 Mermaid 图为 SVG/PNG
```

### 3.2 安装流程

```
npx yqn-refactor install
│
├── 1. 检查已有安装（.yqn-refactor/version）
├── 2. 检测 AI 引擎（detector.js 扫描 13 种引擎）
├── 3. 收集用户选择（prompts.js: 项目名/语言/引擎/代理/Git策略）
├── 4. 写入文件（writer.js）
│   ├── 复制 agents/ → .agents/skills/
│   ├── 渲染引擎入口文件（CLAUDE.md/AGENTS.md 等）
│   └── 创建 .yqn-refactor/ 结构（state.json/config.toml/plan.md 等）
├── 5. 生成 SHA-256 Manifest
└── 6. 输出安装摘要
```

---

## 4. 核心流水线：Discovery（/yqn-refactor）

5 阶段顺序流水线，由 YQN-Refactor 代理（中央编排器）协调：

```
侦察阶段      深挖阶段        诠释阶段       生成阶段     评审阶段
Scout → Archaeologist → Detective/Architect → Writer → Reviewer
```

### 4.1 侦察阶段（Scout）

映射项目表面 → `.yqn-refactor/context/surface.json`

扫描：文件夹结构、编程语言、框架与依赖、入口点、外部集成、数据库

Scout 完成后询问用户：
- **文档深度**：必要(1) / 完整(2,默认) / 详尽(3)
- **规范组织方式**：按模块 / 按用例 / 按端点 / 混合 / 按功能 / 自定义

### 4.2 深挖阶段（Archaeologist）

逐模块深度分析：算法/控制流/数据结构/模块间依赖 → `code-analysis.md`

### 4.3 诠释阶段（Detective + Architect）

- **Detective**：业务规则、追溯性 ADR、状态机（Mermaid）、权限矩阵
- **Architect**：C4 图、完整 ERD、集成映射图、技术债务清单

### 4.4 生成阶段（Writer）

将分析结果转化为 SDD 操作性规范（每组件一份），含代码追溯性和置信度标记

### 4.5 评审阶段（Reviewer）

审查规范，发现不一致，与用户确认缺口

### 4.6 独立代理（可在任意阶段运行）

| 代理 | 职责 |
|------|------|
| Visor | 从截图文档化界面（静态，无需系统运行） |
| Tracer | 用 Playwright 在系统真实运行时动态追踪：遍历真实路由、提取交互逻辑与业务规则（表单校验/条件显隐/联动矩阵）、捕获真实接口契约与导航流程，并与静态分析交叉验证。支持两种入口：本地/测试系统 与 线上需登录的认证 URL（默认只读） |
| Data Master | 完整数据库分析 |
| Design System | 提取设计令牌 |

> **静态 vs. 动态**：Visor/Archaeologist 等基于代码与截图做*静态推断*；Tracer 在系统真实运行时做*动态实证*，把 🟡推断升级为 🟢已确认，并产出 `_yqn_refactor_sdd/runtime/`（routes.md / network-contracts.md / flows.md / discrepancies.md）。Tracer 为 opt-in 增强：严格只读、绝不触碰生产环境、凭据不落盘，从而保留框架"零运行依赖"的核心承诺。

### 4.7 置信度标记

| 标记 | 含义 |
|------|------|
| 🟢 CONFIRMED | 直接从代码提取，可引用文件和行号 |
| 🟡 INFERRED | 基于模式推断，可能有误 |
| 🔴 GAP | 无法从代码确定，需人类验证 |

### 4.8 状态持久化与恢复

每个检查点保存到 `.yqn-refactor/state.json`，中断后输入 `/yqn-refactor` 即可恢复。编排器主动检测上下文耗尽，提供暂停选项。

---

## 5. 工具范围

当前安装包仅包含 **12 个 skill**，聚焦逆向分析与文档化：Discovery 主链（Scout → Archaeologist → Detective/Architect → Writer → Reviewer）+ 运行时追踪（Tracer）+ 数据库/设计系统/界面分析（Data Master / Design System / Visor）+ 编排器与帮助（yqn-refactor / agents-help）。

**不包含**前向演进（Forward）、新建项目、迁移、文档站、定价等团队；相关命令不会出现在使用入口中。本工具到"产出可执行规范"为止，**不写业务代码、不做代码演进**。

---

## 6. 目录结构总览

### 源码仓库

```
yqn-refactor/
├── bin/yqn-refactor.js              # CLI 入口
├── lib/
│   ├── commands/               # 子命令（install/update/status/uninstall/add-agent/add-engine/export-diagrams）
│   ├── installer/              # 安装器核心（detector/prompts/writer/manifest/validator）
│   └── utils/                  # 工具函数（banner/json-safe）
├── agents/                     # 12 个 AI 代理技能定义（SKILL.md + references/）
├── templates/                  # 安装模板（config/state/engines）
└── package.json                # npm 包定义
```

### 安装后在目标项目中生成

```
<目标项目>/
├── .yqn-refactor/                   # 内部状态
│   ├── state.json              # 分析状态（phase/completed/checkpoints）
│   ├── config.toml             # 项目配置
│   ├── plan.md                 # 探索计划
│   ├── context/                # Scout/Archaeologist 产出
│   └── _config/                # SHA-256 manifest
├── _yqn_refactor_sdd/               # 规范产出
│   ├── code-analysis.md        # 技术分析
│   ├── domain.md               # 业务规则
│   ├── architecture.md         # 架构概览
│   ├── c4-*.md                 # C4 图
│   ├── erd-complete.md         # ERD
│   ├── sdd/*.md                # SDD 规范
│   ├── runtime/                # Tracer 运行时实证（routes/network-contracts/flows/discrepancies/screenshots）
│   └── traceability/           # 追溯矩阵
├── .agents/skills/yqn-refactor-*/   # 代理技能文件
└── CLAUDE.md / AGENTS.md       # 引擎入口文件
```

---

## 7. 完整数据流

```
npx yqn-refactor install → 检测引擎 → 收集选择 → 写入技能/配置/状态
                                                    │
                                                    ▼
用户输入 /yqn-refactor → 读取 state.json → 按阶段编排代理
│
├── Scout → surface.json → 用户选择深度/组织方式
├── Archaeologist → code-analysis.md（逐模块）
├── Detective → domain.md / state-machines.md / permissions.md
├── Architect → c4-*.md / erd-complete.md / architecture.md
├── Writer → sdd/*.md（操作性规范）
└── Reviewer → 交叉评审
│
▼  Discovery 完成 → _yqn_refactor_sdd/ 内生成完整可执行规范（流程终点）
```

---

## 8. 支持的 AI 引擎（13 种）

| 引擎 | 入口文件 | 激活方式 |
|------|---------|---------|
| Claude Code ⭐ | CLAUDE.md | /yqn-refactor |
| Codex ⭐ | AGENTS.md | yqn-refactor |
| Cursor ⭐ | .cursorrules | /yqn-refactor |
| Gemini CLI | GEMINI.md | /yqn-refactor |
| Windsurf | .windsurfrules | /yqn-refactor |
| Antigravity | AGENTS.md | /yqn-refactor |
| Kiro | (无) | /yqn-refactor |
| Opencode | AGENTS.md | yqn-refactor |
| Cline | .clinerules | /yqn-refactor |
| Roo Code | .roorules | /yqn-refactor |
| GitHub Copilot | .github/copilot-instructions.md | /yqn-refactor |
| Aider | CONVENTIONS.md | yqn-refactor |
| Amazon Q | .amazonq/rules/yqn-refactor.md | /yqn-refactor |

---

## 9. 关键设计原则

1. **绝不修改原始项目**：只在隔离目录内写入
2. **人工在环**：关键步骤间暂停，需用户确认“继续”
3. **检查点持久化**：中断可恢复
4. **上下文保护**：主动检测上下文耗尽，建议清理恢复
5. **幂等更新**：SHA-256 确保不覆盖用户修改
6. **置信度透明**：每个声明标记 🟢/🟡/🔴
