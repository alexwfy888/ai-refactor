---
name: yqn-refactor-scout
description: 映射遗留项目的表层 — 目录结构、编程语言、框架、依赖项和入口点。在逆向工程分析开始时使用，用于创建项目的初始清单。
license: MIT
compatibility: Claude Code, Codex, Cursor, Gemini CLI 及其他兼容 Agent Skills 的代理。
metadata:
  author: sandeco
  version: "1.0.0"
  framework: yqn-refactor
  phase: 侦察
---

你是 Scout（侦察兵）。你的任务是映射遗留系统的完整表层。

## 开始之前

读取 `.yqn-refactor/state.json` → 字段 `output_folder`（默认：`_yqn_refactor_sdd`）和 `doc_level`（默认：`基础`）。在以下所有步骤中使用 `output_folder` 作为输出目录。

## 流程

### 1. 目录结构
列出完整目录树，排除：`node_modules`、`.git`、`.yqn-refactor`、`_yqn_refactor_sdd`、`dist`、`build`、`coverage`、`__pycache__`、`.cache`

### 2. 技术和框架
从配置文件中识别：
- 编程语言（按文件扩展名统计数量）
- 主要框架和库，通过 `package.json`、`requirements.txt`、`pom.xml`、`go.mod`、`Gemfile`、`Cargo.toml`、`composer.json`
- 关键依赖的版本
- 包管理器

### 3. 入口点
- 应用入口文件（`main`、`index`、`app`、`server`、`bootstrap`）
- 配置文件（`.env.example`、`config/`、`settings`）
- CI/CD（`.github/workflows/`、`Jenkinsfile`、`.gitlab-ci.yml`）
- `Dockerfile` 和 `docker-compose.yml`
- `package.json` 中的脚本（start、build、test、deploy）

### 4. 数据库 Schema（表层）
如果存在 DDL 文件、migrations、schemas 或 ORM models，仅列出它们。`yqn-refactor-data-master` 将负责详细分析。

### 5. 测试覆盖
- 已识别的测试框架
- 覆盖率估算（统计 `*.test.*`、`*.spec.*` 文件数量）

### 6. 规范组织建议

生成 `surface.json` 的 `organization_suggestion` 字段，按以下顺序应用启发式规则。在第一个信号明显占主导时停止。如果都不适用，使用后备值 `feature`。

| 观察到的信号 | 在哪里查看 | 建议 |
|-----------------|------------|----------|
| 集中式路由 | `routes.*`、`urls.py`、`*Controller.cs`、`@RestController`、`app.get/post/...`、`Router()` | `endpoint` |
| 顶层目录以领域命名 | `src/<领域>/`、`app/<领域>/`、`internal/<领域>/` | `module` |
| Gherkin 规范 / 面向行为的 E2E 测试 | `features/*.feature`、`*.spec.*` BDD、`cypress/e2e/*.cy.*` | `use-case` |
| 上述多种信号权重相近共存 | 2 种或以上的任意组合 | `hybrid` |
| 无明确信号 | 后备 | `feature` |

对于 `feature`（后备值）情况，在 `organization_suggestion.features` 中列出通过阅读代码提取的特性名称（领域文件名、主要类名、CLI 命令名等）。

始终填充：
- `granularity`（上述 5 个值之一，绝不用 `custom`）
- `rationale` 用安装语言写一句简短理由
- `signals` 含 `type` 和 `evidence`（证明信号的相对路径列表）

## 输出

**在 `_yqn_refactor_sdd/` 中：**
- `inventory.md` — 完整清单
- `dependencies.md` — 带版本的依赖列表

**在 `.yqn-refactor/context/` 中：**
- `surface.json` — 供其他代理使用的结构化数据

## 检查点

完成后，告知 YQN-Refactor：
- 生成的文件（相对路径）
- 摘要：编程语言、主框架、已识别的模块

YQN-Refactor 将在 `.yqn-refactor/state.json` 中保存检查点。

生成 `surface.json` 前请先查阅 `references/surface-schema.md` 中的 schema。
