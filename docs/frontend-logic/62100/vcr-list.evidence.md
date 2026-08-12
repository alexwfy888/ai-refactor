# YQN Frontend Logic Evidence Map

## Page Match
- route: `/vcr/list`
- pageId: `459a4a7a-4138-4db6-9b9c-0496ff41b3fb`
- pageRouter: `/vcr/list`
- pageName: 录像机列表
- authCode: `None`
- pageLayout/pageType: `LayoutCommon` / `6`
- page-config: `/Users/wangfangyang/Desktop/work/yqn/schema-repo/projects/62100/page-configs/459a4a7a-4138-4db6-9b9c-0496ff41b3fb.json`
- schema-config: `/Users/wangfangyang/Desktop/work/yqn/schema-repo/projects/62100/schema-configs/459a4a7a-4138-4db6-9b9c-0496ff41b3fb.json`
- other candidates:
  - score=45 `/dock/dock-record-control/list` Dock使用记录管理-列表 (/Users/wangfangyang/Desktop/work/yqn/schema-repo/projects/62100/page-configs/01c77115-3b02-4f5b-970f-bbccb44bb00d.json)
  - score=45 `/return-claim-program/list` 退货/认领计划列表 (/Users/wangfangyang/Desktop/work/yqn/schema-repo/projects/62100/page-configs/03210cdd-1928-468d-9caf-a57a946bbc90.json)
  - score=45 `/destruction-list/list` 销毁出库-销毁单 (/Users/wangfangyang/Desktop/work/yqn/schema-repo/projects/62100/page-configs/06db3699-898d-4534-b2b2-0c3b903f401c.json)
  - score=45 `/shipper_rules/list` 货主规则配置 (/Users/wangfangyang/Desktop/work/yqn/schema-repo/projects/62100/page-configs/0896aaf3-f13a-4071-9c2e-4c70e977d4ea.json)
  - score=45 `/material-frame-transport/list` 料框运输列表 (/Users/wangfangyang/Desktop/work/yqn/schema-repo/projects/62100/page-configs/0c18bf94-caf0-4fe4-a00d-d7689b9b62cb.json)

## Schema Page
- title: 录像机列表
- breadcrumb: [{"name": "摄像头管理"}]

## Content Blocks
| block | type | uuid | keys |
| --- | --- | --- | --- |
| tabulation-302866 | table/list | b1062dc1 | uuid,display,visible,filterConfig,columns,operation,tableId,label,componentType,name,rowKey,url |

## Filters
| block | label | name | componentType | componentKey | initial | getter/xProps |
| --- | --- | --- | --- | --- | --- | --- |
| tabulation-302866 | IP地址 | ip | input |  |  | "" |
| tabulation-302866 | 名称 | videoName | input |  |  | "" |

## Columns
| block | label | name | type | width | extra |
| --- | --- | --- | --- | --- | --- |
| tabulation-302866 | 操作 | operation | operation |  | {} |
| tabulation-302866 | id | id | text |  | {} |
| tabulation-302866 | 名称 | videoName | text |  | {} |
| tabulation-302866 | 仓库 | warehouse,warehouseCode | text |  | {} |
| tabulation-302866 | 品牌 | deviceBrand,desc | text |  | {} |
| tabulation-302866 | RTSP协议版本 | rtspVersion | text |  | {} |
| tabulation-302866 | IP地址 | ip | text |  | {} |
| tabulation-302866 | 端口 | port | text |  | {} |
| tabulation-302866 | RTSP端口 | rtspPort | text |  | {} |
| tabulation-302866 | 内网IP | intranetIp | text |  | {} |

## Action-like Schema Nodes
| path | label/name | evidence |
| --- | --- | --- |
| $.schema.content.tabulation-302866 | tabulation | {"label": "tabulation", "name": "tabulation-302866", "url": "/api/40084/yqn_video/video/search"} |
| $.schema.content.tabulation-302866.filterConfig[0] | IP地址 | {"label": "IP地址", "name": "ip"} |
| $.schema.content.tabulation-302866.filterConfig[1] | 名称 | {"label": "名称", "name": "videoName"} |
| $.schema.content.tabulation-302866.columns[0] | 操作 | {"type": "operation", "name": ["operation"], "label": "操作"} |
| $.schema.content.tabulation-302866.columns[0].operation[0] | 编辑 | {"label": "编辑", "type": "link"} |
| $.schema.content.tabulation-302866.columns[0].operation[1] | 编辑密码 | {"label": "编辑密码", "type": "link"} |
| $.schema.content.tabulation-302866.columns[0].operation[2] | 删除 | {"label": "删除", "type": "link"} |
| $.schema.content.tabulation-302866.columns[0].operation[3] | 导入摄像头 | {"label": "导入摄像头", "type": "link"} |
| $.schema.content.tabulation-302866.columns[0].operation[4] | 初始化摄像头 | {"label": "初始化摄像头", "type": "link"} |
| $.schema.content.tabulation-302866.columns[0].operation[5] | 刷新摄像头状态 | {"label": "刷新摄像头状态", "type": "link"} |
| $.schema.content.tabulation-302866.columns[0].operation[6] | 刷新摄像头配置 | {"label": "刷新摄像头配置", "type": "link"} |
| $.schema.content.tabulation-302866.columns[1] | id | {"label": "id", "name": ["id"], "type": "text"} |
| $.schema.content.tabulation-302866.columns[2] | 名称 | {"name": ["videoName"], "label": "名称", "type": "text"} |
| $.schema.content.tabulation-302866.columns[3] | 仓库 | {"name": ["warehouse", "warehouseCode"], "label": "仓库", "type": "text"} |
| $.schema.content.tabulation-302866.columns[4] | 品牌 | {"name": ["deviceBrand", "desc"], "label": "品牌", "type": "text"} |
| $.schema.content.tabulation-302866.columns[5] | RTSP协议版本 | {"label": "RTSP协议版本", "name": ["rtspVersion"], "type": "text"} |
| $.schema.content.tabulation-302866.columns[6] | IP地址 | {"name": ["ip"], "label": "IP地址", "type": "text"} |
| $.schema.content.tabulation-302866.columns[7] | 端口 | {"label": "端口", "name": ["port"], "type": "text"} |
| $.schema.content.tabulation-302866.columns[8] | RTSP端口 | {"label": "RTSP端口", "name": ["rtspPort"], "type": "text"} |
| $.schema.content.tabulation-302866.columns[9] | 内网IP | {"label": "内网IP", "name": ["intranetIp"], "type": "text"} |
| $.schema.content.tabulation-302866.operation[0] | 新建录像机 | {"label": "新建录像机", "type": "primary"} |

## API-like Values In Schema
| path | value |
| --- | --- |
| $.schema.content.tabulation-302866.url | /api/40084/yqn_video/video/search |
| $.schema.content.tabulation-302866.columns[0].operation[2].action.url | /api/40084/yqn_video/video/delete_by_id |
| $.schema.content.tabulation-302866.columns[0].operation[4].action.url | /api/40084/yqn_video/video/init_camera_by_id |
| $.schema.content.tabulation-302866.columns[0].operation[5].action.url | /api/40084/yqn_video/video/flush_camera_status |
| $.schema.content.tabulation-302866.columns[0].operation[6].action.url | /api/40084/yqn_video/video/flush_camera_config |

## Referenced Snippet IDs

## Skeleton Source Matches
| file:line | line |
| --- | --- |
| /Users/wangfangyang/Desktop/work/yqn/62100/src/component/view-real-time-modal/operation/index.t… | http.post('/api/40084/yqn_video/video/flush_camera_config', { |
| /Users/wangfangyang/Desktop/work/yqn/62100/src/component/view-real-time-modal-new/operation/ind… | http.post('/api/40084/yqn_video/video/flush_camera_config', { |

## Parser Files Worth Reading
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/inputNumber.jsx`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/input.jsx`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/batch-input.tsx`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/input-number-range`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/action-input`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/tab`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/tabulation`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/render-component/render/filter.js`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/util/linkages/index.ts`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/base-component/event-func.js`
- `/Users/wangfangyang/Desktop/work/yqn/ycm/parser/base-component/hooks/use-linkages-events.ts`

## Next Reading Order
1. Read the matched page-config and schema-config files above.
2. Explain visible filters, columns, forms, actions, linkages, snippets, and API-like values.
3. Open skeleton source matches only when schema points to custom components, componentKey, API constants, or route overrides.
4. Open parser files only when component/linkage semantics are unclear.
5. If a live URL is available, verify DOM, Network, dialogs/drawers, and refresh behavior.
