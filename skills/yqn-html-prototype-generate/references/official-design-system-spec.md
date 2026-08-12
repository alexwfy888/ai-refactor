# 官网设计规范限制

用于 `官网` 布局模板。生成 HTML 必须保留官网顶部信息栏与主导航，同时主体采用白色内容面板、状态 Tab、筛选区、工具栏和商品列表表格。

当页面为新增、编辑、复制、配置等表单页时，必须额外遵守 `official-form-design-system-spec.md`。

当页面为详情、查看、只读信息、操作日志等详情页时，必须额外遵守 `official-detail-design-system-spec.md`。

## Token

```css
:root {
  --official-primary: #1195f5;
  --official-primary-hover: #0b83e6;
  --official-primary-soft: #e8f5ff;
  --official-orange: #ff5b3f;
  --official-page: #f4f6f8;
  --official-surface: #ffffff;
  --official-line: #dfe4ea;
  --official-line-soft: #edf1f5;
  --official-table-head: #f5f7fa;
  --official-table-zebra: #fbfcfd;
  --official-text: #20262d;
  --official-muted: #6b7580;
  --official-link: #008de8;
  --official-topbar-height: 32px;
  --official-nav-height: 44px;
  --official-sidebar-width: 56px;
  --official-control-height: 30px;
  --official-radius: 3px;
}
```

## 字体与字号

- 字体使用系统无衬线字体。
- 全局默认字号：12px。
- 官网导航：14px。
- Logo：28px，蓝色，字重 800。
- 页面标题：16px，字重 700。
- 表格、筛选标签、按钮：12px。
- 表头字重 700，普通正文 400。

## 颜色

- 主色使用官网蓝 `#1195f5`。
- Logo、当前导航、当前 Tab、主按钮、链接操作使用蓝色。
- 角标数量使用橙红色 `#ff5b3f`。
- 页面背景使用浅灰 `#f4f6f8`。
- 内容面板和导航使用白色。
- 表头使用浅灰 `#f5f7fa`。
- 表格横向行分隔线和输入框边线使用 `#dfe4ea`。

## 尺寸

- 顶部信息栏高度：32px。
- 主导航高度：44px。
- 左侧图标栏宽度：56px。
- 图标按钮尺寸：32px。
- 页面标题区高度：40px。
- 状态 Tab 高度：40px。
- 输入框、下拉框、按钮高度：30px。
- 带图标输入框图标区宽度：30px。
- 表头高度：34px。
- 表格行高：42px 左右，可因多行内容增高。

## 间距

- 主内容边距：16px - 18px。
- 筛选区内边距：12px 14px。
- 筛选项列间距：28px。
- 筛选项 label 与控件间距：8px。
- 工具栏按钮间距：8px。
- 表格单元格水平内边距：8px。

## 边框与圆角

- 常规边框统一 `1px solid var(--official-line)`。
- 输入框、按钮、图标按钮圆角为 `3px` 或 `4px`。
- 内容面板使用浅边框和轻阴影。
- 官网工作台不使用营销页大圆角、渐变 Hero 或大面积阴影。

## 顶部导航限制

- 官网模板必须保留顶部信息栏和主导航。
- 当前导航使用底部蓝色 3px 线条。
- 导航角标使用小型橙红色胶囊。
- 不得把官网页面改成 work / WMS 的深色左侧文字菜单。

## 筛选与表格限制

- 列表页必须包含状态 Tab、筛选区、工具栏和表格。
- 筛选区默认四列布局。
- 工具栏按钮位于筛选区下方右侧。
- 表格首列可为复选框，操作列可多行展示。
- 表格字段较多时允许横向滚动。
- 官网表格禁止竖向列分隔线：
  - `th` / `td` 不得设置 `border-left` 或 `border-right`。
  - 表格不得使用完整网格线样式。
  - 仅允许使用 `border-bottom` 做横向行分隔。
  - 列之间通过内边距、列宽和文本对齐区分。

## 交互状态

- hover：表格行浅蓝底，按钮边框或文字变蓝。
- focus：输入框蓝色边框和轻外发光。
- active：顶部导航 / 状态 Tab 使用蓝色下划线。
- selected：左侧图标栏当前项蓝底白字。
- disabled：灰底、灰字、弱边框。
- error：红色边框和错误提示。

## 布局限制

- 官网页面必须体现“官网顶部导航 + 业务工作台内容”的组合。
- 主体内容不得脱离官网导航单独展示。
- 不得使用营销 Hero、CTA 大卡片作为默认结构；除非用户明确要求官网营销页。
- 不得混用 work 后台深色侧边文字菜单或 WMS 模块树。
