# 布局外壳固定模板

本文件为三套平台（work 后台 / wms 后台 / 官网）提供固定的「顶栏 + 可收起侧边栏」HTML/CSS/JS 模板代码。

## 使用规则

1. 生成 HTML 原型时，**必须**从本文件中复制对应平台的完整外壳模板代码作为页面骨架。
2. 侧边栏菜单项内容按实际需求填写，但外壳结构、样式和交互 JS 禁止修改。
3. 主内容区从 `<div class="main-content">` 开始，仅修改内部业务内容。
4. 侧边栏默认展开；收起后宽度缩小为 48px，仅显示图标或收起箭头。
5. 收起/展开状态通过 `body.sidebar-collapsed` class 切换，使用 CSS transition 动画。
6. 多文件原型中，每个 HTML 文件都必须包含完整外壳模板（含 JS），确保独立可运行。
7. **强制**：work / wms 后台顶栏必须包含 `.global-search` 全局搜索长输入框（位于 logo 右侧、actions 左侧，flex 占据剩余宽度）。
8. **强制**：所有后台平台（work / wms）的侧边栏 collapse/expand 按钮必须以**圆形悬浮按钮**形态放置在 **侧边栏右边缘与主内容区分界线的垂直中点**（`top: 50%; right: -12px; transform: translateY(-50%)`），不允许放置在侧边栏底部或其他不显眼位置。
9. 收起/展开按钮必须始终可见（z-index 高于侧边栏与主内容），收起态时随侧边栏缩窄一同向左平移。
10. **强制（多页面跳转入口唯一位置）**：所有跨 HTML 文件的页面跳转链接必须**全部**放在左侧侧边栏的 `.menu-item` / `.sub-menu-item` 中。主内容区（`<main class="main-content">` 及后代）、顶栏（`.top-bar`）、面包屑区都**严禁**出现「快速切换页面 / 原型导航 / 跳转到 XX 页」类跳转入口。表格行内业务操作与面包屑返回直接父页豁免，但其目标页也必须同时出现在侧边栏菜单中。详见 spec-manifest.yaml 的 `navigationConstraints` 与 SKILL.md 「多页面跳转入口位置硬约束」章节。
11. **强制（侧边栏菜单完整性）**：多文件原型中，每个 HTML 文件的侧边栏菜单都必须包含原型涉及的全部页面项，且当前页对应菜单项必须高亮（`active` 态）。

---

## work 后台外壳模板

### CSS 部分

```css
/* === 外壳布局 === */
:root {
  --work-top: #2b3038;
  --work-sidebar: #1f252c;
  --work-sidebar-deep: #171d23;
  --work-sidebar-hover: #2b333c;
  --work-primary: #0091ff;
  --work-primary-hover: #0b83e6;
  --work-page: #ffffff;
  --work-surface: #ffffff;
  --work-table-head: #f2f3f5;
  --work-table-zebra: #f7f7f7;
  --work-line: #d9dde3;
  --work-line-soft: #eef0f3;
  --work-text: #222831;
  --work-muted: #68727f;
  --work-link: #008de8;
  --work-danger: #e5484d;
  --work-warn: #f59f00;
  --work-success: #18a058;
  --work-top-height: 36px;
  --work-sidebar-width: 184px;
  --work-sidebar-collapsed-width: 48px;
  --work-control-height: 30px;
  --work-range-separator-width: 26px;
  --work-date-icon-width: 28px;
  --work-radius: 3px;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; font-size: 12px; color: var(--work-text); background: #f0f2f5; }

/* Top Bar */
.top-bar { position: fixed; top: 0; left: 0; right: 0; height: var(--work-top-height); background: var(--work-top); display: flex; align-items: center; padding: 0 16px; z-index: 100; }
.top-bar .logo { color: #fff; font-size: 14px; font-weight: 600; margin-right: 24px; }
.top-bar .global-search { flex: 0 1 480px; height: 26px; border-radius: 13px; border: none; background: rgba(255,255,255,0.12); padding: 0 14px 0 32px; font-size: 12px; color: #fff; outline: none; background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%23ffffff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='11' cy='11' r='7'/><line x1='21' y1='21' x2='16.65' y2='16.65'/></svg>"); background-repeat: no-repeat; background-position: 12px center; }
.top-bar .global-search::placeholder { color: rgba(255,255,255,0.5); }
.top-bar .global-search:focus { background-color: rgba(255,255,255,0.18); }
.top-bar .actions { margin-left: auto; display: flex; align-items: center; gap: 16px; color: #adb5c0; font-size: 12px; }

/* Sidebar */
.sidebar { position: fixed; top: var(--work-top-height); left: 0; bottom: 0; width: var(--work-sidebar-width); background: var(--work-sidebar); overflow-y: auto; overflow-x: visible; z-index: 90; transition: width 0.25s cubic-bezier(0.4, 0, 0.2, 1); }
.sidebar .menu-group { padding: 4px 0; }
.sidebar .menu-group-title { padding: 8px 16px; color: #8b949e; font-size: 12px; white-space: nowrap; overflow: hidden; transition: opacity 0.2s; }
.sidebar .menu-item { display: flex; align-items: center; height: 33px; padding: 0 16px; color: #c9d1d9; font-size: 12px; cursor: pointer; transition: background 0.15s; text-decoration: none; white-space: nowrap; overflow: hidden; }
.sidebar .menu-item:hover { background: var(--work-sidebar-hover); }
.sidebar .menu-item.active { background: var(--work-primary); color: #fff; }
.sidebar .menu-item .menu-icon { width: 16px; height: 16px; margin-right: 8px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; font-style: normal; }
.sidebar .menu-item .menu-text { overflow: hidden; text-overflow: ellipsis; transition: opacity 0.2s; }

/* Sidebar Toggle - 圆形悬浮按钮，放在侧边栏右边缘中点 */
.sidebar-toggle { position: fixed; top: 50%; left: calc(var(--work-sidebar-width) - 12px); width: 24px; height: 24px; border-radius: 50%; background: var(--work-primary); color: #fff; display: flex; align-items: center; justify-content: center; cursor: pointer; z-index: 95; box-shadow: 0 2px 6px rgba(0,0,0,0.18); transition: left 0.25s cubic-bezier(0.4, 0, 0.2, 1), background 0.15s; transform: translateY(-50%); }
.sidebar-toggle:hover { background: var(--work-primary-hover); }
.sidebar-toggle .toggle-icon { font-size: 12px; line-height: 1; transition: transform 0.25s; }

/* Collapsed State */
body.sidebar-collapsed .sidebar { width: var(--work-sidebar-collapsed-width); }
body.sidebar-collapsed .sidebar .menu-group-title { opacity: 0; height: 0; padding: 0; overflow: hidden; }
body.sidebar-collapsed .sidebar .menu-item { padding: 0; justify-content: center; }
body.sidebar-collapsed .sidebar .menu-item .menu-icon { margin-right: 0; }
body.sidebar-collapsed .sidebar .menu-item .menu-text { opacity: 0; width: 0; margin: 0; }
body.sidebar-collapsed .sidebar-toggle { left: calc(var(--work-sidebar-collapsed-width) - 12px); }
body.sidebar-collapsed .sidebar-toggle .toggle-icon { transform: rotate(180deg); }
body.sidebar-collapsed .main-content { margin-left: var(--work-sidebar-collapsed-width); }

/* Main Content */
.main-content { margin-left: var(--work-sidebar-width); margin-top: var(--work-top-height); padding: 16px 22px; min-height: calc(100vh - var(--work-top-height)); transition: margin-left 0.25s cubic-bezier(0.4, 0, 0.2, 1); }
.breadcrumb { font-size: 12px; color: var(--work-muted); margin-bottom: 8px; }
.breadcrumb a { color: var(--work-muted); text-decoration: none; }
.breadcrumb a:hover { color: var(--work-primary); }
.page-title { font-size: 18px; font-weight: 700; color: var(--work-text); margin-bottom: 16px; }
```

### HTML 部分

```html
<!-- Top Bar -->
<div class="top-bar">
  <div class="logo">运去哪 · {{系统名称}}</div>
  <input class="global-search" placeholder="搜索菜单、页面、单据号…" />
  <div class="actions"><span>语言</span><span>任务处理</span><span>{{用户角色}}</span></div>
</div>

<!-- Sidebar -->
<div class="sidebar">
  <div class="menu-group">
    <div class="menu-group-title">{{菜单分组1}}</div>
    <a class="menu-item active" href="./{{当前页面}}.html">
      <i class="menu-icon">☰</i><span class="menu-text">{{菜单项1}}</span>
    </a>
    <a class="menu-item" href="./{{目标页面}}.html">
      <i class="menu-icon">☰</i><span class="menu-text">{{菜单项2}}</span>
    </a>
  </div>
  <div class="menu-group">
    <div class="menu-group-title">{{菜单分组2}}</div>
    <a class="menu-item" href="./{{目标页面}}.html">
      <i class="menu-icon">☰</i><span class="menu-text">{{菜单项3}}</span>
    </a>
  </div>
</div>

<!-- Sidebar Toggle（独立于 sidebar 之外，以侧边栏右边缘中点为错点） -->
<div class="sidebar-toggle" id="sidebarToggle" title="收起/展开侧边栏">
  <span class="toggle-icon">◀</span>
</div>

<!-- Main Content -->
<div class="main-content">
  <div class="breadcrumb"><a href="#">{{模块名}}</a> &gt; {{页面名}}</div>
  <div class="page-title">{{页面标题}}</div>
  <!-- 业务内容区从这里开始 -->
</div>
```

### JS 部分（侧边栏收起/展开）

```html
<script>
(function() {
  var SIDEBAR_KEY = 'work-sidebar-collapsed';
  var toggle = document.getElementById('sidebarToggle');
  // 恢复上次状态
  if (localStorage.getItem(SIDEBAR_KEY) === '1') {
    document.body.classList.add('sidebar-collapsed');
  }
  toggle.addEventListener('click', function() {
    document.body.classList.toggle('sidebar-collapsed');
    localStorage.setItem(SIDEBAR_KEY, document.body.classList.contains('sidebar-collapsed') ? '1' : '0');
  });
})();
</script>
```

---

## wms 后台外壳模板

### CSS 部分

```css
/* === 外壳布局 === */
:root {
  --wms-top: #2b3038;
  --wms-sidebar: #222a31;
  --wms-sidebar-deep: #1b2228;
  --wms-sidebar-hover: #303942;
  --wms-primary: #0091ff;
  --wms-primary-hover: #0b83e6;
  --wms-page: #ffffff;
  --wms-surface: #ffffff;
  --wms-table-head: #f1f2f4;
  --wms-table-zebra: #f5f5f5;
  --wms-table-selected: #dff4ff;
  --wms-line: #d9dde3;
  --wms-line-soft: #edf0f2;
  --wms-text: #222831;
  --wms-muted: #68727f;
  --wms-link: #008de8;
  --wms-danger: #e5484d;
  --wms-warn: #f59f00;
  --wms-success: #18a058;
  --wms-top-height: 36px;
  --wms-sidebar-width: 176px;
  --wms-sidebar-collapsed-width: 48px;
  --wms-control-height: 30px;
  --wms-radius: 3px;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; font-size: 12px; color: var(--wms-text); background: #f0f2f5; }

/* Top Bar */
.top-bar { position: fixed; top: 0; left: 0; right: 0; height: var(--wms-top-height); background: var(--wms-top); display: flex; align-items: center; padding: 0 16px; z-index: 100; }
.top-bar .logo { color: #fff; font-size: 14px; font-weight: 600; margin-right: 24px; }
.top-bar .global-search { flex: 0 1 420px; height: 28px; border-radius: 14px; border: none; background: rgba(255,255,255,0.12); padding: 0 14px; font-size: 12px; color: #fff; outline: none; }
.top-bar .global-search::placeholder { color: rgba(255,255,255,0.5); }
.top-bar .actions { margin-left: auto; display: flex; align-items: center; gap: 16px; color: #adb5c0; font-size: 12px; }

/* Warehouse Selector（仓库选择器，位于 actions 区域内、消息图标左侧） */
.warehouse-selector { display: flex; align-items: center; gap: 6px; padding: 0 10px; height: 26px; border-radius: 3px; border: 1px solid rgba(255,255,255,0.15); background: rgba(255,255,255,0.08); cursor: pointer; transition: background 0.15s, border-color 0.15s; position: relative; }
.warehouse-selector:hover { background: rgba(255,255,255,0.14); border-color: rgba(255,255,255,0.25); }
.warehouse-selector .wh-icon { font-size: 13px; line-height: 1; }
.warehouse-selector .wh-name { font-size: 12px; color: #e0e4e8; max-width: 100px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.warehouse-selector .wh-arrow { font-size: 10px; color: #8b949e; transition: transform 0.2s; }
.warehouse-selector.open .wh-arrow { transform: rotate(180deg); }
.warehouse-dropdown { display: none; position: absolute; top: 100%; right: 0; margin-top: 4px; min-width: 180px; background: #fff; border-radius: 4px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); padding: 4px 0; z-index: 110; }
.warehouse-dropdown.show { display: block; }
.warehouse-dropdown .wh-option { display: flex; align-items: center; height: 32px; padding: 0 12px; font-size: 12px; color: var(--wms-text); cursor: pointer; transition: background 0.1s; }
.warehouse-dropdown .wh-option:hover { background: #f0f5ff; }
.warehouse-dropdown .wh-option.selected { color: var(--wms-primary); font-weight: 500; }
.warehouse-dropdown .wh-option.selected::after { content: '✓'; margin-left: auto; font-size: 12px; }

/* Sidebar */
.sidebar { position: fixed; top: var(--wms-top-height); left: 0; bottom: 0; width: var(--wms-sidebar-width); background: var(--wms-sidebar); overflow-y: auto; overflow-x: visible; z-index: 90; transition: width 0.25s cubic-bezier(0.4, 0, 0.2, 1); display: flex; flex-direction: column; }
.sidebar .sidebar-search { padding: 8px 12px; }
.sidebar .sidebar-search input { width: 100%; height: 28px; border-radius: 3px; border: 1px solid rgba(255,255,255,0.12); background: var(--wms-sidebar-deep); padding: 0 8px; font-size: 12px; color: #c9d1d9; outline: none; transition: opacity 0.2s; }
.sidebar .sidebar-search input::placeholder { color: #6b7580; }
.sidebar .menu-group { padding: 4px 0; }
.sidebar .menu-group-title { padding: 8px 12px; color: #8b949e; font-size: 11px; text-transform: uppercase; white-space: nowrap; overflow: hidden; transition: opacity 0.2s; }
.sidebar .menu-item { display: flex; align-items: center; height: 34px; padding: 0 12px; color: #c9d1d9; font-size: 12px; cursor: pointer; transition: background 0.15s; text-decoration: none; white-space: nowrap; overflow: hidden; }
.sidebar .menu-item:hover { background: var(--wms-sidebar-hover); }
.sidebar .menu-item.active { background: var(--wms-primary); color: #fff; }
.sidebar .menu-item .menu-icon { width: 16px; height: 16px; margin-right: 8px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; font-style: normal; }
.sidebar .menu-item .menu-text { overflow: hidden; text-overflow: ellipsis; transition: opacity 0.2s; }

/* Sidebar Toggle - 圆形悬浮按钮，侧边栏右边缘中点 */
.sidebar-toggle { position: fixed; top: 50%; left: calc(var(--wms-sidebar-width) - 12px); width: 24px; height: 24px; border-radius: 50%; background: var(--wms-primary); color: #fff; display: flex; align-items: center; justify-content: center; cursor: pointer; z-index: 95; box-shadow: 0 2px 6px rgba(0,0,0,0.18); transition: left 0.25s cubic-bezier(0.4, 0, 0.2, 1), background 0.15s; transform: translateY(-50%); }
.sidebar-toggle:hover { background: var(--wms-primary-hover); }
.sidebar-toggle .toggle-icon { font-size: 12px; line-height: 1; transition: transform 0.25s; }

/* Collapsed State */
body.sidebar-collapsed .sidebar { width: var(--wms-sidebar-collapsed-width); }
body.sidebar-collapsed .sidebar .sidebar-search input { opacity: 0; pointer-events: none; }
body.sidebar-collapsed .sidebar .menu-group-title { opacity: 0; height: 0; padding: 0; overflow: hidden; }
body.sidebar-collapsed .sidebar .menu-item { padding: 0; justify-content: center; }
body.sidebar-collapsed .sidebar .menu-item .menu-icon { margin-right: 0; }
body.sidebar-collapsed .sidebar .menu-item .menu-text { opacity: 0; width: 0; margin: 0; }
body.sidebar-collapsed .sidebar-toggle { left: calc(var(--wms-sidebar-collapsed-width) - 12px); }
body.sidebar-collapsed .sidebar-toggle .toggle-icon { transform: rotate(180deg); }
body.sidebar-collapsed .main-content { margin-left: var(--wms-sidebar-collapsed-width); }

/* Main Content */
.main-content { margin-left: var(--wms-sidebar-width); margin-top: var(--wms-top-height); padding: 16px 24px; min-height: calc(100vh - var(--wms-top-height)); transition: margin-left 0.25s cubic-bezier(0.4, 0, 0.2, 1); }
.page-path { font-size: 16px; font-weight: 600; color: var(--wms-text); margin-bottom: 12px; }
```

### HTML 部分

```html
<!-- Top Bar -->
<div class="top-bar">
  <div class="logo">运去哪 · {{系统名称}}</div>
  <input class="global-search" placeholder="搜索功能、页面…" />
  <div class="actions">
    <!-- 仓库选择器 -->
    <div class="warehouse-selector" id="warehouseSelector">
      <span class="wh-icon">🏭</span>
      <span class="wh-name" id="whCurrentName">{{当前仓库}}</span>
      <span class="wh-arrow">▼</span>
      <div class="warehouse-dropdown" id="warehouseDropdown">
        <div class="wh-option selected" data-wh="{{仓库1}}">{{仓库1}}</div>
        <div class="wh-option" data-wh="{{仓库2}}">{{仓库2}}</div>
        <div class="wh-option" data-wh="{{仓库3}}">{{仓库3}}</div>
      </div>
    </div>
    <span>消息</span>
    <span>{{用户角色}}</span>
  </div>
</div>

<!-- Sidebar -->
<div class="sidebar">
  <div class="sidebar-search">
    <input placeholder="搜索菜单" />
  </div>
  <div class="menu-group">
    <div class="menu-group-title">{{模块1}}</div>
    <a class="menu-item active" href="./{{当前页面}}.html">
      <i class="menu-icon">☰</i><span class="menu-text">{{菜单项1}}</span>
    </a>
    <a class="menu-item" href="./{{目标页面}}.html">
      <i class="menu-icon">☰</i><span class="menu-text">{{菜单项2}}</span>
    </a>
  </div>
  <div class="menu-group">
    <div class="menu-group-title">{{模块2}}</div>
    <a class="menu-item" href="./{{目标页面}}.html">
      <i class="menu-icon">☰</i><span class="menu-text">{{菜单项3}}</span>
    </a>
  </div>
</div>

<!-- Sidebar Toggle（独立于 sidebar 之外，以侧边栏右边缘中点为错点） -->
<div class="sidebar-toggle" id="sidebarToggle" title="收起/展开侧边栏">
  <span class="toggle-icon">◀</span>
</div>

<!-- Main Content -->
<div class="main-content">
  <div class="page-path">{{路径标题}}</div>
  <!-- 业务内容区从这里开始 -->
</div>
```

### JS 部分（侧边栏收起/展开 + 仓库选择器）

```html
<script>
(function() {
  var SIDEBAR_KEY = 'wms-sidebar-collapsed';
  var toggle = document.getElementById('sidebarToggle');
  if (localStorage.getItem(SIDEBAR_KEY) === '1') {
    document.body.classList.add('sidebar-collapsed');
  }
  toggle.addEventListener('click', function() {
    document.body.classList.toggle('sidebar-collapsed');
    localStorage.setItem(SIDEBAR_KEY, document.body.classList.contains('sidebar-collapsed') ? '1' : '0');
  });

  // 仓库选择器
  var WH_KEY = 'wms-selected-warehouse';
  var whSelector = document.getElementById('warehouseSelector');
  var whDropdown = document.getElementById('warehouseDropdown');
  var whCurrentName = document.getElementById('whCurrentName');
  // 恢复上次选择
  var savedWh = localStorage.getItem(WH_KEY);
  if (savedWh && whCurrentName) {
    whCurrentName.textContent = savedWh;
    var opts = whDropdown.querySelectorAll('.wh-option');
    opts.forEach(function(opt) {
      opt.classList.toggle('selected', opt.getAttribute('data-wh') === savedWh);
    });
  }
  whSelector.addEventListener('click', function(e) {
    e.stopPropagation();
    whSelector.classList.toggle('open');
    whDropdown.classList.toggle('show');
  });
  whDropdown.addEventListener('click', function(e) {
    var option = e.target.closest('.wh-option');
    if (!option) return;
    e.stopPropagation();
    var name = option.getAttribute('data-wh');
    whCurrentName.textContent = name;
    localStorage.setItem(WH_KEY, name);
    whDropdown.querySelectorAll('.wh-option').forEach(function(o) { o.classList.remove('selected'); });
    option.classList.add('selected');
    whSelector.classList.remove('open');
    whDropdown.classList.remove('show');
  });
  document.addEventListener('click', function() {
    whSelector.classList.remove('open');
    whDropdown.classList.remove('show');
  });
})();
</script>
```

---

## 官网外壳模板

### CSS 部分

```css
/* === 外壳布局 === */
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
  --official-sidebar-expanded-width: 180px;
  --official-control-height: 30px;
  --official-radius: 3px;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; font-size: 12px; color: var(--official-text); background: var(--official-page); }

/* Top Info Bar */
.top-info-bar { position: fixed; top: 0; left: 0; right: 0; height: var(--official-topbar-height); background: #fff; border-bottom: 1px solid var(--official-line-soft); display: flex; align-items: center; justify-content: flex-end; padding: 0 16px; z-index: 102; font-size: 12px; color: var(--official-muted); gap: 16px; }

/* Main Navigation */
.main-nav { position: fixed; top: var(--official-topbar-height); left: 0; right: 0; height: var(--official-nav-height); background: #fff; border-bottom: 1px solid var(--official-line); display: flex; align-items: center; padding: 0 20px; z-index: 101; }
.main-nav .nav-logo { font-size: 20px; font-weight: 800; color: var(--official-primary); margin-right: 40px; }
.main-nav .nav-item { padding: 0 16px; height: var(--official-nav-height); display: flex; align-items: center; font-size: 14px; color: var(--official-text); cursor: pointer; position: relative; text-decoration: none; }
.main-nav .nav-item:hover { color: var(--official-primary); }
.main-nav .nav-item.active { color: var(--official-primary); }
.main-nav .nav-item.active::after { content: ''; position: absolute; bottom: 0; left: 16px; right: 16px; height: 3px; background: var(--official-primary); border-radius: 2px 2px 0 0; }
.main-nav .nav-badge { position: absolute; top: 8px; right: 8px; min-width: 16px; height: 16px; border-radius: 8px; background: var(--official-orange); color: #fff; font-size: 10px; display: flex; align-items: center; justify-content: center; padding: 0 4px; }

/* Icon Sidebar */
.icon-sidebar { position: fixed; top: calc(var(--official-topbar-height) + var(--official-nav-height)); left: 0; bottom: 0; width: var(--official-sidebar-width); background: #fff; border-right: 1px solid var(--official-line-soft); display: flex; flex-direction: column; align-items: center; padding: 12px 0; gap: 4px; z-index: 90; transition: width 0.25s cubic-bezier(0.4, 0, 0.2, 1); overflow: hidden; }
.icon-sidebar .sidebar-item { width: 36px; height: 36px; border-radius: 6px; display: flex; align-items: center; justify-content: center; color: var(--official-muted); cursor: pointer; transition: all 0.15s; position: relative; font-size: 16px; flex-shrink: 0; text-decoration: none; }
.icon-sidebar .sidebar-item .sidebar-item-text { display: none; font-size: 12px; white-space: nowrap; margin-left: 10px; }
.icon-sidebar .sidebar-item:hover { background: var(--official-primary-soft); color: var(--official-primary); }
.icon-sidebar .sidebar-item.active { background: var(--official-primary); color: #fff; }

/* Sidebar Toggle */
.icon-sidebar .sidebar-toggle { margin-top: auto; width: 36px; height: 36px; border-radius: 6px; display: flex; align-items: center; justify-content: center; color: var(--official-muted); cursor: pointer; transition: all 0.15s; flex-shrink: 0; }
.icon-sidebar .sidebar-toggle:hover { background: var(--official-primary-soft); color: var(--official-primary); }
.icon-sidebar .sidebar-toggle .toggle-icon { transition: transform 0.25s; font-size: 12px; }

/* Expanded Sidebar */
body.sidebar-expanded .icon-sidebar { width: var(--official-sidebar-expanded-width); align-items: flex-start; padding: 12px 8px; }
body.sidebar-expanded .icon-sidebar .sidebar-item { width: 100%; justify-content: flex-start; padding: 0 12px; border-radius: 4px; }
body.sidebar-expanded .icon-sidebar .sidebar-item .sidebar-item-text { display: inline; }
body.sidebar-expanded .icon-sidebar .sidebar-toggle { width: 100%; justify-content: center; }
body.sidebar-expanded .icon-sidebar .sidebar-toggle .toggle-icon { transform: rotate(180deg); }
body.sidebar-expanded .main-content { margin-left: var(--official-sidebar-expanded-width); }

/* Main Content */
.main-content { margin-left: var(--official-sidebar-width); margin-top: calc(var(--official-topbar-height) + var(--official-nav-height)); padding: 16px 18px; min-height: calc(100vh - var(--official-topbar-height) - var(--official-nav-height)); transition: margin-left 0.25s cubic-bezier(0.4, 0, 0.2, 1); }
```

### HTML 部分

```html
<!-- Top Info Bar -->
<div class="top-info-bar">
  <span>帮助中心</span><span>反馈</span><span>{{用户名}}</span>
</div>

<!-- Main Navigation -->
<div class="main-nav">
  <div class="nav-logo">运去哪</div>
  <a class="nav-item active" href="#">{{导航项1}}</a>
  <a class="nav-item" href="#">{{导航项2}}<span class="nav-badge">3</span></a>
  <a class="nav-item" href="#">{{导航项3}}</a>
</div>

<!-- Icon Sidebar -->
<div class="icon-sidebar">
  <a class="sidebar-item active" href="./{{当前页面}}.html">
    <span>📋</span><span class="sidebar-item-text">{{项1}}</span>
  </a>
  <a class="sidebar-item" href="./{{目标页面}}.html">
    <span>📦</span><span class="sidebar-item-text">{{项2}}</span>
  </a>
  <a class="sidebar-item" href="#">
    <span>⚙️</span><span class="sidebar-item-text">{{项3}}</span>
  </a>
  <div class="sidebar-toggle" id="sidebarToggle">
    <span class="toggle-icon">▶</span>
  </div>
</div>

<!-- Main Content -->
<div class="main-content">
  <!-- 业务内容区从这里开始 -->
</div>
```

### JS 部分（侧边栏展开/收起）

```html
<script>
(function() {
  var SIDEBAR_KEY = 'official-sidebar-expanded';
  var toggle = document.getElementById('sidebarToggle');
  // 官网默认为收起状态（仅图标），展开后显示文字
  if (localStorage.getItem(SIDEBAR_KEY) === '1') {
    document.body.classList.add('sidebar-expanded');
  }
  toggle.addEventListener('click', function() {
    document.body.classList.toggle('sidebar-expanded');
    localStorage.setItem(SIDEBAR_KEY, document.body.classList.contains('sidebar-expanded') ? '1' : '0');
  });
})();
</script>
```

---

## 模板变量说明

| 变量 | 说明 |
|------|------|
| `{{系统名称}}` | 从需求中提取的系统/产品名称 |
| `{{用户角色}}` | 示例用户角色名称 |
| `{{菜单分组N}}` | 侧边栏菜单分组标题 |
| `{{菜单项N}}` | 菜单项文案 |
| `{{当前页面}}` | 当前页面文件名（不含 `.html`） |
| `{{目标页面}}` | 跳转目标页面文件名 |
| `{{模块名}}` | 面包屑中的模块名称 |
| `{{页面名}}` | 面包屑中的当前页面名称 |
| `{{页面标题}}` | 页面主标题 |
| `{{当前仓库}}` | wms 顶栏仓库选择器当前选中的仓库名称 |
| `{{仓库N}}` | wms 仓库选择器下拉列表中的仓库名称选项 |

## z-index 层级约定

| 层级 | 元素 |
|------|------|
| 100 | 顶栏 `.top-bar` / `.top-info-bar` |
| 101 | 官网主导航 `.main-nav` |
| 102 | 官网信息栏 `.top-info-bar` |
| 90 | 侧边栏 `.sidebar` / `.icon-sidebar` |
| 200 | 弹窗遮罩 `.modal-mask` |
| 201 | 弹窗/抽屉 `.drawer` / `.modal` |

## 菜单图标约定

原型中的菜单图标使用纯文本占位符（如 `☰`、`📋`、`📦`、`⚙️`），不依赖外部图标库。生成时可根据业务含义选用合适的 emoji 或文字符号。

## 批注系统嵌入约束（强制）

生成原型时，批注系统必须遵守以下规则：

1. 严禁自行实现任何简化版批注 JS（如 `annotation.js`）。批注系统必须逐字复制自 `skills/yqn-html-prototype-annotation/references/annotation-system-template.html` 模板。
2. 批注系统代码放置在每个 HTML 文件的 `</body>` 标签之前、业务内容之后，多文件原型中每个 HTML 文件都必须独立嵌入一份完整模板。
3. 不允许以 `<script src="./annotation.js"></script>` 或任何外部资源引用的方式替代。
4. 详细规则参见 `skills/yqn-html-prototype-annotation/SKILL.md`。
