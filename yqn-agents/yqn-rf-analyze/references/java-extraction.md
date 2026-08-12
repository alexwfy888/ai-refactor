# 传统 Java 后端提取规程（Controller / Service / Mapper / RPC）

目标：把一个传统 REST 接口（路径不含 `/api/call/`）还原成"功能逻辑 / 契约 / 表 / 依赖 / 中间件"五类字段。**全程只读**。

核心方法：**顺着调用链走一遍，链路上用到什么就记什么。** 表、依赖、中间件不是"去仓库里搜"，而是读调用链方法体时**顺手摘下来的**——`rg` 只用来"找入口"和"跳不过去时定位下一跳"。约定 `<be_repo>` = 后端仓库根。

## 1. 找入口：路径 → Controller 方法

```bash
# 完整路径直接命中（注意类级 + 方法级 @RequestMapping 可能拆两段拼）
rg -n "@(RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping)\s*\(.*<path尾段>" <be_repo> --type java -g '!**/composer/**'
rg -n "@RequestMapping\s*\(\s*\"<类级前缀>" <be_repo> --type java
```

记录：Controller 类 + 方法、HTTP method、完整路径、入参 DTO、返回类型。

> **先按 appId 判**：接口 URL 的 appId（`/api/<appId>/`）**不在 `refactor_app_ids` → 直接判外部接口**（其他系统），不必再去 `be_repo` 找实现。
> **appId 在列表内但找不到实现 → 外部接口 / 或不列**：若该路径在 `be_repo` 内（含类级+方法级前缀拼接、网关转发后）确实定位不到 Controller/实现：
> - **前端项目里有对它的调用**（API 封装 / 请求代码）→ **外部接口**：`apis/<接口>.md` 标 `kind: external`、`归属: 外部接口`，写"外部调用接口"段（用 `dynamic.md` 运行时样本 + 前端调用代码记请求入参 / 响应出参 / 上游 / 调用位置），不再往下爬调用链。
> - **运行时抓到但前端源码无实际调用**（API 封装/请求代码都没有）→ **直接丢弃**（见 `shared-rules.md` R2）。

## 2. 沿调用链走一遍（主干）

从 Controller 方法体往下读：`Controller#method → Service(Impl)#method → 它调用的 helper/manager → Mapper#method / RPC`。`rg` 只在导航跳不过去时帮你定位下一跳：

```bash
rg -n "class <XxxServiceImpl>|interface <XxxService>" <be_repo> --type java   # 找 Service 实现
rg -l "<MapperName>" <be_repo> --glob '*.xml'                                  # 找某 Mapper 的 XML 在哪
```

**边走边读懂业务**：关键校验、分支、状态流转、计算公式、副作用。写进产物的「功能逻辑」按**功能等价粒度**（见 `shared-rules.md` R4）——讲清「输入 → 按什么业务规则处理（公式/分支与结果/筛排业务口径/状态/副作用）→ 产出什么」，自然语言 + 复杂配 mermaid；**不抠 SQL join/事务/并发等实现细节**（功能等价不要求），类名/方法名/代码行只作证据附注，不把方法链当正文。

> 走完这一遍，你手里就有了这条接口**实际经过的方法集合**。下面（表/依赖/中间件）就在这个集合里"看用到什么"，**不再另起全仓库搜索**。

**顺链路一并摘（写进对应 apis/<接口>.md）**：
- **固定/硬编码入参**：方法里写死的常量参数、恒定标志位（如某 flag 恒传 true）。
- **枚举**：链路用到的枚举类 → 写**全限定类名**（如 `com.yqn.video.enums.DeviceStatusEnum`）并**列全该枚举所有取值**（不只命中的那个）+ 每个值含义。`rg -n "enum <名>" <be_repo> --type java` 定位枚举类后读全。
- **静态变量 / 常量**：链路用到的 `static final` 常量、常量类 → 写**全类名 + 常量名 + 值 + 含义**。
- **字典/魔法值**：固定值/魔法判断（如 `status==3`）记值与含义。
- **特殊逻辑**：默认值注入、关键分支、幂等/去重键、提交前后的特殊转换。

## 3. 存储（MySQL 表 / ES 索引 / Redis Key —— 看链路里实际访问了什么）

写进 `tables.md` 时标 **存储类型**（**只记存储对象，不记任何外部接口/HTTP/RPC**——那是 `apis/` 与 `dependencies-global.md` 的事）：
- **MySQL**：链路上每个 Mapper 方法 → 读它的 SQL（XML select/insert/update/delete 或注解 SQL）→ 摘表名、读写操作；MyBatis-Plus 实体看 `@TableName`/`@TableId`/`@TableField`。**字段级**：逐字段记 `字段 · 类型 · 必填 · 默认值 · 说明`（据实体/DTO 类型、`@TableField`、建表 SQL 的 `NOT NULL`/`DEFAULT`；公共字段 id/is_active/created_date/updated_date/created_id/updated_id/trace_id 一并列）。
- **ES**：链路里 `ElasticsearchRestTemplate`/`RestHighLevelClient` 读写 → 摘索引名、关键字段、doc id、读写（字段说明里"必填/默认值"可填"—"）。
- **Redis**：链路里 `RedisTemplate`/`Redisson`/缓存注解（`@Cacheable` 等）→ 摘 key 模式、值结构、用途(缓存/锁/计数)、TTL、读写。
- 链路没走到的 Mapper 方法/存储访问**不计入**。

## 4. 第三方依赖（只记**跨进程/远程**调用）

> 判定口径与 Maven 坐标规则的**权威定义见 `shared-rules.md` R1**；下面是 Java 链路里的落地操作。

**判定口径**：只记链路里**真正发起的跨进程/远程调用**——
✅ **算**：`FeignClient` / `@DubboReference` / `RestTemplate` / `WebClient` / `HttpUtil` / 第三方 SDK 等**调到本服务之外**的能力。包含两类，用「归属」区分：
  - `yqn内部`：调 **yqn 的其它服务**（如 WMS/库存/用户中心的 Feign/Dubbo client）——本 be_repo 内没有它的实现，是远程服务。
  - `外部三方`：真正的外部（SaaS/开放平台/短信/推送/支付/物流/OCR/地图/对象存储等）。
- ❌ **禁止列出（这是常见错误）**：
  - **本项目/本服务内部的普通调用**——`be_repo` 内能定位到实现的本地 `@Service`/`Manager`/`Component`/`Util`/工具类方法调用（如 `VideoCameraManager#importXxx`）。它们是内部代码，重建即内部代码，**不是依赖，绝不列**。判据：能在 `be_repo` 内 `rg` 到该类的实现 → 内部，不列。
  - 基础设施（另段记）：场景数据库/MySQL（→第3节「表」）、Apollo、Redis、ES（→「中间件」）、序列号/发号器。

记：客户端名、目标服务、调用方法、入参出参概要、调用目的、归属(yqn内部其它服务/外部三方)。
- **Maven 坐标（必填，每条依赖都要做，不可写"未展开/项目内 client/—"占位）**——按步定位 `groupId:artifactId:version`：
  1. **找 client/SDK 类的 import 包名**：读调用处该 client 接口/SDK 类的 `import com.xxx.yyy.ClientX;`，包名前缀即归属 jar 线索。
  2. **反查所属 jar 坐标**：
     - `mvn -q dependency:tree`（在 `be_repo` 对应模块可用时最准）→ 搜包名/artifact 关键字定位 `g:a:v`；
     - 或 `rg -n "<artifactId 关键字>" <be_repo>/pom.xml <be_repo>/**/pom.xml`（含父 pom / dependencyManagement，版本可能在父 pom 或 `<properties>` 里，需顺藤摸到具体版本号）；
     - 仍不确定可在本地仓库 `~/.m2/repository/<groupPath>/` 下核对实际 jar 版本目录。
  3. **本地声明的 Feign（无独立 jar）**：记「无独立 jar；上游服务=<服务名>」，并补它依赖的 api/model jar 坐标（若有）。
  4. 三步都拿不到具体版本 → 标 🟡 并写「已查 pom/依赖树，版本未定位」原因；**不允许留空或占位**。
- "注入了但本链路没调到"的依赖不算。

## 5. 中间件（看链路方法体里出现了什么）

- 读链路方法体，出现即记：
  - **MQ 生产**：`RabbitTemplate`/`KafkaTemplate`/`convertAndSend`/`send(...)` → 本接口发的 topic/queue + 触发时机。
  - **锁 / 事务 / ES**：`RedissonClient`/`lock(...)`、方法上的 `@Transactional`（范围与传播）、`ElasticsearchRestTemplate`/`RestHighLevelClient` 读写。
- 消费侧 `@RabbitListener`/`@KafkaListener` 是**另一条入口**，不混入本接口正文；若本接口发的消息有下游消费者，作为"下游影响"线索注明即可。

## 6. 接口契约（req/resp）

- **请求格式**：看 `@RequestMapping`/`@PostMapping` 的 `method`、`consumes`、`@RequestBody`/`@RequestParam`/`@PathVariable`/`@RequestPart` → 定 Content-Type（json/form/multipart）与每个字段的**位置**（body/query/path/header）；文件上传（`MultipartFile`）必写 `multipart/form-data`。
- **鉴权/数据权限**：方法/类上的鉴权注解（`@PreAuthorize`/自定义权限注解/拦截器）、登录态要求、以及代码里按 `warehouseId`/租户等做的**数据权限过滤** → 写「鉴权」行。
- 请求：Controller 入参 DTO 字段（含 `@NotNull`/`@Valid`/`@Pattern` 等校验注解 → 也是校验规则证据）→ **写成请求字段表**（`字段·类型·必填·位置·说明·来源`，嵌套用 `a.b[].c` 路径）。
- 响应：返回 VO/DTO 字段 → **写成响应字段表**（`字段·类型·说明·用途`）；**若返回统一包装**（如 `Result<T>`/`{code,message,data}`）先写明包装与成功判定字段，表里只列 `data` 内业务字段。
- **错误码/失败响应**：从业务异常（`throw new XxxException(code,msg)`）、全局异常处理器（`@ControllerAdvice`）、校验失败返回 → 整理失败返回结构 + 主要业务错误码/触发条件/前端表现，写「错误码/失败响应」段。
- **数据读写**：本接口调用链落到的表（写哪些/读哪些）点名写进头部「数据读写」（字段明细仍归 `tables.md`）。
- **与运行时比对**：拿第2步 `pages/<slug>/dynamic.md` 第7节该接口真实 req/resp 样本逐字段核对；不一致标 🔴 写进"差异"（第4步据运行时进一步校正）。

## 置信度

按 `yqn-rf-reviewer` 技能下的 `references/confidence-rules.md` 统一口径：调用链完整命中（Controller→Service→Mapper）且与运行时一致 = 🟢；路径拆段/反射/动态代理导致只能推断或仅单方证据 = 🟡；找不到实现、Mapper XML 缺失、契约与运行时冲突未解 = 🔴。
