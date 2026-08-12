---
name: yqn-api-composer
description: YQN 低代码流程执行技能，聚焦流程读取、结构化编辑命令和 Script_<id>.java 实现规范
---

## 主要负责

1. **读流程**：阅读并解释 `processDefine.json`，必要时转成会话内临时视图。
2. **改流程**：结构化修改流程拓扑，而不是手改 JSON。
3. **改 schema**：修改 `req/resp` schema 并重生成 Java。
4. **写脚本**：编写或补全 `script/Script_<id>.java`。
5. **验收交付**：完成流程校验、必要编译和风险说明。

下文统一用：

- `<repo_root>` 表示 `$(git rev-parse --show-toplevel)`
- `<skill_root>` 表示本技能目录；在本仓库内以 `skills/yqn-api-composer` 为准，如同步或软链到 `.cursor/skills/yqn-api-composer` 则等价
- `<flow_dir>` 表示具体流程目录，即 `<repo_root>/.../composer/api/<api_code>` 或 `<repo_root>/.../composer/process/<process_code>`
- `process_edit.py` 的第一个位置参数统一记作 `<workdir>`：执行全局子命令时传 `<repo_root>`，操作具体流程目录时传 `<flow_dir>`

说明：下文命令示例统一写 `"$(command -v python3 || command -v python)"`，自动选择可用的 Python 解释器。

## 代码结构速览

低代码相关代码全部挂在各后端模块的 `composer/` 包下，重点目录包括：

- `composer/api/`：对外 API 流程目录集合
- `composer/process/`：子流程 / 公共流程 / 复用流程
- `composer/bo/`：业务对象 / 中间对象
- `composer/dao/`：Mapper / DAO / 自定义查询接口
- `composer/domain/`：实体、Example、Condition、持久化模型
- `composer/es/domain/` 与 `composer/es/repository/`：ES 索引模型与仓储
- `composer/job/`：定时任务、补偿任务、调度逻辑
- `composer/mq/`：消费逻辑与消息体

`api/` 与 `process/` 采用相同的流程目录结构，最小工作单元都是一个流程目录：

- `processDefine.json`：流程拓扑真相来源
- `req/`：请求 schema 与生成 Java 类
- `resp/`：响应 schema 与生成 Java 类
- `script/`：`Script_<id>.java`

## 基本工作方式

命中低代码流程任务后，必须先读当前流程，再继续分析、定位或修改；不要在未理解当前拓扑、脚本清单和请求/响应模型前直接改文件。

搜索与实现时，优先找同模块、同节点类型、同角色的现有脚本或流程作为样板；外部依赖类、Mapper 方法、请求/响应类型签名不确定时，必须先验证真实定义，再编码。涉及第三方依赖包、外部 import、类来源不确定时，必须先用 `java-dependency-inspector` 技能确认，不要猜包名。

按任务类型路由：

- 读流程：先读当前流程，再用 `convert_process_to_ai_md.py` 生成会话内临时视图
- 改流程：先读当前流程，再按本文件用 `process_edit.py` 结构化修改
- 改 schema：先读当前流程，再按本文件用 `schema-*` / `regenerate-java`
- 补脚本：先读当前流程和临时视图，再补 `Script_<id>.java`

如果任务同时涉及流程结构、schema 和脚本实现，默认顺序必须是：

1. 先读流程
2. 再改结构和/或 schema
3. 最后补脚本并验收

如果任务是**新增逻辑**（不是仅修 bug、补脚本、改字段），必须先把方案规格化：明确这段逻辑需要哪些节点、节点顺序、分支/循环关系、哪些节点需要脚本、哪些节点依赖 `model` / `serviceTask` / `childProcess` / `es` / `gateway`。节点方案未明确前，不要直接落 `process_edit.py` 改动。

新增逻辑时，默认先输出一份**节点规划清单**，至少包含：

- 目标：这段新增逻辑要解决什么问题
- 入口节点：准备从哪个现有节点后接入，或替换哪一段现有链路
- 节点清单：计划新增 / 复用哪些节点，以及每个节点的类型
- 拓扑顺序：节点之间如何串联
- 分支/循环：是否需要 gateway / loop，条件和流向是什么
- 脚本清单：哪些节点需要新增或修改 `Script_<id>.java`
- 外部依赖：哪些节点依赖 mapper / serviceTask / childProcess / ES / 其它外部能力
- 前置确认：有哪些字段、方法签名、返回类型、节点能力需要先确认

在这份清单给出并确认前，不要直接进入拓扑编辑或批量生成脚本。

## 硬约束

- 除非用户明确要求，不要为了记录过程创建额外 `.md` 文件
- 不要手工编辑 `processDefine.json`
- 不要手工编辑 `req/req.json`、`resp/resp.json`、`req/*.java`、`resp/*.java`、`*_jdefine.json`
- `processDefine.md` 只作为 `convert_process_to_ai_md.py` 的会话内临时视图使用，不落盘、不提交
- 流程结构修改一律优先用 `process_edit.py`；schema 修改一律优先用 `schema-*` / `regenerate-java`
- 不要假设节点 ID、`scriptId`、Mapper 方法签名、返回类型、请求/响应字段访问方式
- 新增流程逻辑时，必须先明确“要用哪些节点”以及每个节点承担的职责；不能一边猜节点一边直接改拓扑
- 写脚本前必须打开真实生成类，确认字段访问方式
- 不要注入不需要的类、节点结果或 `RequestModel` / `ResponseModel`；import 和字段声明都按实际使用最小化
- 默认不要直接写 `obj.field`；优先使用 `getXxx()` / `setXxx()`，只有真实类明确没有 getter/setter 时才按真实定义访问
- 第三方依赖包、外部库类型、import 来源不明确时，必须先用 `java-dependency-inspector` 技能排查
- `@YqnResource("NodeId")` 只能注入已声明的上游业务节点，类型必须精确匹配
- 处理 `model` / `serviceTask` / `childProcess` / `es` 等节点时，优先走本文件里的权威元数据路径，不要先猜
- DSL 节点默认按 DSL 处理，不要擅自改成 Java 模式
- 每完成一个关键子步骤就立即校验，不要堆很多改动后再统一排错

## 常用入口

- 只给流程 id：优先使用  
  `"$(command -v python3 || command -v python)" <repo_root>/.cursor/scripts/find_flow_dir_by_process_id.py "$PROCESS_ID" "<repo_root>"`
- 只给业务名：先搜 `composer/api/` 与 `composer/process/` 的目录名，再搜 `processDefine.json` 内容
- 只给脚本 id：优先在 `composer/api/**/script/Script_<id>.java` 与 `composer/process/**/script/Script_<id>.java` 下搜
- 详细命令、批量编辑、节点参数、schema 变更、脚本模板：全部去看本文件后续章节

## 验收要求

完成低代码流程改动后，至少完成以下闭环：

1. 流程结构校验
2. 必要的流程临时视图刷新
3. 对本次修改的 `req/resp/script` 做定向编译

必须记住：`validate` 通过不等于代码可交付。

## 输出要求

最终回复保持简洁，至少说明：

- 改了哪些文件
- 流程结构 / schema / 脚本分别做了什么
- 执行了哪些校验
- 是否还有阻塞点或剩余风险

---

## 核心工作流（强制顺序）

**强规则**：除非用户明确要求，否则 `convert_process_to_ai_md.py` 的输出只作为会话内临时视图使用。默认通过 stdout / 管道消费，不要把 `processDefine.md` 落盘到流程目录，也不要提交到仓库。

### 根据流程 id 快速定位目录

如果用户只给了 `process.id`，优先用下面这个精确方法直接打印对应流程目录：

```bash
PROCESS_ID=2676743259671040
"$(command -v python3 || command -v python)" <repo_root>/.cursor/scripts/find_flow_dir_by_process_id.py "$PROCESS_ID" "<repo_root>"
```

如果只想先做粗搜，再人工确认，可用：

```bash
PROCESS_ID=2676743259671040
rg -l "\"id\"\\s*:\\s*\"?$PROCESS_ID\"?" <repo_root> --glob 'processDefine.json'
```

### 主流程

1. **定位并读取当前流程**

   ```bash
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> list
   "$(command -v python3 || command -v python)" <skill_root>/scripts/convert_process_to_ai_md.py <repo_root>/.../api/<api_dir>
   ```

   - `list` 用来看当前节点 / 边 / 真实节点 id。
   - 临时视图用来看拓扑、节点元数据和脚本清单。

2. **如需从零建契约，先执行 `init-contract`，再重新读取流程**

   ```bash
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> init-contract ...
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> list
   ```

   - `init-contract` 会重建 `startEvent` / `endEvent` 节点 id。
   - 后续所有 `--after` / `--before` / `--between` 都必须基于重新读取后的节点 id。
   - 若平台已预分配 API id，请显式传入 `--process-id` 与 `--package-name`。

3. **按任务类型修改流程或 schema**

   ```bash
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> add-node ...
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> apply-flow ...
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> schema-add-field ...
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> validate --skip-script-files
   "$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> beautify-layout
   ```

   - 凡是通过 `process_edit.py` 改过 `processDefine.json`，都要立即执行一次 `validate`。
   - 当前阶段若尚未生成 `script/Script_<id>.java`，可临时加 `--skip-script-files`；正式交付前必须去掉。
   - 如果本次修改涉及拓扑变化，且出现节点顺序混乱、连线反向折返、线条穿过节点等情况，执行一次 `beautify-layout` 统一整理节点坐标与边的 `diagram`。
   - 只有当 `describe-method` / `describe-integrate` / `list-mappers` 这类权威路径拿不到信息时，再补充源码搜索或依赖排查。

4. **刷新临时视图并补脚本**

   ```bash
   "$(command -v python3 || command -v python)" <skill_root>/scripts/convert_process_to_ai_md.py <repo_root>/.../api/<api_dir>
   ```

   - 以临时视图里的“待实现脚本清单”为准，逐条补 `script/Script_<id>.java`。

5. **按“最终验收”闭环交付**

   - 必须同时完成流程层校验、临时视图复核、定向 `javac`。

### 按任务类型套用主流程

- **只补脚本**：执行主流程的 1 → 4 → 5。
- **改流程拓扑**：执行主流程的 1 → 3 → 4 → 5。
- **改 schema**：执行主流程的 1 → 3（`schema-*` / `regenerate-java`）→ 4 → 5。
- **从零新建一套契约**：执行主流程的 2 → 3 → 4 → 5。

---

### 阶段 1 — 读取流程并生成临时视图

`processDefine.json` 面向执行引擎，结构并不适合直接用于脚本编写；节点信息分散在 `nodes` / `lines` / `executePlan` / `methodObj` / `inputScriptIds` 等字段中。**不建议直接基于原始 JSON 编写代码**。

建议先执行以下脚本生成临时视图：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/convert_process_to_ai_md.py \
    <repo_root>/.../api/<api_dir>
```

输出视图的关键章节：

| 章节 | 用途 |
|---|---|
| 1. 接口概览 | API id、节点数、待实现脚本数 |
| 2. 执行拓扑 | mermaid 流程图 + 拓扑顺序的业务节点列表（边带 next/end/try/catch/是/否 等标签） |
| 3. Model / 通用查询 节点元数据 | mapper、方法、参数、返回类型 |
| 4. **待实现脚本清单**（最重要） | 每条脚本的 `id` / 角色 / 返回类型 / 可注入的上游业务节点 / 业务提示 |
| 5. 编码约定 | 包名、接口、通用注入、方法签名 |
| 6. 请求/响应模型摘要 | RequestModel / ResponseModel 字段树 |

### 阶段 2 — 按“脚本清单”逐条编写代码

对于清单中的每一条 `### Script_<id>  —  <role>  —  ...`，均应依据下文的“脚本模板 + 角色规范”生成对应的 `script/Script_<id>.java`。

### 阶段 3 — 自检

完成脚本编写后，应逐项确认：
- [ ] 每个 `Script_<id>.java` 都已生成
- [ ] 类名 = 文件名 = id
- [ ] `run()` 返回类型与第 4 节"返回类型"完全一致
- [ ] 上游业务节点都用 `@YqnResource("NodeId")` 注入了
- [ ] 不要在节点没列出的地方乱注入未声明的依赖，也不要保留没用到的 import / `@YqnResource` / `@Autowired`
- [ ] 已打开真实生成类或依赖类，优先确认并使用 getter/setter；不要直接写 `obj.field`，除非真实类明确没有 `get/set`
- [ ] 编译与交付闭环按后文“最终验收”执行，而不是只跑 `validate`

### 阶段 4 — 执行 `validate` 校验

**凡是通过 `process_edit.py` 修改过 `processDefine.json`（`add-node` / `connect` / `apply-flow` / `remove-node` / ……），后续步骤必须立即执行 `validate`。**

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> validate
```

若当前阶段尚未生成 `script/Script_<id>.java`，可临时加 `--skip-script-files` 仅校验流程结构；正式交付时仍以后文“最终验收”为准。

---

## 脚本模板（统一）

```java
package com.yqn.framework.composer.api.<api_dir>.script;

import com.yqn.framework.composer.engine.context.Context;
import com.yqn.framework.composer.language.annotation.IScript;
import com.yqn.framework.composer.language.annotation.YqnResource;
import com.yqn.framework.composer.api.<api_dir>.req.*;
import com.yqn.framework.composer.api.<api_dir>.resp.*;

public class Script_<id> implements IScript {

    @YqnResource private Context context;
    @YqnResource private RequestModel requestModel;     // 仅在脚本里实际使用时才注入
    // 仅 assembleTask.logic 才需要：
    // @YqnResource private ResponseModel responseModel; // 且仅在脚本里实际使用时才注入

    // 上游业务节点结果（从第 4 节"可注入的业务节点"里抄）：
    @YqnResource("Model_3OS")
    private java.util.List<com.yqn.framework.composer.domain.InboundOrder> inboundOrderList;

    // Spring Bean（按需）：
    // @Autowired private XxxService xxxService;

    @Override
    public <返回类型> run() {
        // 业务逻辑
    }
}
```

**注意：`RequestModel` / `ResponseModel` 只是占位写法。**

- 实际项目里经常会通过 schema 生成具体类名，例如 `CursorDetailRequest` / `CursorDetailResponse`。
- 这些生成类**不保证**有 Lombok / getter / setter；有些工程是 public field 风格。
- 所以写脚本前，**先打开生成类本身**，确认字段访问方式；默认优先写 `getXxx()` / `setXxx()`，不要直接写 `obj.field`。
- 同理，外部依赖 DTO / VO / MQ 模型 / 三方包类型也必须先看真实类定义；只要类提供 getter/setter，就统一按 getter/setter 写，只有真实类明确没有 `get/set` 时才按点属性访问。

**强制规则**：

- 类名 == 文件名 == 节点上声明的 scriptId（带 `Script_` 前缀）
- 实现 `IScript` 接口
- 返回类型严格按第 4 节中给出的 **返回类型** 写
- `msg.payload` 是特例：若节点已有 `modelName` / `modelId`，必须先解析对应 MQ 模型的 `classPath`，`run()` 返回该具体类，**不要写 `Object`**
- 任何 `@YqnResource("NodeId")` 注入的字段类型，要与第 4 节"可注入的业务节点"里给出的 `→ <类型>` 完全一致
- 只保留脚本实际用到的 import、`@YqnResource`、`@Autowired` 和局部变量；不要为了“模板完整”注入未使用类

---

## 脚本角色 → 实现要点速查

| 角色 (`role`) | 出现在节点 | `run()` 返回 | 实现要点 |
|---|---|---|---|
| `model.input` | model | 对应 mapper 方法的某个入参类型 | 通常是 `XxxExample` 或 `Long`/`String`，根据上游数据组装 |
| `model.execute` | model | `Boolean` | 返回 false 则跳过该 model 节点（常用于"上游列表为空就不查"） |
| `generalDataQueryService.input` / `.execute` | generalDataQueryService | 同 model | 同 model |
| `assembleTask.logic` | assembleTask | `Object`（一般填充 `responseModel` 后 `return null`） | 业务组装/最终响应填充。**唯一需要注入 `ResponseModel` 的角色** |
| `serviceTask.input` | serviceTask | `dependencyReqClassName` | 构造对外 RPC/HTTP 请求 |
| `serviceTask.execute` | serviceTask | `Boolean` | 控制是否调用 |
| `serviceTask.assert` | serviceTask | `Boolean` | 校验响应 |
| `es.input` (queryBuilder) | es | `QueryBuilder` | 构造 ES 查询条件 |
| `es.input` (pageParam) | es | `PageParam` | 构造分页/排序 |
| `es.execute` | es | `Boolean` | 控制是否查询 |
| `childProcess.input` | childProcess | 子流程的 `requestType` | 构造子流程入参 |
| `childProcess.execute` | childProcess | `Boolean` | 控制是否调用子流程 |
| `fileService.input` | fileService | `List<String>` 或 `List<Long>` | 构造文件服务入参，元素为文件 ID / Key |
| `msg.payload` | msg | `msg.modelName` 对应的 MQ DTO（优先用真实 `classPath`） | 构造要发到指定 topic 的消息；**不要默认写 `Object`** |
| `validTask.check` | validTask | `Object` | 校验数据，**不通过就抛业务异常** |
| `lock.keys` / `unlock.keys` | lock / unlock | 含 `lockKeys: List<String>` 字段的对象 | 构造分布式锁的 key 列表 |
| `parallelGatewayV2.router` | parallelGatewayV2 | `List<Boolean>` 或 `List<Integer/String>` | 决定哪些并行分支启用 |
| `exclusiveGatewayV2.router` | exclusiveGatewayV2 | `Boolean` / `Integer` / `String` | 单选分支，对应 `choiceValueDef` 中的某个 value |

---

## 节点类型参考

每种节点的字段定义、脚本机制、真实示例都在 `references/nodes/<type>.md` 中。拿不准某个节点字段含义时，**按 `node.type` 去查对应文件**。

推荐节点速查表（25 种）：

| 节点类型 | 节点介绍 | 适用场景 |
|---|---|---|
| `assembleTask` | 自定义 Java 逻辑节点，负责数据组装、复杂计算、补充上下文或填充响应。 | 需要写非 SQL / 非 RPC 的业务逻辑，或在末尾组装 `responseModel`。 |
| `break` | 循环控制节点，提前结束当前 `loop`。 | 循环中一旦满足终止条件就退出后续迭代。 |
| `catchEnded` | `try-catch-finally` 结构的结束节点。 | 异常处理分支执行完后回到主流程。 |
| `catchStarted` | `try-catch-finally` 结构的开始节点，按 `try` / `catch` / `finally` 分支流转。 | 某段流程需要显式异常捕获、兜底或清理动作。 |
| `childProcess` | 调用另一个已存在的子流程，复用一整段编排逻辑。 | 业务逻辑已经沉淀为子流程，或当前流程过长需要拆分。 |
| `complexGateway` | 并行分支的聚合网关，等待多个分支执行完成后继续。 | `parallelGatewayV2` 分叉后需要汇聚。 |
| `continue` | 循环控制节点，跳过本轮剩余逻辑并进入下一轮。 | 循环中需要过滤当前元素、直接处理下一项。 |
| `dslAssembleTask` | 基于 DSL 的历史组装节点，不走 Java 脚本。 | 仅维护遗留 DSL 流程时使用；新需求通常不推荐。 |
| `endEvent` | 流程结束节点，表示当前执行路径终止。 | 当前分支或整条流程执行完成。 |
| `es` | Elasticsearch 查询节点，调用 ES Repository 并由脚本构造 `QueryBuilder` / `PageParam`。 | 查询索引、搜索列表、分页筛选、按 ES 文档检索。 |
| `exclusiveGatewayV2` | 单路分支网关，依据脚本返回值只选择一条后续路径。 | `if/else`、`switch`、是否继续执行某条链路。 |
| `fileService` | 文件服务节点，通常按文件 ID / Key 批量获取文件信息。 | 需要把业务对象中的文件标识转换成 URL、元数据或文件详情。 |
| `generalDataQueryService` | 通用数据查询节点，抽象层级比 `model` 更高。 | 使用平台提供的标准化查询能力，而不是直接调用 MyBatis Mapper。 |
| `lock` | 分布式锁节点，为关键资源加锁。 | 防重、并发互斥、避免同一单据/库存被重复处理。 |
| `loop` | 循环节点，支持 `foreach` / `fori`。 | 需要逐项处理列表、按次数重复执行一段子流程。 |
| `model` | MyBatis Mapper 节点，执行数据库查询、插入、更新等操作。 | 单表/多表 DAO 查询、`Example` 查询、批量写库、条件执行 SQL。 |
| `msg` | MQ 消息发送节点，脚本负责构造消息体。 | 发送异步事件、状态变更通知、事务提交后的消息投递。 |
| `parallelGatewayV2` | 并行分叉网关，可无条件并行，也可用脚本决定激活哪些分支。 | 并行查询、多路处理、按条件同时触发多个后续节点。 |
| `serviceTask` | HTTP / RPC 调用节点，负责对接外部或内部服务。 | 需要调用其他系统 API、内部服务接口、集成平台能力。 |
| `startEvent` | 流程开始节点，与 `process` 元数据共同定义流程入口。 | 每个流程的起点；新建契约时的默认入口。 |
| `textAnnotation` | 纯注释节点，不参与执行。 | 在流程图上补充业务说明、限制条件、设计备注。 |
| `transactionBegin` | 显式开启事务。 | 一段连续写库操作需要放在同一事务中。 |
| `transactionCommit` | 显式提交事务。 | 事务段落结束，需要在后续动作前先落库提交。 |
| `unlock` | 分布式解锁节点，释放 `lock` 获得的资源锁。 | 临界区执行完后尽早释放锁，提高并发能力。 |
| `validTask` | 数据校验节点，通常在不满足条件时直接抛业务异常。 | 参数校验、前置条件校验、业务状态检查。 |

无脚本的纯结构节点（不需要生成代码，但要懂它们如何影响流程）：
- 事件：`startEvent` `endEvent`
- 事务：`transactionBegin` `transactionCommit`
- 异常：`catchStarted` `catchEnded`（`catchStarted` 出边的 `choiceValue` 是 `try`/`catch`/`finally`）
- 循环：`loop`（出边的 `choiceValue` 是 `next`/`end`，循环体内的节点会被多次执行）
- 控制：`break` `continue`
- 网关：`complexGateway`（汇聚并同步等待）
- 注释：`textAnnotation`

DSL 节点（**本 skill 范围外**，不生成 Java）：
- `dslAssembleTask` 完全 DSL
- `serviceTask` / `childProcess` / `fileService` / `lock` / `unlock` 当 `parameterBulidType="dsl"` 时，其 `inputScriptId` 是 JSON DSL 而非 Java，由转换脚本自动跳过

---

## 通用规约

- **包名**：`com.yqn.framework.composer.api.<api_dir>.script`
- **实现接口**：`com.yqn.framework.composer.language.annotation.IScript`
- **平台字段名**：`parameterBulidType`、`parameterBulidTypes`、`dslBulidData` 是平台 JSON 中的历史真实拼写，文档和脚本均按原字段读写，不改成 `Build`。
- **可注入的系统对象**：
  ```java
  @YqnResource private Context context;            // 全局上下文
  @YqnResource private RequestModel requestModel;  // 当前 API 的入参类（来自 req/）
  @YqnResource private ResponseModel responseModel;// 仅 assembleTask.logic 需要
  ```
- **前置节点结果**：`@YqnResource("NodeId") private <ReturnType> field;`
  注入的类型必须与第 4 节里列出的类型一致；不在该列表里的节点 ID **不得**注入。
- **Spring Bean**：`@Autowired` / `@Resource` 正常用
- **方法签名**：`public <返回类型> run()`，返回类型严格匹配清单
- **DAO 自定义 SQL**：项目内有 `CustomSqlExecutor` 工具类可直接执行原生 SQL，注入即可使用

---

## 最终验收（唯一验收口径，必须同时过 3 层）

### 1) 流程层

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> validate
```

要求：
- 节点/边无悬空
- `scriptId` 与文件一致
- `process.id` / `packageName` / `requestClassName` / `responseClassName` 无占位符

### 2) 文档层

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/convert_process_to_ai_md.py \
    <repo_root>/.../api/<api_dir>
```

要求：
- 脚本清单完整可读
- 角色、返回类型、可注入节点与预期一致

### 3) 代码层

优先只编译**本次新增/修改**的 `req/*.java`、`resp/*.java`、`script/Script_<id>.java`，不要把整个大模块一次性拉进来。

要求：
- `requestModel` / `responseModel` 的访问方式与生成类一致
- 所有注入类型、返回类型、泛型、import 都能过编译
- 如果全量 `mvn compile` 被项目里其他历史问题阻塞，至少要补一次**定向 `javac`**

---

## 常见问题与处理方式

### 1) `process_edit: error: unrecognized arguments: --offline`

原因：全局参数被放置在 `<workdir>` 之后。

推荐写法：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py --offline <repo_root> describe-method --mapper ...
```

不推荐写法：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> describe-method --offline --mapper ...
```

**规则：所有全局参数（`--offline` / `--cookie` / `--app-id` / `--dry-run`）均应写在 `<workdir>` 之前。**

### 2) `Node not found: Xxx`

常见原因：
- `init-contract` 之后沿用了旧的 Start/End 节点 id
- 上一个 `add-node` 实际失败了，但还在继续引用它

处理方式：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/<api_dir> list
```

重新获取当前节点 id 后，再继续执行后续 `--after` / `--between` 操作。

### 3) `describe-method` / `list-mappers` 拿不到 Mapper

建议按以下顺序排查：

1. 先确认全局参数位置没写错；
2. 再看是否已有本地缓存；
3. 有 cookie 时优先 `refresh-index`；
4. 无 cookie 且必须继续时，再做源码兜底；
5. 离线启发式结果仅适用于临时草拟阶段，不应直接视为权威元数据。

### 4) `validate` 过了，但脚本还是编译不过

这通常说明问题在 Java 代码而不在流程图结构，常见于：
- 误把 public field 当成 getter/setter
- 导错依赖类
- 泛型 / 返回类型不匹配
- `@YqnResource` 注入类型与清单不一致

处理方式：先用 `java-dependency-inspector` 技能确认第三方依赖包和 import 来源，再对本次改动文件执行定向 `javac`，依据报错逐项修正。`validate` 通过仅表示流程结构合法，并不等同于代码已满足交付条件。

---

## 文件索引

```
<skill_root>/
├── SKILL.md                              ← 本文件
├── scripts/
│   ├── convert_process_to_ai_md.py       ← processDefine.json → 可读 md 视图（只读、默认不落盘）
│   └── process_edit.py                   ← 编辑 processDefine.json 的 CLI（见附录 A）
└── references/
    └── nodes/
        ├── model.md
        ├── assembleTask.md
        ├── serviceTask.md
        ├── ... （共 25 个节点类型文档）
        └── validTask.md
```

---

## 附录 A：编辑 processDefine.json

### 何时用

- 用户说"在 X 节点后面加一个查询 Y 表的 Model 节点"
- 用户说"在 A 和 B 之间插一个校验"
- 用户说"把 Model_xxx 换成 serviceTask 调远程接口"
- 用户说"去掉 Model_xxx 这个节点但保持流程通顺"

**不建议直接通过字符串替换方式修改 `processDefine.json`**。该文件包含十余处需要同步维护的字段（`id==code`、`classFullName==entityCode`、`parameters/parameterBulidTypes/inputScriptIds` 三处联动、`diagram` 坐标、`Flow_xxx` 边记录、16 位雪花 `scriptId`）；任一字段遗漏均可能导致运行时报错。

### 工具：`process_edit.py`

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py [--cookie ...] [--app-id ...] [--offline] <workdir> <subcommand> [opts...]
```

**子命令一览**

| 子命令 | 作用 |
|---|---|
| `list` | 打印所有节点、边，并输出 mermaid 预览，适用于初步确认当前流程状态 |
| `add-node` | 新增节点（可同时指定在哪个位置插入，见下文"位置语义"） |
| `remove-node` | 删除节点，**默认**把所有前驱 × 后继笛卡尔连接，保证流程不断 |
| `rename-node` | 改节点 ID，同步 `lines` 与 Java 源里的 `@YqnResource("oldId")` |
| `connect` | 加一条边 `A → B`（若源节点是网关会校验 `--choice-value` 合法性） |
| `disconnect` | 单独删一条边 `A → B` |
| `set` | 修改已有节点的字段（`key=value`，可多次） |
| `set-msg` | 专门编辑 `msg` 节点，支持按 `msg-model-name` 在线补 `modelId` 并校验字段 |
| `validate` | 静态自检：孤立节点、悬空边、网关未配对、scriptId 悬空、`Script_xxx.java` 缺失、重复 ID 等 |
| `login` | Playwright 自动登录 ops，落盘 cookie 到 `~/.cache/yqn-composer/cookie.txt` |
| `refresh-index` | 从运维平台 API 重新拉取 Mapper/方法索引到本地缓存 |
| `list-mappers` | 按关键字搜可用的 Mapper 全限定名（走缓存） |
| `list-methods` | 列出某个 Mapper 的所有方法（带参数、返回类型、methodType） |
| `list-child-processes` | 从 `/process/list` 搜可用子流程 |
| `find-api` | 从 `/api/apiList` 按 URL/关键字反查接口，**把低代码网关 URL 解析成 `process.id`**（需 cookie） |
| `list-msg-models` | 从 `/mq/model/list` 搜可用 MQ 模型 |
| `describe-integrate` | 预览一个 serviceTask 会生成的 `methodObj`（不落盘） |
| `describe-method` | 预览一个 model 节点会得到的 `objectId/methodType/returnType/parameters/entityCode`（不落盘） |
| `describe-child-process` | 预览一个 childProcess 会得到的 `processId/requestType/responseType`（不落盘） |
| `describe-msg-model` | 预览一个 `msg` 节点会用到的 `modelId/modelName/classPath/connection/exchange/routingKey`（不落盘） |
| `init-contract` | **从零建契约**：一条命令生成完整 `api_<id>/` 目录、req/resp 字段与 Java POJO |
| `apply-flow` | 从一个 **JSON/YAML** 文件的 `nodes` 数组**按顺序批量 `add-node`**（线性接龙，见下文） |
| `schema-list` | 树形打印 `req.json` / `resp.json` 的字段结构 |
| `schema-add-field` | 加一个请求 / 响应字段（顶层或指定子类）+ 自动重生 `.java` |
| `schema-set-field` | 改字段的 description / type / required |
| `schema-remove-field` | 删一个字段 + 自动重生 `.java` |
| `regenerate-java` | 从 schema 重建所有 `.java` 与 `_jdefine.json`（幂等，字节级一致） |

**全局开关**

| 参数 | 作用 |
|---|---|
| `--cookie COOKIE` | 覆盖 env/文件中的 cookie（Mapper / 子流程 / MQ 模型查询用） |
| `--app-id APPID` | Mapper 索引的目标业务 appId；通常传目标模块 `application.properties` 里的 `app.id`|
| `--offline` | 全程不走网络，强制启发式兜底 |
| `--dry-run` | 所有写操作只打印 unified diff 到 stderr，不改任何磁盘文件（processDefine.json / Java / cookie 都一律不落盘） |

### 在线元数据索引（重要）

以下四类节点的**服务端权威字段**无法依靠本地信息可靠推断，应通过在线方式获取：

#### 1. `model` / `generalDataQueryService`（需要 cookie）

- `objectId`（Mapper 在 ops 平台的注册 ID）
- `methodType`（`customMethodType`）
- `returnType`（准确泛型）
- `parameters`（方法签名）
- `executePlan.entityCode`（实体短名）

对应接口如下（**需要 cookie**）：
- `POST https://gw-ops.iyunquna.com/api/42080/obj/mapper/list`
- `POST https://gw-ops.iyunquna.com/api/42080/obj/method/list`

**`objectId` 获取规则（强调）**：

1. 先确认 `--app-id` 指向目标业务模块 `application.properties` 里的 `app.id`。
2. 先执行 `login` + `refresh-index`，把目标应用的 Mapper 索引拉到本地缓存。
3. 用 `list-mappers --grep <关键字>` 找到准确的 Mapper 全限定名。
4. 用 `list-methods --mapper ...` 或 `describe-method --mapper ... --method ...` 确认目标方法；**`describe-method` 输出里的 `objectId` 才是权威值**。
5. `add-node --type model` / `generalDataQueryService` 时优先让工具自动填充 `objectId`；只有在你已经拿到权威值时，才手工传 `--object-id`。

**不要这样做**：

- 不要凭 Mapper 类名或方法名“猜” `objectId`
- 不要直接抄别的流程、别的环境、别的应用里的 `objectId`
- 不要在离线启发式结果里默认认为 `objectId` 已经正确补齐

#### 2. `serviceTask`（无需 cookie）

完整 `methodObj`（`id` / `appId` / `appName` / `applicationCode` / `name` / `path` / `dependencyReqClassName` / `dependencyRespClassName` / `groupId` / `artifactId`）可一次性从集成 API 平台获取：

- `POST https://gw-ops.iyunquna.com/api/42070/yqn_integrate/bg/integrate_api/v2/get_by_appid_name`（公开接口，不需要 cookie）

#### 3. `childProcess`（需要 cookie）

- `processId`（子流程雪花 ID）
- `requestType` / `responseType`（**注意**：包路径常是 `com.yqn.framework.composer.process.<code>.req.XxxRequest`，**不是** `api.api_<id>.req.*`，本地推断会猜错）
- `processName` / `categoryName` / `code`

对应接口：`POST https://gw-ops.iyunquna.com/api/42080/process/list`（请求体含 `header` + `model` 信封，**需要 cookie**）

#### 4. `msg`（需要 cookie）

- `modelId`
- `modelName`

对应接口：`POST https://gw-ops.iyunquna.com/api/42080/mq/model/list`（请求体含 `header` + `model` 信封，**需要 cookie**）

规则：

1. 新增 `msg` 节点时，不要手填猜测的 `modelId`。
2. 已知 MQ 模型名称时，优先用 `--msg-model-name`，让工具在线补齐 `modelId`。
3. 若模型记录里已有 `connection` / `exchange` / `routingKey`，`add-node --type msg` / `set-msg` 会优先自动回填；在线查不到时再手工传这 3 个字段。
4. MQ 模型所属应用不是当前全局 `--app-id` 时，再额外传 `--msg-app-id`。
5. 只有你已经拿到权威值时，才手工传 `--msg-model-id`。

---

#### 登录获取 cookie（默认手动登录）

工具内置 `login` 子命令。**默认手动模式**：弹出一个真实（headed）浏览器打开 passport 登录页，用户在窗口里自己登录（账号 / 密码 / 二次验证），脚本轮询到页面跳转回 `ops.iyunquna.com` 后**自动抓取 cookie 并落盘**。底层依赖 `playwright-cli`；若本地尚未安装，会通过 `npx` 自动拉取。

```bash
# 默认：弹出登录页让用户手动登录，登录成功后自动抓 cookie
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> login
```

可选的无人值守自动登录（同时给出账号密码时启用）：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> login \
    --account <你的工号> --password '<你的密码>'
# 或走环境变量 YQN_COMPOSER_USER / YQN_COMPOSER_PASSWORD
# 强制手动（即使带了凭据）：加 --manual
```

输出：

```
[*] 即将弹出浏览器登录页，请在窗口中手动登录……
[playwright_login] 已弹出登录页：请在浏览器窗口中完成登录（账号/密码/二次验证）。
[*] cookie (1164 bytes) saved to /Users/you/.cache/yqn-composer/cookie.txt
    future process_edit.py invocations will pick it up automatically.
```

**cookie 读取优先级**：`CLI --cookie` > 环境变量 `YQN_COMPOSER_COOKIE` > `~/.cache/yqn-composer/cookie.txt`（文件权限 0600）。完成一次登录后，后续命令通常**无需额外设置环境变量**。

**cookie 失效**（通常为数天至数周）：重新执行一次 `login` 即可覆盖旧 cookie。

**依赖**：`login` 需要 `npx`（`node` ≥ 18）；首次运行会从 npm 拉取 `@playwright/cli`，耗时 ~30s。

**获取 cookie 的规则**：

- 当需要在线查询 `model` / `generalDataQueryService` / `childProcess` / `msg` / `find-api` 等元数据，而当前环境拿不到可用 cookie 时，**直接执行 `login`**，弹出登录页让用户自行登录即可，**无需**用 `AskQuestion` 索取账号密码。
- 仅当用户明确要求无人值守自动登录时，才向其索取账号密码并走 `--account/--password`。

**手动获取 cookie 的替代方案**：如暂不使用 Playwright，可通过浏览器 DevTools → Network 手动获取 cookie，再执行 `export YQN_COMPOSER_COOKIE='...'`。

#### 预热 Mapper 索引

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> refresh-index
# 输出: [*] refreshed index: 1243 mappers, 15672 methods total (cached at ...)
```

后续所有 `add-node --type model/generalDataQueryService` 操作都会自动使用真实值填充 `objectId` / `methodType` / `returnType`。缓存可长期复用。

**离线或无 cookie 时**：工具会打印警告，并切换到启发式兜底逻辑（仅识别 `selectByPrimaryKey` / `selectByExample` / `selectOneByExample`，且**不会填充 `objectId`**，运行时较易出错）。因此，**建议在正式使用前先执行 `login` + `refresh-index`**。

---

#### serviceTask 用法

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx add-node \
    --type serviceTask \
    --integrate-app-id 40081 \
    --integrate-api-name "仓库详情" \
    --input-script --execute-script \
    --after Model_3OS
```

工具会打印解析结果：

```
[+] Added node: ServiceTask_XXX (type=serviceTask)
    integrate_api resolved -> appId=40081, service='yqn-wms', path='/api/call/yqn_wms/bg/warehouse/v2/detail'
    allocated scriptIds -> executeScriptId=..., inputScriptId=...
```

常见 appId：`40081 = yqn-wms`、`40099 = yqn-wcs-ops`。如存在疑问，建议先通过接口确认。

如同时传入 `--app-name` / `--path` / `--dep-req-class` / `--dep-resp-class`，则会**覆盖**在线获取到的对应字段，适用于临时修正场景。

#### childProcess 用法

```bash
# 1. 先搜索可用子流程
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> list-child-processes \
    --child-host-app-id 42070 --grep "订单" --limit 10
# 输出:
#   processId              processName              code                     category
#   5287520050040320       订单创建子流程              create_order_subprocess  订单管理
#   ...

# 2. 按精确名称或 code 插入节点
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx add-node \
    --type childProcess \
    --child-host-app-id 42070 \
    --child-process-name "订单创建子流程" \
    --execute-script \
    --after Model_xxx
# 输出:
#   [+] Added node: ChildProcess_XXX (type=childProcess)
#       child process resolved -> processId=5287520050040320, name='订单创建子流程'
#       allocated scriptIds -> executeScriptId=..., inputScriptId=...
```

生成节点的 `requestType` / `responseType` 直接来自服务端（绝对权威，不走启发式猜测）。

#### find-api 用法（低代码网关 URL → process.id）

只知道一个低代码网关 URL（含 `/api/call/`），想找到它对应的本地流程时，先用 `find-api` 把 URL 解析成 `process.id`，再按 id 定位流程目录。**需要 cookie**（先 `login`）。

```bash
# 1) 拿 cookie：默认手动登录——弹出浏览器登录页，用户自己登录后自动抓 cookie 落盘
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> login

# 2) URL -> process.id；--api-app-id 取 URL 里的 /api/<appId>/
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> find-api \
    --api-app-id 42070 \
    --url "/api/call/cursor_detail_v1"
# 输出: process.id=4274107720743424 / name / path

# 只想按关键字浏览接口列表
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> find-api --api-app-id 42070 --grep cursor_detail
```

底层 POST `https://gw-ops.iyunquna.com/api/42080/api/apiList`（`model.appId` + `model.keyword`，需 cookie）。拿到 `process.id` 后用 `find_flow_dir_by_process_id.py` 或 `rg '"id": <pid>' --glob processDefine.json` 定位流程目录。

**缓存位置统一**：`~/.cache/yqn-composer/mapper_index_<app_id>.json`（mapper / integrate_api / child_processes / apis 共用）。

**查看 ops 注册表**

```bash
# 找和 AsnOrder 相关的 Mapper
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> list-mappers --grep AsnOrder

# 看某个 Mapper 有哪些方法可用
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> list-methods \
    --mapper com.yqn.framework.composer.dao.AsnOrderMapper
# 输出:
#   selectByPrimaryKey(id: Long) -> AsnOrder  [methodType=4, entity=AsnOrder]
#   selectByExample(example: AsnOrderExample) -> List<AsnOrder>  [methodType=6, entity=AsnOrder]
#   ...
```

### 位置语义（`add-node` 的 `--after / --before / --between` 三选一）

| 选项 | 原图 | 结果 |
|---|---|---|
| `--after A` | `A → X1`、`A → X2` | `A → NEW`，`NEW → X1`、`NEW → X2`（A 的所有出边都被 NEW 接管） |
| `--before B` | `Y1 → B`、`Y2 → B` | `Y1 → NEW`、`Y2 → NEW`，`NEW → B` |
| `--between A B` | `A → B` | `A → NEW`，`NEW → B`（要求边必须存在） |
| 都不传 | — | 创建孤立节点，后续用 `connect` 连接 |

**坐标自动避让**：新节点如果和已有节点的 bounding box 重叠（常见于对已有后继的那个锚点再加 `--after`，或 endEvent 被流程顶穿），工具会自动把冲突节点及其**下方所有节点**下移 `140px`，并重算所有受影响边的 `diagram`。这一步不需要用户介入。

### 不要“假定”节点 ID：多次 `add-node` 的使用方式

- **禁止**在一段未执行的 shell / 多行脚本里，假设上一行打印的 `Model_xxx` 再被下一行使用（除非你拷贝的是**已落盘** JSON 里真实存在的 id）。
- **推荐做法**：每执行一条 `add-node`，读取终端输出的新 id（或立即执行 `list`），再作为下一条的 `--after` / `--between` 锚点。
- 需要一次插入整条线时，优先用下面的 **`apply-flow`**，避免链式命令抄错 id。

### 批量：`apply-flow`（线性流程一次插入多节点）

准备一个文件（`.json` 或 `.yaml`，YAML 需安装 `PyYAML`），顶层包含 **`nodes` 数组**。数组中每个对象与 `add-node` 的 **argparse `dest` 同名**（蛇形命名），例如 `execute_script`、`integrate_app_id`、`mapper`、`method`、`param`（可数组）等。

**自动接线规则**（可被单步覆盖）：

- 第一个未写 `after` / `before` / `between` 的节点：默认 **`between [startEvent, endEvent]`**（要求当前图中存在这两条之间的直连边，适合 `init-contract` 刚生成的骨架）。
- 后续节点：默认 **`--after` 上一新插入的节点**。
- 任一节点若已显式写 `after` / `before` / `between`，则不再自动补位。

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx apply-flow --file flow.json
# 默认在结束后再次执行 validate；如处于草拟阶段，可加 --skip-validate 或 --skip-script-files
```

`flow.json` 最小示例：

```json
{
  "nodes": [
    { "type": "validTask", "name": "参数校验" },
    { "type": "assembleTask", "name": "组装返回" }
  ]
}
```

### 常用操作示例

#### 1. 查看当前流程状态

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py \
    <repo_root>/biz-xxx/.../api/api_2416814859471872 list
```

输出：节点表 + 边表 + mermaid 流程图。

#### 2. 在两个 Model 之间插入新的 Model 节点

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type model --name "查询-asn单明细" \
    --mapper com.yqn.framework.composer.dao.AsnOrderItemMapper \
    --method selectByExample \
    --param example:com.yqn.framework.composer.domain.AsnOrderItemExample \
    --execute-script \
    --between Model_3OS Model_2BF
```

脚本会：
- 自动分配节点 ID（如 `Model_7IX`）
- 分配 `inputScriptIds.example` 和 `executeScriptId` 两个 16 位 scriptId
- 自动推断 `methodType=6`、`returnType=java.util.List<com.yqn.framework.composer.domain.AsnOrderItem>`
- 自动填 `entityCode`（mapper 短名去掉 `Mapper` 后缀 → `AsnOrderItem`）
- 自动补 `code`/`simpleName`/`interfaceCode`/`parameterBulidTypes`
- 把 `Model_3OS → Model_2BF` 这条边改成 `Model_3OS → NEW → Model_2BF`
- 算出合理的 diagram 坐标

输出中会打印新分配的 scriptId，随后可在 `script/` 目录生成对应的 `Script_<id>.java`（对应本 skill 的“阶段 2”）。

#### 3. 在指定节点后追加节点

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type assembleTask --name "统一响应包装" \
    --after Model_6NP
```

#### 4. 新增 serviceTask 调用骨架，并手动连接

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type serviceTask --name "调用风控" \
    --app-name "risk-service" \
    --path "/api/risk/check" \
    --dep-req-class "com.foo.RiskCheckRequest" \
    --dep-resp-class "com.foo.RiskCheckResponse" \
    --input-script --execute-script

"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 connect \
    --from Model_5WH --to ServiceTask_xxx
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 connect \
    --from ServiceTask_xxx --to Model_6NP
```

#### 5. 新增并行网关与聚合网关

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node --type parallelGatewayV2 --name "并行"
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node --type complexGateway --name "聚合"
# 自己 connect 三个分支 + 聚合出口
```

#### 6. 删除节点并自动重连前驱与后继

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 remove-node --id Model_7EK
# preds=[parallelGatewayV2_d2212] x succs=[ComplexGateway_5ee3e] -> 补一条 parallelGatewayV2_d2212 → ComplexGateway_5ee3e
```

想保留悬空边：`--no-reconnect`。

#### 7. 修改节点字段

```bash
# 改名字
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 set \
    --id Model_5WH --set name="查询-asn单(按主键)"

# 改方法 + 同时覆盖 methodType
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 set --id Model_5WH \
    --set methodName=selectByPrimaryKey \
    --set simpleName=selectByPrimaryKey \
    --set interfaceCode=selectByPrimaryKey \
    --set methodType=4

# 传 JSON 字面量（数组/对象/布尔/数字都可）：value 前面加 @
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 set --id Model_6NP \
    --set 'selectedPath=@["properties.checkOrderItems.checked"]'

# 专门改 msg，并按模型名自动回填 modelId / MQ 配置
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 set-msg \
    --id Msg_1 \
    --msg-app-id 42070 \
    --msg-model-name "过会状态通知业务需求"
```

### 节点类型特有参数

| 类型 | 额外必填/常用参数 |
|---|---|
| `model` / `generalDataQueryService` | `--mapper`、`--method`、`--param NAME:TYPE`（可重复）、`--execute-script`、`--show-vo`、`--selected-path`、`--object-id`、`--method-type`、`--return-type` |
| `assembleTask` | 无（自动分配 scriptId），可选 `--script-id` 覆盖 |
| `serviceTask` | `--app-name`、`--path`、`--dep-req-class`、`--dep-resp-class`；可叠加 `--input-script` / `--execute-script` / `--assert-script` |
| `es` | `--repo`（repositoryClassPath）、`--method`；`--param` 不填则默认加 `queryBuilder` + `pageParam` 两个脚本；可叠加 `--execute-script` |
| `validTask` | 无（自动分配 scriptId），可选 `--script-id` 覆盖 |
| `msg` | 已知 MQ 模型时优先传 `--msg-model-name`（可自动回填 `connection` / `exchange` / `routing-key`）；否则手工传这 3 个字段。其余可选：`--enable-after-commit`、`--script-id`、`--msg-model-id`、`--msg-app-id` |
| `lock` / `unlock` | 无必填（自动按 Java 模式生成 `inputScriptId`），脚本需返回含 `lockKeys: List<String>` 的对象 |
| `childProcess` | **必填** `--process-id` `--request-type` `--response-type`；可叠加 `--execute-script` |
| `fileService` | 无必填（自动生成 `inputScriptId`，脚本返回 `List<String>` 或 `List<Long>`，元素为文件 ID / Key），可选 `--method-type` |
| `parallelGatewayV2` / `exclusiveGatewayV2` | `--choice-def '<JSON>'`（默认 是/否）；想让它带路由脚本：`--router-script`（exclusive 默认就带） |
| `complexGateway` / `startEvent` / `endEvent` | 仅 `--name`（事件节点不需要 name），无额外字段 |
| 其他节点类型（`loop` / `break` / `continue` / `transactionBegin` / `transactionCommit` / `catchStarted` / `catchEnded` / `textAnnotation` / `dslAssembleTask` / 旧版网关） | 走最小骨架（id/type/code/diagram/name），剩下字段用 `set` 补齐 |

### 常见节点示例

#### `es`（ES 分页搜索）

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type es --name "ASN单查询" \
    --repo com.yqn.framework.composer.es.repository.AsnOrderListRepository \
    --method searchForPage \
    --execute-script
```

脚本自动生成 `queryBuilder`（QueryBuilder）和 `pageParam`（PageParam）两个 scriptId，配合默认 classpath。想自定义参数可用 `--param id:java.lang.Long`（如 `findById`）。

#### `msg`（发送 MQ 消息）

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type msg --name "ASN创建事件" \
    --connection yqnc_wms \
    --exchange 40081_wms_exchange \
    --routing-key wms.asnOrder.create \
    --msg-app-id 40081 \
    --msg-model-name "ASN创建MQ" \
    --enable-after-commit \
    --after Script_2
```

生成的 scriptId 要返回 MQ 消息体 DTO。若当前环境已有 cookie，工具会用 `--msg-model-name` 去 `/mq/model/list` 自动补齐 `modelId` / `modelName`。
若接口记录里带了 MQ 配置，也会顺手自动回填 `connection` / `exchange` / `routingKey`。
写 `Script_<id>.java` 时，`run()` 返回类型优先使用该 MQ 模型的真实 `classPath` / `className`，不要偷懒写 `Object`。

#### `validTask`（数据校验）

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type validTask --name "参数校验" \
    --before parallelGatewayV2_d2212
```

脚本里校验不过就 `throw ...instanceException()`。

#### `childProcess`（调用子流程）

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type childProcess --name "批次号生成子流程" \
    --process-id 2676743259671040 \
    --request-type com.yqn.framework.composer.api.api_2676743259671040.req.RequestModel \
    --response-type com.yqn.framework.composer.api.api_2676743259671040.resp.ResponseModel \
    --execute-script
```

生成的 `inputScriptId` 脚本需返回 `RequestModel` 实例（`run()` 返回类型就是 `--request-type`）。

#### `lock` / `unlock`（分布式锁）

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node --type lock   --name "加锁" --after StartEvent_xxx
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node --type unlock --name "解锁" --before Event_xxx
```

生成的 `inputScriptId` 脚本需返回一个含 `lockKeys: List<String>` 字段的对象。

> 注：现有真实流程的 lock/unlock 绝大多数是 DSL 模式（`parameterBulidType:"dsl"` + `dslBulidData`），本工具统一生成 **Java 模式**，与本 skill"只写 Java 脚本"的基调保持一致。需要切 DSL 的用 `set` 手动改即可。

#### `fileService`（批量获取文件信息）

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_2416814859471872 add-node \
    --type fileService --name "批量获取文件URL" \
    --method-type 3 \
    --after Model_4II
```

生成的 `inputScriptId` 脚本返回 `List<fileId>`。

### 与“写脚本”流程的衔接

改完流程后，不再单独定义新顺序；直接回到上文“主流程”的第 4、5 步：先刷新临时视图，再按脚本清单补齐 `script/Script_<id>.java`，最后按“最终验收”闭环交付。

### 预览模式：`--dry-run`

任何会改文件的子命令（`add-node` / `apply-flow` / `remove-node` / `rename-node` / `connect` / `disconnect` / `set` / `login` / `init-contract` / `schema-*`）都支持 `--dry-run`：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py --dry-run <repo_root>/.../api/api_xxx rename-node \
    --old-id Model_3OS --new-id Model_InboundOrder
```

输出是 stderr 上的 **unified diff**，可以直接判断改动是否符合预期，而磁盘上一字未改。验证无误后去掉 `--dry-run` 再跑一次落盘。

### 校验命令：`validate`

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx validate
```

调用时机以上文“阶段 4”和“最终验收”为准；本节只说明 `validate` 实际检查什么。

自检内容（错误红线 + 警告）：

| 级别 | 检查 |
|---|---|
| ERROR | `process.id` 缺失或为 `0`；`code != id`；悬空边（sourceRef/targetRef 不在 nodes）；边 `choiceValue` 不在源节点 `choiceValueDef` 允许集合里；重复 scriptId |
| ERROR | scriptId 在节点里被引用但 `<repo_root>/.../api/<api_dir>/script/Script_<id>.java` 文件不存在（可加 `--skip-script-files` 跳过这一项） |
| ERROR | 重复节点 ID；缺 startEvent/endEvent |
| ERROR | `msg` 节点缺 `connection` / `exchange` / `routingKey` / `scriptId` |
| WARN | 节点从 startEvent 不可达 / 到不了任何 endEvent |
| WARN | `parallelGatewayV2` 有但没对应的 `complexGateway` |
| WARN | `catchStarted` 与 `catchEnded` 数量不一致 |
| WARN | `<repo_root>/.../api/<api_dir>/script/Script_<id>.java` 孤儿（磁盘上有但没节点引用） |
| WARN | `process.packageName` / `requestClassName` / `responseClassName` 为空 |
| WARN | `msg` 节点缺 `modelId` / `modelName`（建议先走 `/mq/model/list` 补齐） |

退出码：0 = 无问题，1 = 仅警告，2 = 有 ERROR。

### 节点重命名：`rename-node`

批量把 `oldId` 换成 `newId`，三个位置同步改：节点自身 `id`/`code`、所有出/入边的 `sourceRef`/`targetRef`、`script/*.java` 里 `@YqnResource("oldId")` 的引用。

```bash
# 预览
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py --dry-run <repo_root>/.../api/api_xxx rename-node \
    --old-id Model_3OS --new-id Model_InboundOrder
# 实际改
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx rename-node \
    --old-id Model_3OS --new-id Model_InboundOrder
# 输出:
#   [*] renamed: Model_3OS -> Model_InboundOrder (edges rewritten: 2, @YqnResource refs patched: 5)

# 只改 JSON，不动 Java（慎用）
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx rename-node \
    --old-id Model_3OS --new-id Model_InboundOrder --skip-java
```

### 边的 `--choice-value` 校验

`connect` 现在会检查 `--choice-value` 是否在源节点的允许集合里：

- `parallelGatewayV2` / `exclusiveGatewayV2`：按节点自身的 `choiceValueDef` JSON
- `catchStarted`：必须是 `try` / `catch` / `finally`
- `loop`：必须是 `next` / `end`
- 其他节点类型：不限制

行为：

- 不在允许集合 → **报错退出**，输出允许值列表
- 是网关/控制节点但 `--choice-value` 没传 → **警告**（可用 `--allow-missing-choice` 抑制）
- 非网关节点没传 → 静默（普通 sequenceFlow 本来就不用带 choiceValue）

### 元数据只读预览：`describe-integrate` / `describe-method` / `describe-child-process`

在 `add-node` 前先查一下元数据，不落盘：

```bash
# 查 integrate_api 会填进 serviceTask.methodObj 的所有字段
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> describe-integrate \
    --integrate-app-id 40081 --integrate-api-name "仓库详情"
# 加 --show-schemas 同时打印 req/resp 的 JSON schema

# 查 Mapper.method 会填进 model 节点的所有字段
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> describe-method \
    --mapper com.yqn.framework.composer.dao.AsnOrderMapper \
    --method selectByPrimaryKey

# 查子流程的 processId/requestType/responseType
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> describe-child-process \
    --child-host-app-id 42070 --child-process-name "新增/修改PRD统计条件"
```

其中 `describe-method` 输出的 `objectId` / `methodType` / `returnType` 可直接视为当前目标应用下该 Mapper.method 的权威元数据；补 model 节点时优先以此为准。

---

### 请求 / 响应参数编辑（req.json / resp.json + 自动生成 Java）

每个 `api_<id>/` 目录下有两套四件套：

```
req/
├── req.json            ← JSON Schema（真相来源，工具直接改这个）
├── req_jdefine.json    ← Java 类名清单，如 ["RequestModel"]
└── RequestModel.java   ← 从 schema 生成的 POJO
resp/
├── resp.json           ← JSON Schema
├── resp_jdefine.json   ← 如 ["SkuLot","SkuInfoVO","ContainerInfoVO","ResponseModel"]
├── ResponseModel.java  ← 顶层 POJO
└── <SubType>.java ×N   ← inline 嵌套对象各生成一个子类
```

**推荐流程**：使用 schema 子命令修改 JSON Schema，工具会自动重生成所有 `.java` + `_jdefine.json`，产出与现有 Jackson 工程风格**字节级一致**（key 冒号空格 `"k" : "v"`、单行小数组 `[ "id" ]`、Lombok 注解、`@ApiModelProperty` 等全部匹配）。

### 新增契约（`init-contract`）— 从零建整套

通过一条命令即可生成 `processDefine.json`、`req/`、`resp/`、`script/` 全套文件；使用时仅需提供请求 / 响应参数：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root> init-contract \
    --contract-dir <repo_root>/biz-wms-rest-provider/src/main/java/com/yqn/framework/composer/api/api_9999999999999999 \
    --title "仓库存量查询" \
    --process-id 9999999999999999 \
    --package-name api_9999999999999999 \
    --req-spec '{
      "fields": [
        {"name":"warehouseId", "type":"long",         "description":"仓库ID", "required":true},
        {"name":"skuList",     "type":"list<string>", "description":"SKU列表"}
      ]
    }' \
    --resp-spec '{
      "fields": [
        {"name":"content", "type":"list<WarehouseStockVO>", "description":"库存列表"},
        {"name":"total",   "type":"integer",                "description":"总数"},
        {"name":"auditor", "type":"com.yqn.cpf.dto.IdAndDescDTO", "description":"审核人"}
      ],
      "subtypes": {
        "WarehouseStockVO": [
          {"name":"sku",      "type":"string",       "description":"SKU编码"},
          {"name":"quantity", "type":"integer",      "description":"库存数量"},
          {"name":"lotList",  "type":"list<LotVO>",  "description":"批次列表"}
        ],
        "LotVO": [
          {"name":"lotCode",    "type":"string", "description":"批次号"},
          {"name":"expireDate", "type":"string", "description":"效期 yyyy-MM-dd"}
        ]
      }
    }'
```

**产出**（上例 8 个文件）：

```
<repo_root>/.../api/api_9999999999999999/
├── processDefine.json            ← startEvent → endEvent 最小流程
├── req/
│   ├── req.json                  ← 2 个顶层字段
│   ├── req_jdefine.json          ← ["RequestModel"]
│   └── RequestModel.java
├── resp/
│   ├── resp.json                 ← 3 顶层字段 + 嵌套子类 + 外部类
│   ├── resp_jdefine.json         ← ["LotVO","WarehouseStockVO","ResponseModel"]
│   ├── LotVO.java                ← 最深层子类先生成
│   ├── WarehouseStockVO.java     ← 含 List<LotVO>
│   └── ResponseModel.java
└── script/                       ← 空目录，等 AI 用 add-node 扩充流程
```

**spec JSON 格式**

```json
{
  "fields":  [ { "name":"...", "type":"...", "description":"...", "required": true, "disabled": false } ],
  "subtypes": {
    "LocalClassName1": [ { "name":"...", "type":"...", ... } ],
    "LocalClassName2": [ ... ]
  }
}
```

- `fields` — 顶层（`RequestModel` / `ResponseModel`）的字段
- `subtypes` — 键是大写开头的本地子类名，值是字段列表
- `type` 和 `schema-add-field` 支持的完全一致（标量 / `list<T>` / 全限定 FQN / 本地子类名）
- 用 `--req-spec-file path.json` / `--resp-spec-file path.json` 从文件读（spec 很大时更舒服）

**`process` 元数据（重要）**

- **`--process-id`**：在运维侧已登记过的 API 雪花 id；不传则工具自动生成 16 位 id（仅本地脚手架用）。
- **`--package-name`**：写入 `process.packageName`；默认取 `--contract-dir` 的目录名（一般为 `api_<id>`）。
- **`--request-class-name` / `--response-class-name`**：默认 `RequestModel` / `ResponseModel`。
- **`--process-type`**：默认 `api`。

**保护措施**

- `--contract-dir` 已存在且非空 → 拒绝执行；强制用 `--force` 覆盖
- spec 里引用了未定义的 bare-identifier 子类 → 清晰报错并告诉你怎么修
- `--dry-run` 打印 8 份 unified diff 到 stderr，**一字未写**（上一轮已验证）

**接下来**

建好契约后用现有命令扩充：

```bash
# 看流程现状（只有 start→end）
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_9999999999999999 list

# 加业务节点（Model/ServiceTask/childProcess 等）
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_9999999999999999 add-node --type model ...

# 随时追加字段
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_9999999999999999 schema-add-field --in req --name newField --type string
```

#### 查看当前 Schema 状态

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-list --in req
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-list --in resp
# 标注：'*' = required；(ext) = externalJavaType 引用外部类
```

**加字段**

```bash
# 顶层字段
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-add-field --in req \
    --name warehouseId --type long --description "仓库ID" --required

# 某个子类的字段
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-add-field --in resp \
    --class ContainerInfoVO --name operator \
    --type "com.yqn.cpf.dto.IdAndDescDTO" --description "操作员"

# 列表类型（元素可以是标量，也可以是外部 FQN）
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-add-field --in resp \
    --class SkuInfoVO --name statusList \
    --type "list<com.yqn.cpf.dto.IdAndDescDTO>" --description "状态列表"
```

`--type` 支持的简写：

| 形式 | 映射到 |
|---|---|
| `long` / `string` / `integer` / `boolean` / `number` | `java.lang.Long` / `String` / `Integer` / `Boolean` / `java.math.BigDecimal` |
| `list<T>` | 数组，`T` 可以是标量或 FQN |
| `com.some.FQN` | 外部类（带 `existingJavaType`，不生成 `.java`） |

**改字段**

```bash
# 改描述 + 去掉 required
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-set-field --in req \
    --name warehouseId --description "货仓ID" --required false

# 改类型
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-set-field --in req \
    --name warehouseId --type integer
```

**删字段**

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-remove-field --in req \
    --name warehouseId
```

**批量编辑跳过自动 Java 重生**（最后一次性 `regenerate-java`）：

```bash
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-add-field --in req \
    --name f1 --type long --no-regen-java
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx schema-add-field --in req \
    --name f2 --type string --no-regen-java
"$(command -v python3 || command -v python)" <skill_root>/scripts/process_edit.py <repo_root>/.../api/api_xxx regenerate-java --in req
```

**幂等校验**：在没改过的 schema 上跑 `regenerate-java`，所有 `.java` / `_jdefine.json` 都是 `(no changes)` —— 工具对干净项目零副作用。

### 已验证的往返验证场景

1. **processDefine.json**：`add-node --between A B` → `remove-node`，除新分配的 `Flow_xxx` 边 ID 外节点/边/scriptId 完全一致
2. **req/resp 四件套**：`schema-add-field` → `schema-set-field` → `schema-remove-field` 全流程后，9 个文件（`req.json`、`resp.json`、子类 `.java` ×4、`ResponseModel.java`、`RequestModel.java`、`req_jdefine.json`、`resp_jdefine.json`）**全部字节级回到原状**
3. **regenerate-java 幂等**：未改 schema 直接跑 regenerate，所有产物 `(no changes)`
