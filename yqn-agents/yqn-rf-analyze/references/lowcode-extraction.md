# 低代码后端提取规程（composer/api、composer/process）

目标：把一个低代码流程（`processDefine.json` + req/resp/script）还原成"功能逻辑 / 契约 / 表 / 依赖 / 中间件"五类字段。**全程只读**，复用 `yqn-api-composer` 的只读脚本（不触发其编辑工作流）。

核心方法和 Java 一致：**流程图本身就是调用链——顺着节点走一遍，节点用到什么就记什么。** model 节点→表、serviceTask 节点→依赖、msg 节点→中间件，都是读流程时顺手摘下来的，不另起全仓库搜索。

约定：
- `<composer_root>` = **加载 `yqn-api-composer` 技能后解析出的它自己的根目录**（按 SKILL.md "依赖的深读技能" 解析）。**不要硬编码 `skills/yqn-api-composer`**——技能装到不同位置时该前缀不成立。下文脚本一律写成 `<composer_root>/scripts/<script>`。
- `<api_dir>` = 该接口的流程目录（由 scout / 编排器给定，或用 scout 自带的 `find_flow_dir_by_process_id.py` 定位）。

## 1. 读调用链路（功能逻辑）

低代码的调用链路**现成地写在 `processDefine.json` 里**（节点序列 + 分支 + 边），不用像 Java 那样一跳跳爬。**加载 `yqn-api-composer` 技能**，用它的脚本把这条链路解析成可读视图：

```bash
# 解析 processDefine.json → 可读视图（默认 stdout，不落盘）：节点、边、脚本清单、mermaid
"$(command -v python3 || command -v python)" <composer_root>/scripts/convert_process_to_ai_md.py <api_dir>
# 节点/边/真实节点 id 速查
"$(command -v python3 || command -v python)" <composer_root>/scripts/process_edit.py <api_dir> list
```

顺着这条链路读：入口 → 主流程节点序列/分支 → 出口；每个节点类型（model 取数 / serviceTask 调用 / script 脚本 / msg 发消息 / 子流程等）与其业务意图；分支条件与校验规则。**手里这条节点链路就是后面摘表/依赖/中间件的范围**（等价于 Java 的 `<chain_files>`）。

> **先按 appId 判**：URL 的 appId（`/api/<appId>/`）**不在 `refactor_app_ids` → 直接判外部接口**（其他系统的低代码服务），不必解析流程。
> **appId 在列表内但解析不到流程 → 外部接口 / 或不列**：若该 `/api/call/` URL 经 ops 解析 + 本地都找不到对应流程目录（`api_dir` 缺失）：
> - **前端项目里有对它的调用** → **外部接口**：`apis/<接口>.md` 标 `kind: external`、`归属: 外部接口`，写"外部调用接口"段（运行时样本 + 前端调用代码记请求入参 / 响应出参 / 上游 / 调用位置）。
> - **运行时抓到但前端源码无实际调用** → **直接丢弃**（见 `shared-rules.md` R2）。

> 这一步是为了**读懂**流程；写进产物的「功能逻辑」按**功能等价粒度**（见 `shared-rules.md` R4）——讲清「输入 → 按什么业务规则处理（公式/分支与结果/筛排业务口径/状态/副作用）→ 产出什么」，自然语言 + 复杂配 mermaid，**不抠实现细节**（功能等价不要求）；节点 id/类型只作证据附注，不当正文。

**顺流程一并摘（写进对应 apis/<接口>.md）**：
- **固定/硬编码入参**：节点配置 / `Script_<id>.java` 里写死的常量、恒定标志位。
- **枚举**：流程/脚本引用的 Java 枚举类 → 写**全限定类名 + 列全所有取值**；纯流程里的状态字典也列全值与含义。
- **静态变量 / 常量**：`Script_<id>.java` 引用的常量类 → **全类名 + 常量名 + 值 + 含义**。
- **特殊逻辑**：分支条件、默认值注入、`script` 节点里的转换/校验。

## 2. 接口契约（req/resp）

```bash
# 树形打印请求/响应字段结构
"$(command -v python3 || command -v python)" <composer_root>/scripts/process_edit.py <api_dir> schema-list
```

- 请求来自 `req.json`、响应来自 `resp.json` → 各 **写成字段表**（请求 `字段·类型·必填·位置·说明·来源`，响应 `字段·类型·说明·用途`，嵌套用 `a.b[].c` 路径）。低代码 `/api/call/` 一般为 `application/json`、参数走 body；如流程对接文件上传/表单提交另注明。
- **请求格式/鉴权**：流程接口默认 `Content-Type=application/json`、参数位置=body；登录态/权限由低代码平台统一处理时在「鉴权」行注明（如"平台登录态 + 按 warehouseId 数据隔离"，无特殊则可省略）。
- **响应包装**：低代码响应常有统一外层（如 `{code,message,data}`），先写明包装与成功判定字段，响应表只列 `data` 内业务字段。
- **错误码/失败响应**：从 `script` 节点的 `throw`/错误返回、流程异常分支整理失败返回结构 + 主要业务错误码/触发条件/前端表现，写「错误码/失败响应」段。
- **数据读写**：流程里 model 节点读写的表点名写进头部「数据读写」（字段明细归 `tables.md`）。
- **与运行时样本比对**：拿第2步 `pages/<slug>/dynamic.md` 第7节里该接口的真实 req/resp 样本逐字段核对；不一致处标 🔴 写进"差异"（第4步会据运行时进一步校正）。

## 3. 表结构（实体）

```bash
# 预览 model 节点会得到的 objectId/methodType/returnType/parameters/entityCode
"$(command -v python3 || command -v python)" <composer_root>/scripts/process_edit.py <be_repo> describe-method --mapper <Mapper全限定名> --method <方法名>
# 找不到 Mapper 时先搜
"$(command -v python3 || command -v python)" <composer_root>/scripts/process_edit.py <be_repo> list-mappers --grep <关键字>
"$(command -v python3 || command -v python)" <composer_root>/scripts/process_edit.py <be_repo> list-methods --mapper <Mapper全限定名>
```

- 从流程里的 model 节点取 `entityCode` / Mapper 方法 → 对应表与字段。
- `describe-method` 输出的 `objectId` 才是权威值。
- 记录每张表的读写操作（查/插/改/删）。**字段级**：逐字段记 `字段 · 类型 · 必填 · 默认值 · 说明`（含 id/is_active/created_date/updated_date/created_id/updated_id/trace_id 等公共字段）。
- ⚠️ `tables.md` **只记存储对象，不记 serviceTask/RPC/外部接口**——外部调用在 `apis/` 与 `dependencies-global.md`。

## 4. 第三方依赖（Feign / RPC）

```bash
# 预览一个 serviceTask 会生成的 methodObj
"$(command -v python3 || command -v python)" <composer_root>/scripts/process_edit.py <be_repo> describe-integrate --<参数 见 composer SKILL>
```

**判定口径（权威定义见 `shared-rules.md` R1，同 java-extraction §4）——只记跨进程/远程调用**：
- ✅ 记：serviceTask / 集成节点调到**本服务之外**的能力（yqn 其它服务的 RPC/Feign、外部三方）——依赖表的「类型」按实际远程调用形态写 `Feign` / `RPC` / `HTTP` / `SDK`，**不要写 `serviceTask`**；同时记外部服务/RPC 名、调用目的、入参出参概要、归属(yqn内部其它服务/外部三方)，并补**真实 Maven 坐标**（client/SDK 所属 jar 的 g:a:v，查 `be_repo` 的 `pom.xml`/依赖树；查不到标 🟡 写原因，**不留"未展开"占位**）。
- ❌ **禁止列出**：**script 节点里调本项目内部的本地 Bean/Service**（`be_repo` 内能 `rg` 到实现的，如脚本调 `VideoCameraManager#importXxx`）——那是内部代码，不是依赖，绝不列；基础设施（DB/Redis/ES/Apollo/发号器）归「表」「中间件」。

## 5. 中间件

```bash
# 可用 MQ 模型
"$(command -v python3 || command -v python)" <composer_root>/scripts/process_edit.py <be_repo> list-msg-models --grep <关键字>
```

- `msg` 节点 → MQ 生产/消费（模型名、topic、触发时机）。
- 流程配置里的 ES / 分布式锁 / 事务节点 → 记录边界与作用。

## 置信度

按 `yqn-rf-reviewer` 技能下的 `references/confidence-rules.md` 统一口径：`convert_process_to_ai_md` / `schema-list` / `describe-method` 等权威脚本直接命中且与运行时一致 = 🟢；靠源码关键词推断或仅单方证据 = 🟡；流程目录/元数据拿不到或契约与运行时冲突未解 = 🔴。
