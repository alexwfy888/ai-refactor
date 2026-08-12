---
name: screenshot-html-prototype-parity-repair
description: 对比动态分析/补采阶段产出的旧系统截图（_yqn_refactor_sdd/pages/**/screenshots/*.png）与本地 HTML 原型，以动态分析截图为视觉基准，结合 dynamic.md 的布局/交互/状态说明，检查主内容区布局、颜色、背景、透明度、阴影、滤镜、间距、字体、线框、滚动条、静态图片、icon、层级、弹窗、抽屉、下拉、hover、focus、响应式等可见差异，并自动修复本地 HTML 原型文件和原型资源直到确认对齐。适用于用户提供 baselineScreenshots/sddScreenshots 与 prototypePath，仅做截图基准对比的场景。
---

# 动态分析截图到 HTML 原型差异修复

## 目标

以动态分析/补采阶段保存到 `<sdd_path>/pages/<slug>/screenshots/` 的旧系统截图为唯一视觉基准，对比本地 HTML 原型并自动修复原型文件、样式、脚本和静态资源，直到主内容区在静态视图和可触发交互状态下与动态分析截图及 `dynamic.md` 描述一致。默认只修改本地 HTML 原型，不访问外部页面、不修改旧系统、无需会话状态。

## 关键原则

- 这是“动态分析截图 -> 本地 HTML 原型”的可见差异修复，不是 DOM 逐节点同步。低代码/React/Vue/组件库生成的 wrapper、hash class、portal 容器和运行时节点不要求在 HTML 原型中一模一样。
- 动态分析截图是视觉基准，本地 HTML 原型是修复目标；不要反向要求截图向原型对齐。
- `dynamic.md` 是截图语义补充：截图给布局/样式/形态，`dynamic.md` 给页面区域、控件清单、状态、open_path、交互触发和截图未覆盖的文字说明。
- 截图中的业务数据只是视觉占位和行态证据；不要为了匹配某个姓名、订单号、金额、日期、行数据而硬编码数据。需要修的是容器、列、字段、状态、空态/加载/错误态、布局和样式规则。
- 静态文案、静态占位、字段 label、按钮文字、placeholder、静态说明、icon、空态图、状态图、插画、背景图、SVG、iconfont 都属于 UI 基准，差异必须修复。
- 不要通过截图贴片、整页绝对定位覆盖、隐藏真实内容、禁用交互、iframe 嵌入旧页面或依赖线上接口来伪造一致。
- 原型应尽量自包含。需要复用截图中的静态资源时，优先复制到原型 assets 或用 CSS/SVG 重建；若资源无法从截图还原，标为待确认，不热链线上资源。
- 每轮检测和修复都要保留基准截图、原型截图、原型 snapshot 和人工判读记录；最终必须落盘 `差异报告.md`，并给出最终基准截图与原型截图供用户确认。

## 输入约定

- `baselineScreenshots` / `sddScreenshots`：动态分析截图路径，必须来自 `<sdd_path>/pages/<slug>/screenshots/*.png`（含 dynamic/recapture 补采图）。这是必须输入。
- `dynamicDoc`：对应单元的 `<sdd_path>/pages/<slug>/dynamic.md`。建议输入，用于状态矩阵、控件和 open_path 对齐。
- `prototypePath`：本地 HTML 原型文件或目录。文件可转成 `file://`；如果相对资源、ES module、fetch 或路由需要 HTTP，就从原型根目录临时启动静态服务。
- `prototypeRoot`：可选，本地原型源码根目录。缺省为 `prototypePath` 所在目录；修复范围默认限定在该目录内的 HTML/CSS/JS/assets。
- 可选：`prototypeSelector`、`mainSelector`、`viewport`、`states/actions`、`ignoreSelectors`、`outputDir`。
- **只需要截图基准输入**。若用户额外提供外部页面地址，默认忽略并说明本 skill 当前以动态分析截图为基准；只有用户另行明确要求浏览外部页面时，才应改用其它浏览/QA 能力，不在本 skill 默认流程中访问外部页面。
- 如果原型文件是生成产物且存在上游源码，先确认应修改生成产物还是上游源码；没有确认时只修改用户指定的 HTML 原型范围。

## 必须比较的状态

至少覆盖动态分析截图与 `dynamic.md` 已记录的状态：

- 首屏稳定态、加载完成态、空态、错误态、loading 态、禁用态。
- 颜色和视觉效果：文本色、背景色、渐变、透明度、遮罩、box-shadow、text-shadow、filter/backdrop-filter。
- 静态资产：logo、页面插画、空态/错误态图、状态图、按钮图标、菜单图标、SVG、iconfont、CSS background/mask image。
- hover/focus/active：按钮、链接、表格行、菜单项、卡片、图标按钮、输入框、可键盘聚焦元素。
- 点击/展开：tabs、折叠面板、更多操作、筛选区展开收起、行展开。
- 弹窗/抽屉/confirm/message/notification：mask、标题、内容、底部按钮、关闭按钮、尺寸、位置、层级。
- 下拉和浮层：select、date picker、cascader、autocomplete、dropdown menu、tooltip、popover。
- 表单状态：输入中、校验错误、必填标记、选中/未选中、只读、placeholder。
- 表格状态：表头、行高、单元格 padding、固定列、横向滚动、分页、空表格、行 hover/selected。
- 滚动状态：页面主滚动、卡片/表格内部滚动、横向/纵向滚动条、滚动阴影、sticky header/列。
- 响应式断点：动态分析截图、`dynamic.md` 或用户要求的 desktop/tablet/mobile 视口。

## 资源

先阅读 `references/comparison-contract.md`，再解释差异或修改原型。该文件定义了动态分析截图作为基准、本地 HTML 原型作为修复目标时的对比范围、证据要求和修复标准。

可使用本 skill 内置脚本采集本地原型主内容区快照。若从仓库根目录运行，路径示例为 `skills/screenshot-html-prototype-parity-repair/scripts/...`：

```bash
node skills/screenshot-html-prototype-parity-repair/scripts/capture-main-snapshot.mjs \
  --url "本地 HTML 原型文件路径或 URL" \
  --out output/screenshot-prototype-parity/prototype.initial.json \
  --screenshot output/screenshot-prototype-parity/prototype.initial.png \
  --selector "可选主内容区选择器"
```

交互状态通过多次采集原型实现，每次采集前执行动作，例如：

```bash
node skills/screenshot-html-prototype-parity-repair/scripts/capture-main-snapshot.mjs \
  --url "本地 HTML 原型文件路径或 URL" \
  --out output/screenshot-prototype-parity/prototype.hover-save.json \
  --screenshot output/screenshot-prototype-parity/prototype.hover-save.png \
  --action "hover:button:has-text('保存')"
```

动态分析截图没有 DOM snapshot 时，以**图像视觉对比 + `dynamic.md` 语义核对 + 原型 snapshot 定位**为主：

1. 先把基准截图复制或引用到输出目录，例如 `output/screenshot-prototype-parity/baseline.initial.png`。
2. 采集同状态原型截图 `prototype.initial.png`。
3. 对照两张截图判定可见差异；需要定位时读取原型 snapshot JSON 中的 computed style/bbox/可见元素清单。
4. 把每轮人工/视觉核对结论写入报告备注或单独的检查记录，作为修复依据。

最终报告必须汇总每轮人工/视觉核对结论：

```bash
"$(command -v python3 || command -v python)" skills/screenshot-html-prototype-parity-repair/scripts/generate-parity-report.py \
  --out output/screenshot-prototype-parity/差异报告.md \
  --title "动态分析截图到 HTML 原型差异修复报告" \
  --input "baselineScreenshots=<sdd_path>/pages/<slug>/screenshots/*.png" \
  --input "dynamicDoc=<sdd_path>/pages/<slug>/dynamic.md" \
  --input "prototypePath=本地 HTML 原型" \
  --changed-file "prototype/index.html" \
  --artifact "output/screenshot-prototype-parity/baseline.initial.png" \
  --artifact "output/screenshot-prototype-parity/prototype.final.png" \
  --note "首屏布局：已对齐 / 待修复项 ..." \
  --note "弹窗状态：已对齐 / 待修复项 ..."
```

如果当前项目没有 Playwright 依赖，就使用项目已有 Playwright runner、浏览器自动化脚本或人工打开本地原型，采集等价截图、可见元素、computed style、bbox 和静态资产证据。

## 工作流

1. 规范化输入，确定 `baselineScreenshots`、`dynamicDoc`、`prototypePath`、原型可编辑根目录、输出目录、视口、主内容区 selector、状态矩阵和忽略项。
2. 阅读 `references/comparison-contract.md`，记录比较范围和修复边界。
3. 读取动态分析截图清单和 `dynamic.md`：按截图文件名、`dynamic.md` 截图引用、页面状态、open_path 建立「基准状态矩阵」。
4. 打开本地 HTML 原型并采集对应首屏截图；如果资源加载失败，启动静态服务后用 HTTP URL 采集。
5. 确定主内容区边界。优先使用用户给的 selector；否则从 `main`、`[role=main]`、`.page-content`、`.prototype-main` 等容器推断。如果推断结果仍包含全局导航或无关外壳，先询问用户 selector。
6. 逐项采集原型交互状态：hover、focus、点击展开、弹窗、抽屉、下拉、日期面板、tooltip/popover、校验错误、表格 hover/selected、滚动区域、响应式断点。动态分析截图未覆盖但 `dynamic.md` 明确存在的状态，按 `dynamic.md` 说明还原并标“截图缺口”。
7. 对每个状态分别比较。先用基准截图 vs 原型截图确认用户可见差异，再用原型 snapshot 的 computed style/bbox/可见元素清单定位原因；如果差异明确只是截图中的业务数据值不同，不计入 UI 修复项并写入报告。
8. 在原型根目录中定位可编辑文件：用 `rg` 搜索标题、按钮文案、placeholder、class、图片路径、SVG、iconfont、CSS 变量、脚本交互逻辑。修改最小且可维护的 HTML/CSS/JS/assets。
9. 重新加载本地原型，采集同一状态并再次对照基准截图。循环直到 UI 差异全部修复，或只剩用户明确确认可忽略的差异。
10. 最终生成 `差异报告.md`，包含输入、比较范围、状态矩阵、每轮检测结果、自动修复项、修改文件、已忽略业务数据差异、动态截图缺口、最终剩余差异、验证命令、基准截图、原型截图和原型 snapshot 路径。最终截图和报告需要给用户确认，不能只口头总结。

## 修复准则

- 优先修改原型的源 HTML、局部 CSS、局部 JS 和原型 assets；系统性差异再改共享样式/token。
- 保持原型可离线或可本地服务运行；除用户允许外，不新增依赖线上接口才能展示的关键 UI。
- 对截图中的业务数据，不为了对齐而硬编码某个账号、订单、金额、日期或接口返回图片；只修复容器、布局、字段显隐、占位、加载/错误/空态等 UI 规则。
- 对静态图片/icon，定位并修复 `img/src/srcset`、CSS `background-image/mask-image`、SVG path/use、iconfont class/content、组件内 inline svg 或 canvas 绘制逻辑。
- 对 portal/浮层内容，要打开后比较浮层本身、mask、z-index、位置、尺寸、动画稳定后的状态；HTML 原型可用不同 DOM 实现，但最终视觉和交互要一致。
- 对滚动容器，要比较 overflow、scrollWidth/scrollHeight、clientWidth/clientHeight、offsetWidth/offsetHeight、滚动条宽度、轨道/滑块颜色和圆角，以及滚动后 sticky/header/shadow 的可见效果。
- 不要修改构建产物之外的无关项目文件；不要改接口 mock 或浏览器缓存来消除视觉差异。
- 每次修复后必须重新采集同一状态并对照基准截图；不能只凭代码推断完成。
