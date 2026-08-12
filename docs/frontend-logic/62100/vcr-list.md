# 页面交互逻辑说明

## 1. 页面定位
- URL/路由: `/vcr/list`
- pageId: `459a4a7a-4138-4db6-9b9c-0496ff41b3fb`
- appId: `62100`
- 页面名称: `录像机列表`
- 权限/布局: `pageAuth=false`，`pageLayout=LayoutCommon`，`pageType=6`
- 证据状态: `source-only`
- 证据来源:
  - `page-configs/459a4a7a-4138-4db6-9b9c-0496ff41b3fb.json`
  - `schema-configs/459a4a7a-4138-4db6-9b9c-0496ff41b3fb.json`
  - `docs/frontend-logic/62100/vcr-list.evidence.md`

## 2. 页面形态与区域
- 形态: 单列表页，主体由一个 `tabulation` 模块组成。
- 区域:
  - 顶部筛选区: `IP地址`、`名称`
  - 主表格区: 录像机列表
  - 工具栏: `新建录像机`
  - 行操作区: 编辑、编辑密码、删除、导入摄像头、初始化摄像头、刷新摄像头状态、刷新摄像头配置
- 主要数据对象: 录像机基础信息、仓库、品牌、网络参数、摄像头管理动作
- 关键容器/子体验: 新建录像机抽屉、编辑录像机抽屉、修改用户名密码弹框、导入摄像头弹框

## 3. 初始化与数据加载
- 触发时机: 页面初始化、筛选、分页、刷新时触发表格请求。
- 请求/数据来源: `POST /api/40084/yqn_video/video/search`
- 默认值/URL 入参: 当前 schema 未定义筛选默认值，也没有路由入参映射。
- 加载、空态、错误态:
  - 表格组件通过 parser 的 `tabulation` 能力自动请求并回填 `dataSource`、`total`
  - 成功后列表刷新依赖 `window._yqn.ReFresh()`
  - 空态、错误态样式未从源码中单独定位到，推断走通用表格容器

## 4. 可见控件与数据项
| 区域 | 标签 | 字段/路径 | 控件语义 | 默认值/选项来源 | 联动/校验 |
| --- | --- | --- | --- | --- | --- |
| 筛选区 | IP地址 | `ip` | 输入框 | 无默认值 | 无 |
| 筛选区 | 名称 | `videoName` | 输入框 | 无默认值 | 无 |
| 工具栏 | 新建录像机 | pageId `46a36282-e2a1-48b3-88fb-5086097a9bb7` | 打开抽屉 | 无 | 表单必填校验 |
| 表格列 | id | `id` | 文本 | 列表接口返回 | 无 |
| 表格列 | 名称 | `videoName` | 文本 | 列表接口返回 | 无 |
| 表格列 | 仓库 | `warehouse.warehouseCode` | 文本 | 列表接口返回 | 无 |
| 表格列 | 品牌 | `deviceBrand.desc` | 文本 | 列表接口返回 | 无 |
| 表格列 | RTSP协议版本 | `rtspVersion` | 文本 | 列表接口返回 | 无 |
| 表格列 | IP地址 | `ip` | 文本 | 列表接口返回 | 无 |
| 表格列 | 端口 | `port` | 文本 | 列表接口返回 | 无 |
| 表格列 | RTSP端口 | `rtspPort` | 文本 | 列表接口返回 | 无 |
| 表格列 | 内网IP | `intranetIp` | 文本 | 列表接口返回 | 无 |

## 5. 操作与交互链路
| 入口 | 条件 | 前端处理 | 接口/动作 | 成功反馈 | 失败/取消 | 刷新/跳转 |
| --- | --- | --- | --- | --- | --- | --- |
| 新建录像机 | 始终可见 | 打开抽屉，宽度 `500` | 打开 pageId `46a36282-e2a1-48b3-88fb-5086097a9bb7` | 默认成功提示 | 取消关闭抽屉 | 保存成功后刷新列表 |
| 编辑 | 行级入口 | 将 `tableData.id` 传给编辑页 | 先查 `/api/40084/yqn_video/video/get_by_id`，再保存到 `/api/40084/yqn_video/video/save?ignoreDefaultWarehouseId=true` | 默认成功提示 | 取消关闭抽屉 | 刷新列表 |
| 编辑密码 | 行级入口 | 打开弹框，传入 `id` | `/api/40084/yqn_video/video/save_account?ignoreDefaultWarehouseId=true` | 默认成功提示 | 取消关闭弹框 | 成功后关闭并刷新 |
| 删除 | 行级入口 | 弹二次确认 | `/api/40084/yqn_video/video/delete_by_id` | 默认成功提示 | 取消则不提交 | 刷新列表 |
| 导入摄像头 | 仅 `tableData.deviceBrand.id === 3` 时显示 | 打开导入弹框 | `/api/40098/api/call/video_camera/nas_camera_import` | 默认成功提示 | 取消关闭弹框 | 成功后关闭并刷新 |
| 初始化摄像头 | 行级入口 | 无二次确认，直接调用 | `/api/40084/yqn_video/video/init_camera_by_id` | 默认成功提示 | 失败走通用错误提示 | 刷新列表 |
| 刷新摄像头状态 | 行级入口 | 无二次确认，直接调用 | `/api/40084/yqn_video/video/flush_camera_status` | 默认成功提示 | 失败走通用错误提示 | 刷新列表 |
| 刷新摄像头配置 | 行级入口 | 无二次确认，直接调用 | `/api/40084/yqn_video/video/flush_camera_config` | 默认成功提示 | 失败走通用错误提示 | 刷新列表 |

## 6. 联动与转换逻辑
- `beforeSaveVideoSubmit`:
  - 新建/编辑录像机保存前，把表单数据包装为 `{ reqModel: { ...params } }`
- `beforeSubmitCameraImport`:
  - 导入摄像头提交前，把上传组件返回值转换为后端需要的 `fileId`
- `导入摄像头` 显示条件:
  - `tableData.deviceBrand.id === 3`
- `portRules`:
  - 端口、RTSP端口都使用相同校验，允许最多 5 位数字，或纯字母/中横线组合
- `passwordRules`:
  - 修改密码时要求至少 6 位，允许字母、数字或字符

## 7. API 与数据流
| 触发点 | URL/接口键 | 请求来源 | 响应去向 | 备注 |
| --- | --- | --- | --- | --- |
| 页面初始化/搜索 | `/api/40084/yqn_video/video/search` | 表格筛选参数、分页排序 | 列表 `content` 和 `total` | 主列表接口 |
| 编辑页打开 | `/api/40084/yqn_video/video/get_by_id` | `pageProps.id` | 回填编辑表单 | 编辑专用加载 |
| 新建/编辑保存 | `/api/40084/yqn_video/video/save?ignoreDefaultWarehouseId=true` | 表单数据，经 `beforeSaveVideoSubmit` 包装 | 提示成功并刷新 | 保存接口复用 |
| 修改用户名密码 | `/api/40084/yqn_video/video/save_account?ignoreDefaultWarehouseId=true` | `id + username + password` | 关闭弹框并刷新 | 独立保存接口 |
| 删除 | `/api/40084/yqn_video/video/delete_by_id` | `tableData.id` | 刷新列表 | 有确认文案 |
| 导入摄像头 | `/api/40098/api/call/video_camera/nas_camera_import` | `videoId + fileId` | 关闭弹框并刷新 | 上传 Excel 导入 |
| 初始化摄像头 | `/api/40084/yqn_video/video/init_camera_by_id` | `tableData.id` | 刷新列表 | 无确认 |
| 刷新摄像头状态 | `/api/40084/yqn_video/video/flush_camera_status` | `tableData.id` | 刷新列表 | 无确认 |
| 刷新摄像头配置 | `/api/40084/yqn_video/video/flush_camera_config` | `videoId + recordSchedule=true` | 刷新列表 | 无确认 |

## 8. 自定义组件/运行时补充
- 组件:
  - `wms_video_warehouse_list`
  - `video_device_brand`
- 源码文件:
  - `src/custom/hooks.js`
  - `src/custom/validators.js`
  - `ycm/parser/render-component/render/button/util.js`
  - `ycm/parser/render-component/render/tabulation/index.jsx`
- 用户可感知行为:
  - 列表页主体由通用 `tabulation` 渲染器驱动
  - `action type 4` 打开抽屉，`type 5` 打开弹框，`type 3/8` 直接调用接口，`type 2` 提交表单
  - 带 `shouldRefresh=true` 的操作成功后会触发全局刷新
  - `IP地址` 字段在新建/编辑页是必填，但当前 schema 没挂 `ipRules`，前端未见显式格式校验

## 9. 证据缺口与假设
- [ASSUMPTION]: 表格空态、错误态、统一异常提示走通用低代码渲染器，没有页面级覆写。
- unknown: `wms_video_warehouse_list`、`video_device_brand` 的真实选项接口未在本地仓库定位到，只能确认它们是仓库/品牌选项源 key。
- conflict: `passwordRules` 的提示语写“6-16位”，但正则只明确限制“至少 6 位且字符集合法”，未体现 16 位上限。
- blocked: 当前未做运行时验证，未确认接口响应结构、弹框真实文案、上传返回体和错误码分支。
