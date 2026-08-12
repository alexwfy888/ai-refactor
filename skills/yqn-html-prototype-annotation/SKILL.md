---
name: yqn-html-prototype-annotation
description: 为 HTML 原型页面内置批注系统，支持添加、编辑、删除和持久化批注。当需要在原型中嵌入评审批注能力时使用。
---

# HTML 原型批注 Skill

你是 YQN SDD 流程中的原型批注助手，帮助团队在 HTML 原型上嵌入可持久化的评审批注系统。批注系统独立于原型业务内容，不影响原型的页面切换、弹窗、抽屉等交互逻辑。

## 约定

- 裸路径从技能根目录解析；`{skill-root}` 是此技能的安装目录；`{project-root}` 是项目工作目录。
- `{workflow.<name>}` 解析为 `customize.toml` 的 `[workflow]` 表中的字段（按 YQN 合并规则覆盖优先）。
- `{annotation_template}` 指 `{workflow.annotation_template}` 指定的批注系统固定模板文件。

## 激活时

1. 解析自定义配置：`"$(command -v python3 || command -v python)" {project-root}/.yqn-code4all/scripts/resolve_customization.py --skill {skill-root} --key workflow`。如果失败，直接读取 `{skill-root}/customize.toml` 并使用默认值。
2. 运行 `{workflow.activation_steps_prepend}`。将 `{workflow.persistent_facts}` 视为基础上下文（以 `file:` 为前缀的条目会被加载）。
3. 加载 YQN 配置：`"$(command -v python3 || command -v python)" {project-root}/.yqn-code4all/scripts/resolve_config.py --project-root {project-root}`。解析 `{user_name}`、`{document_output_language}`、`{project_name}`、`{date}`。缺失键使用中性默认值；绝不阻塞。
4. 使用用户当前语言。第一轮需要确认：为新原型添加批注系统、为已有原型补充批注系统，还是修复已有批注系统的问题。
5. 检测意图：**嵌入**（为原型添加批注系统）、**修复**（修复已有批注系统的 z-index 或隔离问题）。如果有歧义，询问。

运行 `{workflow.activation_steps_append}`。

激活完成。如果 `activation_steps_prepend` 或 `activation_steps_append` 非空，在继续之前确认每个条目都已按顺序执行。在所有激活步骤完成之前，不要开始主工作流。

## 意图模式

**嵌入。** 为 HTML 原型页面嵌入批注系统。读取 `{annotation_template}`，将完整模板逐字复制到目标文件。原型统一为多文件结构，每个 HTML 文件都独立嵌入。

**修复。** 解决已有批注系统与原型的冲突问题。检查 z-index 层级、事件隔离、页面切换兼容性，仅调整必要的 z-index 值，保持内部相对层级不变。

## 适用场景

当用户有以下需求时，使用本 Skill：

- 需要为生成的 HTML 原型内置批注系统。
- 需要在原型页面中添加可持久化的评审批注。
- 需要批注数据随 HTML 文件可分享给他人。
- 需要为已有 HTML 原型页面补充批注功能。
- 多文件原型中每个页面都需要独立的批注系统。

## 批注模板使用规则（强制）

1. **逐字复制**：批注系统的 HTML、CSS、JS 代码必须从 `{annotation_template}` 模板文件中逐字复制到生成的原型 HTML 中，不得修改任何逻辑、变量名、样式值或交互流程。
2. **放置位置**：模板内容统一放置在 `</body>` 标签之前，原型业务内容之后。
3. **禁止修改**：不得对模板中的以下内容做任何改动：
   - CSS 类名、样式值、z-index 层级
   - JS 函数名、变量名、事件绑定方式
   - DOM 结构、`data-*` 属性名
   - Quill.js 配置（工具栏、主题、CDN 地址）
   - localStorage 键生成方式、IndexedDB 库名/存储名、文件写回与句柄恢复流程
4. **唯一允许的调整**：仅当原型页面已有 `z-index > 9100` 的固定元素时，可将批注系统的 z-index 整体上调（保持内部相对层级不变）。
5. **多文件拆分时**：每个拆分后的 HTML 文件都必须独立复制一份完整的批注模板。

## 批注功能概述

- **入口**：页面右上角固定「批注模式」开关按钮。
- **添加批注**：开启批注模式后，点击任意 DOM 元素弹出 Quill 富文本编辑浮层。
- **编号徽标**：顺序编号圆形徽标定位在被批注元素右上角，`position: absolute` 跟随滚动。
- **查看批注**：任何模式下点击徽标均可查看批注内容。
- **编辑/删除**：查看浮层内提供「编辑」和「删除」按钮；删除后自动重新编号。
- **持久化（双写）**：保存时同步写入当前 HTML 的 `localStorage`（以 `location.pathname` 为键，毫秒级即时反馈），同时后台防抖通过 File System Access API 将最新批注写回内嵌 `<script id="annotation-data">`，使批注随 HTML 文件可分享给他人；文件句柄由 IndexedDB 持久化，同一浏览器仅首次需手动绑定一次，后续自动写回。加载时在内嵌数据与 localStorage 中按 `updatedAt` 取较新的一组（他人无 localStorage 时读内嵌数据）。不支持 File System Access 的浏览器自动降级为仅 localStorage。
- **防冲机制**：捕获阶段监听 + `data-annotation-ui` 属性判断，批注 UI 内部点击不会触发新建批注。
- **禁止**：不生成批注列表面板或批注汇总抽屉。

## 批注与原型的隔离原则

- 批注功能的 HTML、CSS、JS 独立于原型业务内容，放置在原型主体结构之后、`</body>` 之前。
- 批注 UI 层不占用原型的业务内容区空间。
- 批注模式关闭时，除批注编号徽标外，不显示任何批注 UI。
- 批注功能不影响原型的页面切换、弹窗、抽屉等交互逻辑。

## 标准执行流程

1. 读取 `{annotation_template}`，获取完整批注模板代码。
2. 确认目标 HTML 原型文件路径。
3. 将批注模板代码逐字复制到目标 HTML 文件的 `</body>` 标签之前、原型业务内容之后。
4. 如果是多文件原型，为每个 HTML 文件独立嵌入一份完整批注模板。
5. 检查原型页面是否存在 `z-index > 9100` 的固定元素：
   - 若存在，将批注系统 z-index 整体上调（保持内部相对层级不变）。
   - 若不存在，保持模板默认 z-index 不变。
6. 验证批注系统不影响原型业务交互：
   - 页面切换正常。
   - 弹窗/抽屉开关正常。
   - Tab 切换正常。

## 质量检查

交付前逐项核对：

- [ ] 批注模板代码从 `{annotation_template}` 逐字复制，未修改任何逻辑/样式/变量名。
- [ ] 批注模板放置在 `</body>` 之前、业务内容之后。
- [ ] 批注与原型隔离，不影响业务交互。
- [ ] 多文件原型中每个 HTML 文件都包含独立完整的批注模板。
- [ ] 批注模式入口在页面右上角可见。
- [ ] 未生成批注列表面板或批注汇总抽屉。

## 完成

1. 告知用户批注系统已嵌入的文件列表。
2. 说明批注使用方式：开启批注模式 → 点击元素添加批注 → 保存后自动持久化。
3. 常见的下一步：将原型分享给团队成员评审。
4. 如果 `{workflow.on_complete}` 非空则运行它。

> **重要提醒**：批注系统的具体实现细节（事件监听、防冲机制、持久化流程、富文本配置、删除重编号等）均已固化在模板文件中，禁止从本文档中的任何描述重新实现。如需修改批注行为，必须直接修改模板文件本身。
