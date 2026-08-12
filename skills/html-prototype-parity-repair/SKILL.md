---
name: html-prototype-parity-repair
description: 对比本地 HTML 原型与可访问的本地前端页面，保存并复用登录态，按主内容区的可见效果和交互状态检查布局、颜色、背景色、透明度、阴影、滤镜、样式、间距、字体、线框、滚动条、静态图片、icon、层级、弹窗、抽屉、下拉、鼠标经过、焦点等差异并自动修复前端源码，同时忽略明确由后端接口返回数据不同导致的内容差异，并在每轮自动检测/修复后最终产出差异报告。适用于用户提供本地 HTML 原型、本地前端 URL 和前端源码目录，要求忽略最外层应用壳但修复主内容区 UI 差异的场景。
---

# HTML 原型可见差异修复

## 目标

以本地 HTML 原型为视觉和交互基准，对比可访问的本地前端页面，自动修复前端源码，直到主内容区在静态视图和交互状态下都与原型一模一样。只忽略最外层应用壳，例如全局 header、sidebar、导航、footer、应用背景框架；主内容区内所有能看到、能触发、会遮罩、会浮层展示、会滚动的差异都要检查。

## 关键原则

- 这是“可见效果和交互状态”对比，不是整体 DOM 层级对比。HTML 原型和 React/Vue 编译后页面的 DOM 包装、组件生成节点、class/hash 不要求一致。
- DOM 只作为取证手段，用来定位文本、控件、可见块、computed style、bbox、aria/placeholder/disabled/checked 等用户可感知状态。
- 不要因为 DOM path、wrapper 数量、React 运行时节点、设计系统内部结构不同而判定失败；只有当这些差异造成可见布局、样式、文本、层级或交互差异时才修复。
- 颜色和视觉效果是硬性可见差异：文本色、背景色、渐变背景、透明度、半透明遮罩、透明 PNG/SVG、box-shadow、text-shadow、filter、backdrop-filter、混合模式都要对齐。
- 间距、线框和滚动条是硬性可见差异：margin、padding、gap、表格单元格间距、border、outline、divider、scrollbar 宽度/颜色/显隐/轨道/滑块/滚动区域都要对齐。
- 明确由后端接口返回数据不同造成的差异不作为 UI 差异，不修文案或数据内容；需要在报告里标记为“后端数据差异已忽略”。
- 静态图片和 icon 是 UI 的一部分：本地静态资源、内置插画、空态图、按钮图标、菜单图标、状态图标、SVG、iconfont、背景图不一致必须识别并自动修复。
- 不要只看截图。必须结合截图、可见元素清单、computed style、bbox、交互状态证据判断原因。
- 每次自动检测和修复都要保留 diff 产物；最终必须产出一份差异报告，汇总已修复差异、仍有差异、已忽略后端数据差异、验证截图和修改文件。
- 不要改原型，除非用户明确要求。默认只修本地前端源码。
- 不要通过截图贴片、隐藏真实内容、绝对定位整页覆盖、改构建产物、硬编码登录态或禁用交互来伪造一致。

## 输入约定

- `prototypePath`：本地 HTML 原型文件或目录。文件可转成 `file://`；如果资源、模块或相对路径需要 HTTP，就临时启动静态服务。
- `localUrl`：可访问的本地前端 URL。需要登录时，打开 headed browser 让用户登录一次，并按 origin 保存和复用 storage state。
- `sourceRoots`：一个或多个前端源码目录。缺失时只做差异审计，不做修复。
- 可选：`prototypeSelector`、`localSelector`、`mainSelector`、`viewport`、`states/actions`、`route`、`entryFile`、`ignoreSelectors`。

## 必须比较的状态

至少覆盖原型和用户要求中出现的状态；如果页面明显存在这些交互，也要主动打开比较：

- 首屏稳定态、加载完成态、空态、错误态、禁用态。
- 颜色/效果态：文本色、背景色、渐变、透明度、遮罩透明度、box-shadow、text-shadow、filter/backdrop-filter。
- 静态资产态：logo/页面内插画/空态图/状态图/按钮图标/菜单图标/SVG/iconfont/CSS background-image。
- 鼠标经过：按钮、链接、表格行、菜单项、卡片、图标按钮等 hover 样式。
- 获取焦点：输入框、选择器、按钮、可键盘聚焦元素的 focus/focus-visible 样式。
- 点击/展开：tabs、折叠面板、更多操作、筛选区展开收起、行展开。
- 弹窗/抽屉：modal、drawer、confirm、mask、标题、内容、底部按钮、关闭按钮、尺寸、位置、z-index。
- 下拉/浮层：select dropdown、date picker、cascader、tooltip、popover、dropdown menu、autocomplete。
- 表单状态：输入中、校验错误、必填标记、选中/未选中、禁用、只读、placeholder。
- 表格状态：表头、行高、单元格 padding、固定列、横向滚动、分页、空表格、行 hover/selected。
- 滚动状态：主内容滚动、卡片/表格内部滚动、横向滚动条、纵向滚动条、滚动条轨道和滑块样式、滚动阴影或 sticky 阴影。
- 响应式断点：原型或用户要求的 desktop/tablet/mobile 视口。

## 资源

先阅读 `references/comparison-contract.md`，再解释差异或修改源码。该文件定义了“可见元素而非整体 DOM 层级”的对比范围、证据要求和修复标准。

可使用内置脚本采集主内容区快照：

```bash
node skills/html-prototype-parity-repair/scripts/capture-main-snapshot.mjs \
  --url "本地原型文件路径或 URL" \
  --out output/html-prototype-parity/prototype.json \
  --screenshot output/html-prototype-parity/prototype.png \
  --selector "可选主内容区选择器"

node skills/html-prototype-parity-repair/scripts/capture-main-snapshot.mjs \
  --url "本地前端 URL" \
  --out output/html-prototype-parity/local.json \
  --screenshot output/html-prototype-parity/local.png \
  --storage-state .codex/state/html-prototype-parity-repair/safe-origin.json \
  --selector "可选主内容区选择器"
```

交互状态通过多次采集实现，每次采集前执行动作，例如：

```bash
node skills/html-prototype-parity-repair/scripts/capture-main-snapshot.mjs \
  --url "本地前端 URL" \
  --out output/html-prototype-parity/local.hover-save.json \
  --screenshot output/html-prototype-parity/local.hover-save.png \
  --selector "可选主内容区选择器" \
  --action "hover:button:has-text('保存')"
```

对比快照：

```bash
"$(command -v python3 || command -v python)" skills/html-prototype-parity-repair/scripts/diff-snapshots.py \
  --prototype output/html-prototype-parity/prototype.json \
  --local output/html-prototype-parity/local.json \
  --out-md output/html-prototype-parity/diff.md \
  --out-json output/html-prototype-parity/diff.json
```

`diff-snapshots.py` 默认按可见元素、文本、控件语义、bbox 和 computed style 匹配，不按完整 DOM path 或整体 DOM 层级匹配；发现差异时退出码为 1，这是修复循环中的正常信号。

最终报告可用内置脚本汇总每轮 `diff.json`：

```bash
"$(command -v python3 || command -v python)" skills/html-prototype-parity-repair/scripts/generate-parity-report.py \
  --diff-glob "output/html-prototype-parity/**/*.json" \
  --out output/html-prototype-parity/差异报告.md \
  --title "HTML 原型差异修复报告" \
  --changed-file "src/pages/example/index.tsx" \
  --artifact "output/html-prototype-parity/prototype.png" \
  --artifact "output/html-prototype-parity/local.png"
```

如果当前项目没有 Playwright 依赖，就使用项目已有的 Playwright runner、浏览器自动化脚本或人工登录后的持久化会话，采集等价的截图、可见元素、computed style 和 bbox 证据。

## 工作流

1. 规范化输入，创建输出目录，例如 `output/html-prototype-parity/route-slug/`。
2. 阅读 `references/comparison-contract.md`，记录比较范围、视口、主内容区选择器、需要覆盖的状态矩阵。
3. 打开原型并采集首屏快照；如果本地文件资源加载失败，启动静态服务后用 HTTP URL 采集。
4. 打开本地前端并采集首屏快照；如果跳转登录，headed 打开页面，等用户登录完成后保存该 origin 的 storage state，再重新采集。
5. 确定主内容区边界。优先使用用户给的 selector；否则从 `main`、`[role=main]`、page-content 容器、框架内容容器推断。如果推断结果仍包含外层应用壳，先询问用户 selector。
6. 逐项采集交互状态：hover、focus、点击展开、弹窗、抽屉、下拉、日期面板、tooltip/popover、校验错误、表格 hover/selected、滚动区域、横向/纵向滚动条、响应式断点。
7. 对每个状态分别 diff。优先看截图确认用户可见差异，再用 computed style/bbox/可见元素清单定位具体原因；如果差异明确来自接口数据返回值，不计入 UI 修复项。每次 diff 的 `diff.md` 和 `diff.json` 都要保存在输出目录，文件名带状态名和轮次，例如 `01-initial.table-hover.diff.json`、`02-after-fix.table-hover.diff.json`。
8. 在 `sourceRoots` 中定位源码：用 `rg` 搜索路由、标题、按钮文案、placeholder、组件名、接口名、样式类、测试标识；修改最小且可维护的组件、样式、token 或布局封装。
9. 重启或刷新本地前端，重新采集同一状态并再次 diff。循环直到主内容区可见差异全部修复，或只剩需要用户/产品确认的差异。
10. 最终必须生成 `差异报告.md`，包含输入、比较范围、状态矩阵、每轮自动检测结果、自动修复项、修改文件、已忽略后端数据差异、最终剩余差异、验证命令、截图和 diff 产物路径。不能只在聊天里口头总结。

## 修复准则

- 优先复用项目已有设计系统组件，但要让最终可见效果匹配原型。
- 只在影响可见效果、交互或可访问语义时调整 DOM 结构；不要为了追求 HTML 原型和 React 编译结果的 DOM 层级一致而改源码。
- 对生成 class、hash class、框架 wrapper、portal 容器名，不要求一致；比较其最终可见样式、位置、层级和交互表现。
- 对弹窗、抽屉、下拉等 portal 内容，要打开后比较浮层本身、mask、z-index、位置、尺寸、动画稳定后的状态。
- 对颜色和效果，要比较 color、background-color、background-image/gradient、opacity、box-shadow、text-shadow、filter、backdrop-filter、mask 透明度和半透明图片 alpha；透明图不对不能只看 src，还要看透明区域和最终视觉。
- 对滚动容器，要比较 overflow、scrollWidth/scrollHeight、clientWidth/clientHeight、滚动条是否出现、滚动条宽度、轨道/滑块颜色和圆角，以及滚动后 sticky/header/shadow 的可见效果。
- 对动态业务数据，不把后端返回值不同识别为 UI 差异；不要为了对齐原型硬编码或修改业务数据。只有当数据差异导致布局容器、空态/加载态、字段显隐规则等 UI 规则不一致时，才修 UI 逻辑。
- 对静态图片/icon，优先定位源码里的 import、assets 路径、icon 组件、CSS background-image、iconfont class 或 SVG path；修复为原型要求的静态视觉，不要把错误静态图标归类为数据差异。
- 对视觉上无影响的 DOM 包装差异，记录为可忽略，不做修复。
