# YQN schema / skeleton / parser 映射速查

## 目录角色

- `schema-repo/projects/<appId>/page-configs/`：页面路由和元信息。一页一个 JSON，文件名通常是 `pageId`。
- `schema-repo/projects/<appId>/schema-configs/`：页面渲染 schema。一页一个 JSON，`pageId` 与 `page-configs` 对应。
- `schema-repo/projects/<appId>/linkages/`：跨字段联动配置，通常包含 `pageId`、触发字段、目标字段、事件类型和逻辑 snippet id。
- `schema-repo/projects/<appId>/snippets/linkage/`：联动条件和执行代码，`originalCode` 是最直接的行为证据。
- `schema-repo/projects/<appId>/snippets/trans/`：展示、提交或字段值转换代码。
- `schema-repo/projects/<appId>/snippets/visualVariable/`：动态展示、显隐、样式或变量表达式。
- `schema-repo/projects/<appId>/component-configs/`：复用组件配置，遇到自定义组件或 `componentKey` 时查。
- `<skeleton_root>/src/config/routes.js`：手写 React 路由；schema 页面入口不一定在这里。
- `<skeleton_root>/src/config/api.ts`：接口常量、业务注释和部分接口命名。
- `<skeleton_root>/src/custom/`：表格/组件渲染、校验、转换、拦截器和 hooks。
- `<skeleton_root>/src/custom-component/`、`src/component/`、`src/biz-component/`：业务自定义组件实现。
- `<parser_root>/render-component/render/`：schema 基础控件渲染器。
- `<parser_root>/util/linkages/`：联动规则执行。
- `<parser_root>/base-component/`：页面上下文、事件、路由、运行时 store。

## 字段读法

### page-configs

| 字段 | 读法 |
| --- | --- |
| `pageId` | 页面唯一 ID，用于关联 schema、linkage、snippet。 |
| `pageRouter` | URL 路由匹配主键。 |
| `pageName` / `pageTitle` | 页面名称；优先用于对用户解释。 |
| `pageType` | 页面形态枚举；具体含义以 schema 内容和运行时为准。 |
| `pageLayout` | 外壳布局，如 `LayoutCommon`。 |
| `pageAuth` / `authCode` | 权限线索；仍需运行时或权限配置确认。 |

### schema-configs

| 字段 | 读法 |
| --- | --- |
| `schema.page.title` | 页面标题。 |
| `schema.page.breadcrumb` | 面包屑/导航上下文。 |
| `schema.layout` | 区域布局，只用于理解区域顺序。 |
| `schema.content` | 页面主体配置，按每个 content block 解析。 |
| `filterConfig` | 筛选项列表；`name` 是提交字段，`label` 是用户可见标签。 |
| `columns` | 表格列；`name` 是响应字段或展示字段，`label` 是列名。 |
| `componentType` | 控件语义；旧 `fuzzySelect` 表示远程搜索下拉，旧 `customSelect` 表示一次性加载后前端过滤下拉。 |
| `componentKey` | 选项数据源、业务组件或渲染器线索；必须继续搜索源码和配置。 |
| `getter.path` | 默认值来源，常见 `${pageProps.xxx}`。 |
| `initialValue` | 页面首次渲染默认值。 |
| `visible` / `display` / `need` | 显隐、是否启用、是否必需的线索；动态条件要追 visualVariable/linkage。 |
| `xProps` | 组件扩展参数，包含 placeholder、范围、模式、额外请求参数等。 |

## 证据判断

- `confirmed`：schema、骨架源码、运行时至少两者一致，或单一证据足够直接。
- `schema-only`：schema 有配置，但运行时/骨架未确认。
- `source-only`：骨架源码有逻辑，但目标页面是否使用未确认。
- `runtime-only`：页面运行时可见，但源码未定位。
- `conflict`：URL、schema、骨架源码或 parser 解释冲突，必须写明采用依据。
- `unknown`：字段含义、枚举、权限、接口或异常语义无法确认。
- `blocked`：登录、权限、验证码、数据缺失或安全边界导致无法验证。
