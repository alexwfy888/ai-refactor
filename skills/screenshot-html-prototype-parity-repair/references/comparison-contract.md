# 动态分析截图到 HTML 原型可见差异对比契约

使用 `screenshot-html-prototype-parity-repair` 时，以本契约判断动态分析/补采截图与本地 HTML 原型是否一致。

## 对比定位

- 动态分析截图是视觉基准；本地 HTML 原型需要向动态分析截图对齐。
- `dynamic.md` 是截图语义补充：页面区域、控件清单、交互入口、open_path、状态说明、截图引用都用于解释截图和补足未截图状态。
- 对比目标是“用户能看到、能感知、能交互到的结果”，不是旧系统应用和 HTML 原型的 DOM 逐节点一致。
- DOM/snapshot 证据只用于定位和解释原型侧问题：文本、控件、可见块、computed style、bbox、aria、placeholder、disabled、checked、expanded、selected 等。
- 不比较完整 DOM path、wrapper 数量、框架内部节点、hash class、生成 id、portal 容器名。
- 如果 DOM 差异不会造成可见布局、样式、文本、层级、焦点、hover、浮层或交互差异，不要修复。
- 主内容区域要求视觉和交互尽量一致；间距、线框、滚动条、颜色、背景、透明度、阴影、滤镜、静态图片和 icon 都属于必须对比并修复的可见差异。
- 截图中的业务数据值（列表行数据、姓名、单号、金额、日期、数量等）不是数据基线；不要为了匹配截图里的某一条数据而硬编码业务数据。字段、列、状态、行态、空态/加载/错误态等 UI 规则仍须修复。
- 截图里的静态 UI 资产属于基线：SVG、iconfont、组件库 icon、CSS background-image/mask-image、空态图、状态图和插画不一致必须识别并修复。

## 范围

- 排除最外层宿主应用壳：全局导航、产品 header、sidebar、footer、浏览器插件浮层、环境水印、非页面业务的路由容器背景。若动态分析截图本身包含应用壳，默认只将其作为边界参考，不要求原型复刻全局壳。
- 包含完整业务主内容：标题区、tab、筛选、表单、卡片、表格、分页、空态、按钮、行内操作、提示、图表、自定义组件。
- 包含静态视觉资产：logo、页面插画、空态图、错误态图、按钮/菜单/操作 icon、状态 icon、SVG path/use、iconfont glyph、背景图。
- 包含主内容触发的浮层：modal、drawer、confirm、select dropdown、date picker、cascader、autocomplete、dropdown menu、popover、tooltip、校验信息、message、notification。
- 包含可见交互状态：hover、focus/focus-visible、active、expanded、selected、disabled、readonly、checked、loading、error。
- 包含所有主内容滚动区域：页面主滚动、表格横向滚动、卡片/列表内部滚动、弹窗/抽屉内容滚动、下拉面板滚动。

## 主内容区选择

按以下优先级确定本地原型的比较根节点，并与动态分析截图中的业务主内容区域对应：

1. 用户提供的 `mainSelector` 或 `prototypeSelector`。
2. 页面级标记：`[data-page-root]`、`[data-parity-root]`、`.prototype-main`、`.page-root`、`.page-content`、`.main-content`、`.content-main`。
3. 框架内容容器：`main`、`[role="main"]`、`.ant-pro-page-container`、`.ant-layout-content`、`.el-main`、`.vben-page-wrapper`。
4. 最大可见非壳节点；如果仍包含全局导航或无关应用壳，先问用户 selector，不要继续修复。

截图基准没有 selector；以截图可见业务主内容边界和 `dynamic.md` 区域说明共同确定比较范围。

## 每个状态必须采集的证据

- 基准状态的动态分析截图；弹窗、抽屉、下拉等浮层状态优先使用对应截图，避免只看主页面导致浮层被漏掉。
- 本地原型同状态截图；必要时同时保留 viewport/full-page/root 三种截图。
- 原型可见元素清单：文本、按钮、链接、输入框、选择器、图标按钮、表格行列、卡片、浮层、mask、校验信息等。
- 原型用户可感知属性：role、aria-label、aria-expanded、aria-selected、placeholder、title、value、disabled、checked、selected、readonly。
- 原型静态资产证据：`img/src/srcset/alt/currentSrc/naturalWidth/naturalHeight`、透明图片 alpha 采样、SVG path/use/viewBox/fill/stroke/opacity、iconfont font-family/content/class、CSS `background-image` URL、mask-image、object-fit、图片 bbox。
- 原型 computed style：display、position、flex/grid、alignment、gap、margin、padding、border、outline、radius、font family/size/weight/line-height、color、background、opacity、shadow、filter、overflow、z-index、transform、white-space、cursor、scrollbar。
- 原型 bbox：相对比较根节点或 viewport 的 x、y、width、height。
- 原型滚动证据：scrollWidth、scrollHeight、clientWidth、clientHeight、offsetWidth、offsetHeight、滚动条横向/纵向是否出现、滚动条宽度、轨道、滑块、圆角、滚动阴影、sticky header/列在滚动后的状态。
- 状态触发步骤：hover/focus/click/fill/press/wait、视口尺寸、原型 mock/静态数据说明。

## 差异分类

以下差异需要修复，除非用户明确跳过：

- 可见元素缺失或多出：静态文案、按钮、图标、输入项、标签、表格列、卡片、提示、浮层内容。
- 静态文案差异：标题、按钮文字、字段 label、placeholder、错误提示、tooltip/popover 静态说明。
- 静态图片/icon 差异：img/src/currentSrc、SVG path/use、iconfont glyph、CSS background/mask image、空态图、状态图、菜单/按钮/操作 icon。
- 布局和间距差异：位置、宽高、对齐、flex/grid、换行、margin、padding、gap、表格单元格 padding、滚动区域。
- 字体和颜色差异：字体族、字号、字重、行高、字距、文本色、图标色、背景色、渐变、半透明背景、遮罩透明度。
- 线框和视觉效果差异：border、outline、focus ring、divider、圆角、box-shadow、text-shadow、filter、backdrop-filter、透明度、禁用态、选中态、hover/focus/active 样式。
- 滚动条差异：滚动条出现或消失、方向、宽度、高度、轨道、滑块、颜色、圆角、悬停态、滚动容器尺寸、滚动阴影。
- 层级和浮层差异：z-index、mask、overlay 位置和尺寸、dropdown/drawer/modal 层叠顺序。
- 交互状态差异：鼠标经过、获取焦点、点击展开、弹窗/抽屉打开、下拉面板、日期面板、表单校验、表格行 hover/selected。
- 响应式差异：用户或动态分析截图要求的各断点下可见布局和交互状态不一致。

以下差异默认不修复，但必须在报告中说明：

- 截图中的具体业务数据值不同，例如列表行数据、订单号、时间、金额、状态文案、用户/仓库/商品名称、接口返回图片 URL。
- 截图只覆盖某一权限/账号/数据态导致的内容差异；如果字段显隐规则本身是 UI 规则差异，则修复原型规则。
- React/Vue/组件库额外 wrapper、fragment、portal 容器、运行时注入节点。
- class/hash/id 不一致，但 computed style 和可见效果一致。
- 标签名不同但可见效果、交互和可访问语义等价。
- DOM 子树顺序不同但屏幕显示顺序、键盘顺序和交互结果一致。

## 容差

- 默认视口为 1440x900，除非截图元信息、`dynamic.md` 或用户指定其他尺寸。
- 动态分析截图或用户要求移动端时，同时验证 tablet/mobile 断点。
- 0-2 px 的漂移只有在浏览器字体渲染或 sub-pixel rounding 导致且肉眼不可见时才可接受；可见偏差仍需修复。
- 静态文案、placeholder、表单状态、浮层内容默认零容差。
- 静态图片/icon 默认零容差；如果截图中是接口返回图，忽略图片内容本身，只检查图片容器、尺寸、圆角、裁剪、占位/加载/错误态 UI。
- 颜色、背景色、透明度、阴影、滤镜、字体、间距、线框、滚动条 token 只要肉眼可见不同就需要修复。
- 滚动条是否出现、方向、滚动区域尺寸、表格横向滚动能力、弹窗/抽屉内部滚动能力默认零容差。

## 修复标准

- 只修改本地 HTML 原型和原型资源；不修改旧系统、逆向产物、后端接口或浏览器缓存。
- 优先在页面 HTML、局部 CSS、局部 JS、局部 assets 中修复；只有系统性差异才改共享样式或 token。
- 保持原型业务交互完整，不为了视觉对齐禁用按钮、取消校验、关闭浮层或隐藏内容。
- 不使用截图贴片、iframe 热嵌旧页面、整页绝对定位覆盖等方式伪造一致。
- 不为了对齐截图中的当前数据而硬编码账号、订单、金额、时间或接口返回图片。
- 静态图片/icon 修复要定位原型中的 import、assets 路径、CSS background/mask、SVG/use、iconfont class/content 或 canvas 绘制逻辑。
- 每次修复后必须重新采集同一状态并对照基准截图，不能只凭代码推断完成。
- 每次检测和修复都必须保留证据；最终必须落盘 `差异报告.md`。

## 最终差异报告

最终报告必须包含：

- 输入信息：`baselineScreenshots`、`dynamicDoc`、本地原型路径、原型根目录、视口、主内容区 selector。
- 比较范围：已覆盖和未覆盖的状态矩阵，包括首屏、hover、focus、弹窗、抽屉、下拉、滚动、响应式等。
- 自动/人工检测摘要：每轮检测的基准截图、原型截图、原型 snapshot、人工判读结论、是否为修复前/修复后。
- 自动修复摘要：修复的 UI 差异类型、对应原型文件、修复方式和验证结果。
- 已忽略差异：明确标记业务数据值差异、截图未覆盖状态、不可比较项、用户跳过项，并说明原因。
- 最终结果：剩余 UI 差异必须逐条列出；如果没有剩余差异，明确写“本地 HTML 原型主内容区可见效果与交互状态已对齐动态分析截图”。
- 证据链接：所有关键基准截图、原型截图、原型 snapshot JSON、人工检查记录和验证命令。
