# 后台表单设计规范限制

用于 `work后台` 和 `wms后台` 的弹窗 / 抽屉表单。统一布局规范的表单承载矩阵配合使用。

## Token

后台表单优先继承当前平台 token，同时补充以下通用 token：

```css
:root {
  --backend-form-mask: rgba(0, 0, 0, 0.45);
  --backend-form-surface: #ffffff;
  --backend-form-line: #d9dde3;
  --backend-form-line-soft: #edf0f2;
  --backend-form-text: #222831;
  --backend-form-muted: #8b949e;
  --backend-form-primary: #0091ff;
  --backend-form-danger: #e5484d;
  --backend-form-disabled-bg: #f3f5f7;
  --backend-form-control-height: 30px;
  --backend-form-radius: 3px;
  --backend-form-small-drawer-width: 500px;
  --backend-form-wide-drawer-width: 800px;
  --backend-form-extra-wide-drawer-width: 1200px;
}
```

## 承载尺寸

承载方式和列数由 `spec-manifest.yaml` 的 `formCarrierMatrix` 统一定义，此处补充尺寸约束：

- 页面级表单：当用户明确指定时使用，表单位于所选平台完整页面外壳的主内容区，不使用遮罩。
- 抽屉高度占满视口高度，右侧贴边。
- 表单内容超出可滚动，标题栏和底部操作区保持可见。

## 字体与字号

- 标题继承当前平台页面标题规范：work 后台约 18px，wms 后台约 16px。
- 分组标题保持紧凑，约 12px - 14px，字重 600。
- 字段 label：12px。
- 输入内容：12px。
- 按钮文字：12px，字重 400 - 500。

## 颜色

- 遮罩使用黑色半透明。
- 表单容器使用白色。
- 主按钮使用平台主蓝色。
- 必填星号使用红色。
- 输入框边框使用浅灰。
- placeholder 使用浅灰。
- 分组标题竖条使用平台主蓝色。

## 间距

- 标题栏左右内边距：按当前平台主内容边距，约 22px - 24px。
- 内容区内边距：按当前平台主内容边距，约 22px - 24px。
- 分组标题与字段区间距：8px - 12px。
- 表单项纵向间距：10px - 14px。
- 字段 label 与控件间距：4px - 6px。
- 底部操作区左右内边距：约 22px - 24px。
- 底部按钮间距：8px。

## 边框与圆角

- 表单容器无圆角或仅左侧微弱圆角，按抽屉贴边效果处理。
- 弹窗可使用 `4px - 6px` 圆角。
- 输入框、下拉框、文本域圆角 `3px`。
- 标题栏底部和底部操作区顶部使用浅分割线。

## 布局

- 字段 label 在上，控件在下。
- 普通表单项组件高度固定约 `30px`；不得使用 44px - 50px 的大号表单控件。
- 小抽屉单列布局，字段占满宽度。
- 宽抽屉四列布局，复杂字段可跨列。
- 弹窗两列布局，字段宽度均分。
- 文本域默认跨当前容器全部列，除非字段数量和布局明确要求不跨列。

## 交互状态

- hover：按钮边框或背景轻微变化。
- focus：输入框 / 下拉框使用平台主蓝边框和轻外发光。
- disabled：浅灰背景、弱文本、不可编辑。
- error：红色边框和错误文案。
- loading：主按钮可展示 loading 文案或禁用态。

## 限制

- 用户未指定承载方式时，后台表单不得脱离触发页面上下文单独成为整页。
- 用户明确指定页面级表单时，不得再强制改成弹窗或抽屉。
- 不得忽略统一布局规范中的表单承载矩阵；但该矩阵只在用户未指定承载方式时决定默认承载方式。
- 不得用官网表单页样式替代后台抽屉 / 弹窗表单样式。
- 不得在表单中编造字段、默认值、枚举值或校验规则。
