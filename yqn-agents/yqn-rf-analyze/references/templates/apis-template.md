# apis/<接口>.md 模板（一个接口一篇文档，page/linked-page/dialog 通用）

> **一个后端接口 = 一篇文档，但按 registry 归属去重——只产你 owner 的接口**。落点按 `endpoint_registry[].doc_path`：
> - `scope:"shared"`（≥2 单元用）→ 写**全局** `_yqn_refactor_sdd/apis/<接口>.md`（owner 单元写一次，其余单元按名引用，不重复）。
> - `scope:"exclusive"`/`"external"` → 写本单元 `pages/<slug>/apis/<接口>.md`。
> - 文件名 `<接口>` = 真实 URL 去掉 `/api/<appId>` 前缀后用 `-` 连接（冲突时加 method 前缀），如 `video-search.md`、`post-video-save.md`。
> **本项目接口契约必写；固定参数/枚举/依赖/中间件没有就整段省略**（不写"无"占位）。字段 = 后端 DTO/schema + 前端约束/入参映射，与 dynamic.md 第7节真实样本对齐。
> **外部接口 / 是否列出（按优先级判定）：**
> 1. **接口 URL 的 appId（`/api/<appId>/`）不在 `refactor_app_ids` → 外部接口**（其他系统/服务）：`kind: external`、`归属: 外部接口`，写"外部调用接口"段，**不进后端实现分析**。
> 2. appId 在列表内、但后端无实现、仅前端有调用 → 也按**外部接口**处理（入参/出参以运行时 + 前端调用代码为证据）。
> 3. **playwright 运行时抓到、但前端源码里找不到实际调用** → **直接丢弃**（权威定义见 `../shared-rules.md` R2：不建 apis 文档、不映射、不写说明；source-only 接口例外）。

```markdown
# 接口 — <method> <真实 URL>
- kind: low-code / java / **external**（本项目代码内找不到实现 → 外部/上游接口）
- source: runtime（实测命中）/ source-only（仅代码发现）
- 归属: 本项目（be_repo 内可定位实现）/ **外部接口**（be_repo 内找不到，仅被本项目调用）
- 代码定位: <流程目录 / Controller#方法；外部接口填"本项目无实现，调用发起处：<前端/服务代码位置>">
- 请求格式: Content-Type=<application/json | multipart/form-data | x-www-form-urlencoded> · 参数位置=<body / query / path / 混合>（文件上传、form 提交必写）
- 鉴权: <需登录 / 权限码 `<code>` / 需要 header `<X>` / 按 warehouseId 等做数据权限隔离 / 无——均标证据等级>
- 数据读写: <写 `<表>`；读 `<表/索引/Key>`>（存储字段明细见本单元 `tables.md`，此处只点名让重建者知道副作用；无则省略）
- 功能 / 处理逻辑: <这个接口做什么——按**功能等价粒度**写（见 `../shared-rules.md` R4）：输入 → 按什么业务规则处理（计算公式/分支与结果/筛排业务口径/状态流转/副作用）→ 产出什么；自然语言、复杂配 mermaid，不抠 SQL/事务/并发等实现细节>

## 外部调用接口   ← 仅 kind=external 才出现
> 外部接口判定：**接口 appId 不在 `refactor_app_ids`**（其他系统），或 appId 在内但后端无实现仅前端有调用。无本项目后端源码，契约以运行时样本 + 前端调用代码为准。（运行时抓到但前端源码无实际调用的接口，直接丢弃、不列出、不写说明。）
- 上游服务: <域名 / 服务名（能判断则填，否则标 🟡 未知）>
- **请求入参**：

| 字段 | 类型 | 必填 | 位置 | 说明 | 来源 |
|---|---|---|---|---|---|
| `<field>` | `<type>` | 是 / 否 | body/query/path/header | `<含义>` | 运行时样本 / 前端拼装 / 调用处代码 |

- **响应出参**：

| 字段 | 类型 | 说明 | 用途 |
|---|---|---|---|
| `<field>` | `<type>` | `<含义>` | `<前端怎么用>` |

- 调用发起位置: <本项目哪个按钮/动作/代码位置发起此调用>
- 证据: 仅运行时观测 / 调用方代码；契约不确定处标 🟡/🔴

## 契约   ← 本项目接口必写；外部接口可只在"外部调用接口"段写入参/出参

### 请求入参
> 后端 req.json/DTO + 前端约束/URL 入参映射；嵌套字段用 `a.b[].c` 路径；「位置」标 query/path/body/header；与 dynamic.md 第7节真实样本逐字段核对。

| 字段 | 类型 | 必填 | 位置 | 说明 | 来源 |
|---|---|---|---|---|---|
| `page` | number | 否 | body | 页码，运行时为 `1` | runtime |
| `size` | number | 否 | body | 每页数量，运行时为 `100` | runtime |
| `warehouseId` | long | 是 | body | 当前仓库 ID，运行时为当前页面仓库上下文 | runtime |
| `<field>` | `<type>` | 是 / 否 | body/query/path | `<含义 / 约束 / 固定值>` | runtime / DTO / 前端拼装 |

### 响应出参
> resp.json/VO；**若有统一包装**（如 `{code, message, data}`/`{success, data}`）先写明包装结构与"成功判定字段"，下表只列 `data`（或 `data.content[]`）内业务字段；嵌套字段用 `a.b[].c` 路径；同义/不确定字段写明"以运行时响应为准"。

| 字段 | 类型 | 说明 | 用途 |
|---|---|---|---|
| `content[]` | array | 列表数据 | 表格/下拉渲染 |
| `content[].id` | long | 主键 ID | 行标识/提交回传 |
| `page`, `size`, `total`, `isLast` | number/boolean | 分页信息 | 分页 |
| `<field>` | `<type>` | `<含义>` | `<前端怎么用>` |

- 与运行时比对: <match / 🔴 差异处（与 dynamic.md 第7节真实样本逐字段核对）>

## 错误码 / 失败响应   ← 有才出现
> 重建要还原**失败语义**：失败返回结构 + 主要业务错误码 + 触发条件 + 前端表现。来源 = 后端逻辑（throw/校验）+ 运行时观测到的失败响应。
- 失败返回结构: <如 `{code:<非0>, message:"...", data:null}`；HTTP 状态（200 业务码 / 4xx / 5xx）>

| 错误码/标识 | 含义/触发条件 | 前端表现 | 来源 |
|---|---|---|---|
| `<code/msg>` | <如 库存不足 / 单据已处理 / 无权限> | <toast / 行内提示 / 拦截不刷新> | 后端逻辑 / 运行时 |

## 固定参数 / 特殊逻辑   ← 有才出现
- 固定/硬编码入参: <字段=值（恒定原因），如 `ignoreDefaultWarehouseId=true`>
- 特殊处理: <提交前转换 / 默认值注入 / 关键分支 / 幂等键 / 隐式条件，如"前端把表单包成 `{reqModel:{...}}` 再提交">

## 枚举 / 静态变量 / 固定值   ← 涉及才出现
> 枚举写**全限定类名**并**列全所有取值**（不只列命中的那个）；静态常量写**全类名 + 常量名 + 值**。这些会被汇总进全局 `enums-global.md`。

### 枚举 `<com.xxx.XxxStatusEnum>`（用途：<字段/语义>）
| 值/code | 名称 | 含义 |
|---|---|---|
| 1 | PENDING | 待处理 |
| 2 | PROCESSING | 处理中 |
| 3 | DONE | 完成 |
（**列全**该枚举所有值；前端枚举写常量对象的文件路径 + 全部取值）

### 静态变量 / 常量 `<com.xxx.XxxConstants>`
| 常量名 | 值 | 含义 |
|---|---|---|
| `DEFAULT_PAGE_SIZE` | 20 | 默认分页大小 |

### 字段取值约束（固定值/魔法值）
| 字段路径 | 值 | 含义 | 来源 |
|---|---|---|---|
| `deviceBrand.id` | 3 | NAS，满足才显示"导入摄像头" | 前端常量 |

## 第三方依赖   ← 仅当调用链有**跨进程/远程**调用才出现，否则整段省略
> 判定口径与 Maven 坐标规则**权威定义见 `../shared-rules.md` R1**。要点：
> **只记跨进程/远程调用**：经 Feign/Dubbo/RestTemplate/WebClient/HttpUtil/第三方 SDK 调到**本服务之外**的能力，用「归属」分 `yqn内部其它服务` / `外部三方`。
> **禁止列出本项目内部调用**：`be_repo` 内能定位实现的本地 `@Service`/`Manager`/`Component`/`Util` 方法调用（如 `VideoCameraManager#importXxx`）是内部代码，**不是依赖，绝不列**。也不含 DB/Apollo/Redis/ES/发号器（见「表」「中间件」）。
> **Maven 坐标必填**：列出的每条都要有真实 `groupId:artifactId:version`（从 `be_repo` 的 `pom.xml`/依赖树取）；本地 Feign 声明则注明「无独立 jar + 上游服务名」；查不到标 🟡 写原因，**不写"未展开/项目内 client"占位**。会被汇总进全局 `dependencies-global.md`。

| 依赖/服务 | 类型(RPC/Feign/Dubbo/HTTP/SDK) | 归属(yqn内部其它服务/外部三方) | 调用目的 | 入参(含固定值)/出参概要 | Maven 坐标(g:a:v) | 置信度 |
|---|---|---|---|---|---|---|

## 中间件   ← 仅当调用链涉及 MQ/ES/锁/事务才出现，否则整段省略
- MQ: <模型/topic · 生产/消费 · 触发时机>
- ES / 锁 / 事务: <类型 · 作用/边界>
```

> 本单元 owner 的接口才产 `apis/*.md`（shared 落全局 `apis/`，exclusive/external 落本单元 `apis/`）；非 owner 的 shared 接口只在 `requirements.md` 按名引用其 `doc_path`。接口总清单在根 `index.md`，功能→接口映射在 `requirements.md`。
