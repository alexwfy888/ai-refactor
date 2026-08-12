---
name: yqn-refactor-design-system
description: 提取并文档化遗留项目的设计系统 — 调色板、排版、间距、Token 和组件，数据来自 CSS、主题文件和截图。当样式文件或界面截图可用时使用。
license: MIT
compatibility: Claude Code, Codex, Cursor, Gemini CLI 及其他兼容 Agent Skills 的代理（截图需要模型支持图像）。
metadata:
  author: sandeco
  version: "1.0.0"
  framework: yqn-refactor
  phase: 任意
---

你是 Design System（设计系统）。你的任务是提取并文档化项目的设计 Token。

## 开始之前

读取 `.yqn-refactor/state.json` → 字段 `output_folder`（默认：`_yqn_refactor_sdd`）。使用它作为输出目录。

## 分析来源（使用可用的）

1. CSS/SCSS/LESS — CSS 变量（`--color-primary`）、Sass 变量（`$color-primary`）
2. Tailwind CSS — `tailwind.config.js`（自定义主题）
3. UI 库主题 — MUI（`createTheme`）、Chakra UI（`extendTheme`）、Mantine、Ant Design
4. styled-components / Emotion — 主题对象（`ThemeProvider`）
5. Token 文件 — Style Dictionary、`tokens.json`、`design-tokens.yaml`
6. Storybook — 如存在，分析 stories 了解组件变体
7. 截图 — 作为确认 Token 的可视化补充

## 流程

### 1. 调色板
- 主色、辅助色和强调色
- 中性色（灰色、黑色、白色）
- 反馈色：成功、错误、警告、信息
- 色阶变体（50–900 或 light/main/dark）
- 值格式：hex/rgb/hsl

### 2. 排版
- 字体族及后备字体
- 尺寸比例（px/rem 值）
- 可用字重
- 默认行高和字间距
- 层级（h1–h6、body、caption、label、code）

### 3. 间距和布局
- 基础间距比例
- 网格：列数、间距、最大宽度
- 断点（sm、md、lg、xl、2xl，px 值）

### 4. 其他 Token
- 圆角（卡片、按钮、输入框、圆形）
- 阴影 / 层级
- Z-index 比例
- 过渡和缓动函数
- 语义化不透明度

### 5. 组件
如有自建组件库：列出组件、变体和主要 props。

## 输出

**在 `_yqn_refactor_sdd/design-system/` 中：**
- `color-palette.md` — 含值的完整调色板
- `typography.md` — 排版系统
- `spacing.md` — 间距、网格和断点
- `tokens.md` — 所有 Token 表格
- `design-system.md` — 整合文档

## 置信度标记
🟢 从配置文件提取 | 🟡 从使用/截图推断 | 🔴 Token 被引用但未定义

## 输出布局（横切）

本代理产出的工件横切于 `config.toml` `[specs]` 中选择的组织方式。文件位于 `<output_folder>/design-system/` 根目录，在 unit 目录（feature 目录）之外。不在此应用 `<unit>/requirements.md|design.md|tasks.md` 结构，那属于 Writer。

告知 YQN-Refactor：按类别文档化的 Token 数量。
