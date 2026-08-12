# 可见差异对比契约

使用 `html-prototype-parity-repair` 时，以本契约判断 HTML 原型与本地前端页面是否一致。

## 对比定位

- 原型是视觉和交互基准，本地前端源码需要向原型对齐。
- 对比目标是“用户能看到、能感知、能交互到的结果”，不是 HTML 与 React/Vue 编译后 DOM 的逐节点一致。
- DOM 证据只用于定位和解释：文本、控件、可见块、computed style、bbox、aria、placeholder、disabled、checked、expanded、selected 等。
- 不比较整体 DOM 层级、完整 DOM path、wrapper 数量、框架内部节点、hash class、生成 id、React portal 容器命名。
- 如果 DOM 差异不会造成可见布局、样式、文本、层级、焦点、hover、浮层或交互差异，不要修复。
- 主内容区域要求视觉和交互一模一样；间距、线框、滚动条属于必须对比并修复的可见差异，不是可忽略细节。
- 颜色、背景色、透明度、透明图片、阴影和滤镜属于必须对比并修复的可见差异，不是可忽略细节。
- 明确由后端接口返回数据不同造成的内容差异不作为 UI 差异；不要为了匹配原型修改业务数据、接口数据或硬编码返回值。
- 静态图片和 icon 属于 UI 基线：本地静态资源、SVG、iconfont、组件库 icon、CSS background-image、空态图、状态图和插画不一致必须识别并修复。

## 范围

- 排除最外层应用壳：全局导航、产品 header、sidebar、footer、全局背景框架，以及宿主应用自带且不属于页面内容的路由容器 padding。
- 包含完整业务主内容：标题区、tab、筛选、表单、卡片、表格、分页、空态、按钮、行内操作、提示、图表、自定义组件。
- 包含静态视觉资产：logo、页面插画、空态图、错误态图、按钮/菜单/操作 icon、状态 icon、SVG path/use、iconfont glyph、背景图。
- 包含主内容触发的浮层：modal、drawer、confirm、select dropdown、date picker、cascader、autocomplete、dropdown menu、popover、tooltip、校验信息、页面操作触发的 message/notification。
- 包含可见交互状态：hover、focus/focus-visible、active、expanded、selected、disabled、readonly、checked、loading、error。
- 包含所有主内容滚动区域：页面主滚动、表格横向滚动、卡片/列表内部滚动、弹窗/抽屉内容滚动、下拉面板滚动。

## 主内容区选择

按以下优先级确定原型和本地页面的比较根节点：

1. 用户提供的 `mainSelector`、`prototypeSelector` 或 `localSelector`。
2. 页面级标记：`[data-page-root]`、`[data-parity-root]`、`.prototype-main`、`.page-root`、`.page-content`、`.main-content`、`.content-main`。
3. 框架内容容器：`main`、`[role="main"]`、`.ant-pro-page-container`、`.ant-layout-content`、`.el-main`、`.vben-page-wrapper`。
4. 最后才选择最大可见非壳节点；如果仍包含全局导航或应用壳，先问用户 selector，不要继续修复。

原型和本地页面的根节点 selector 可以不同，只要它们代表同一块页面主内容边界。

## 每个状态必须采集的证据

- 该状态的截图；弹窗、抽屉、下拉等浮层状态优先采集 viewport/full-page 截图，避免只截主内容区导致浮层被漏掉。
- 可见元素清单：文本、按钮、链接、输入框、选择器、图标按钮、表格行列、卡片、浮层、mask、校验信息等。
- 用户可感知属性：role、aria-label、aria-expanded、aria-selected、placeholder、title、value、disabled、checked、selected、readonly。
- 静态资产证据：`img/src/srcset/alt/currentSrc/naturalWidth/naturalHeight`、透明图片 alpha 采样、SVG 的 path/use/viewBox/fill/stroke/opacity/fill-opacity/stroke-opacity、iconfont 的 font-family/content/class、CSS `background-image` URL、mask-image、object-fit、图片 bbox。
- computed style：display、position、flex/grid、alignment、gap、margin、padding、border、outline、divider、radius、font family/size/weight/line-height、color、background-color、background-image/gradient、opacity、box-shadow、text-shadow、filter、backdrop-filter、mix-blend-mode、mask-image、overflow、z-index、transform、white-space、cursor、scrollbar-color、scrollbar-width。
- bbox：相对比较根节点或 viewport 的 x、y、width、height。
- 滚动证据：scrollWidth、scrollHeight、clientWidth、clientHeight、offsetWidth、offsetHeight、scrollbar 横向/纵向是否出现、滚动条宽度、轨道、滑块、圆角、滚动阴影、sticky header/列在滚动后的状态。
- 状态触发步骤：hover/focus/click/fill/press/wait、视口尺寸、登录态文件、测试数据或 mock 说明。

## 差异分类

以下差异需要修复，除非用户明确跳过：

- 可见元素缺失或多出：文案、按钮、图标、输入项、标签、表格列、卡片、提示、浮层内容。
- 文案差异：静态标题、按钮文字、字段 label、placeholder、错误提示、tooltip/popover 静态说明要修；明确来自后端接口返回的数据值不修。
- 静态图片/icon 差异：img/src/currentSrc、SVG path/use、iconfont glyph、CSS background-image/mask-image、空态图、状态图、菜单/按钮/操作 icon 不一致要修。
- 布局差异：位置、宽高、对齐、flex/grid 分布、换行、滚动区域、sticky/fixed 位置。
- 间距差异：margin、padding、gap、表格单元格 padding、区块节奏、列表项间距、表单 label/control 间距。
- 字体差异：字体族、字号、字重、行高、字距、文本颜色。
- 颜色差异：文本色、图标色、背景色、渐变、半透明背景、遮罩透明度、透明图片 alpha、SVG fill/stroke/opacity。
- 线框差异：border 宽度/颜色/样式、outline、focus ring、divider、表格网格线、输入框描边、卡片边线、分割线。
- 视觉效果差异：背景、圆角、box-shadow、text-shadow、filter、backdrop-filter、透明度、混合模式、禁用态、选中态、hover/focus/active 样式。
- 滚动条差异：滚动条出现或消失、横向/纵向方向、宽度、高度、轨道、滑块、颜色、圆角、悬停态、滚动容器尺寸、滚动阴影。
- 层级差异：z-index、mask、overlay 位置和尺寸、dropdown/drawer/modal 层叠顺序。
- 交互状态差异：鼠标经过、获取焦点、点击展开、弹窗/抽屉打开、下拉面板、日期面板、表单校验、表格行 hover/selected。
- 响应式差异：用户或原型要求的各断点下可见布局和交互状态不一致。

以下差异默认不修复：

- 明确后端接口返回的数据值不同，例如列表行数据、订单号、时间、金额、状态文案、用户/仓库/商品名称、接口返回图片 URL 等；但这些数据造成的 UI 容器、空态规则、字段显隐、图标选择规则错误仍要修 UI 逻辑。
- React/Vue/组件库额外 wrapper、fragment、portal 容器、运行时注入节点。
- class/hash/id 不一致，但 computed style 和可见效果一致。
- 标签名不同但可见效果、交互和可访问语义等价，例如视觉等价的 `button` 组件封装。
- DOM 子树顺序不同但屏幕上的显示顺序、键盘顺序和交互结果一致。

## 容差

- 默认视口为 1440x900，除非用户或原型指定其他尺寸。
- 原型具备响应式表现或用户要求移动端时，同时验证 tablet/mobile 断点。
- 0-2 px 的漂移只有在浏览器字体渲染或 sub-pixel rounding 导致且肉眼不可见时才可接受；可见偏差仍需修复。
- 文案、placeholder、表单状态、浮层内容默认零容差。
- 静态图片/icon 默认零容差；如果原型使用静态占位图而本地使用接口返回图，先确认它是否属于后端数据，属于后端数据则忽略内容本身，只检查图片容器、尺寸、圆角、裁剪、占位/加载/错误态 UI。
- 颜色、背景色、透明度、阴影、滤镜、字体、间距、线框、滚动条 token 只要肉眼可见不同就需要修复。
- 透明图片、SVG 透明度、半透明遮罩、box-shadow/text-shadow/filter/backdrop-filter 默认零容差；除浏览器渲染造成的不可见 sub-pixel 差异外，必须修复。
- 滚动条是否出现、方向、滚动区域尺寸、表格横向滚动能力、弹窗/抽屉内部滚动能力默认零容差。

## 修复标准

- 修改源码，不改构建产物、浏览器缓存、storage state 或原型。
- 优先在页面组件和局部样式中修复；只有系统性差异才改共享组件或设计 token。
- 保持业务逻辑、接口、权限、路由、i18n、校验规则不被破坏；如果为了匹配原型必须改业务行为，先问用户。
- 不修改后端接口返回数据来消除差异；数据差异只在报告中说明已忽略。自动修复仅针对 UI 源码、静态资源引用、icon 选择、样式和布局。
- 静态图片/icon 修复要定位源码中的 import、assets 路径、icon 组件、iconfont class、SVG/use、CSS background-image 或 mask-image，并改成原型一致的静态视觉。
- 不用截图贴片、隐藏真实内容、禁用交互、整页绝对定位覆盖等方式伪造一致。
- 每次修复后必须重新采集同一状态并 diff，不能只凭代码推断完成。
- 每次自动检测和修复都必须保留结构化 diff 证据；最终必须落盘一份 `差异报告.md`，不能只在对话中说明结果。

## 最终差异报告

最终报告必须包含：

- 输入信息：原型路径、本地 URL、源码根目录、视口、主内容区 selector、登录态文件位置。
- 比较范围：已覆盖和未覆盖的状态矩阵，包括首屏、hover、focus、弹窗、抽屉、下拉、滚动、响应式等。
- 自动检测摘要：每轮检测的 diff 文件、截图、差异数量、是否为修复前/修复后。
- 自动修复摘要：修复的 UI 差异类型、对应源码文件、修复方式和验证结果。
- 已忽略差异：明确标记后端数据差异、不可比较项、用户跳过项，并说明原因。
- 最终结果：剩余 UI 差异必须逐条列出；如果没有剩余差异，明确写“主内容区可见效果与交互状态已对齐”。
- 证据链接：所有关键截图、snapshot JSON、diff JSON、diff Markdown 和验证命令。
