# tables.md 模板（单元级，page/linked-page/dialog 通用）

> **只记本单元接口调用链真正读写的存储对象（MySQL 表 / ES 索引 / Redis Key）。**
> **绝不写外部调用 / 第三方接口 / 任何 HTTP/RPC**——接口在 `apis/`，第三方依赖在 `apis/<接口>.md` 的「第三方依赖」段与全局 `dependencies-global.md`。tables.md 里出现"外部调用/接口 URL/服务名"即为错误。

```markdown
# 表信息 — <url>
> 聚合本单元所有接口调用链涉及的存储对象，去重。

## 1. 存储对象总览
| 存储类型 | 对象(表/索引/Key) | 业务含义 | 来源接口(真实 URL) | 读写 | 置信度 |
|---|---|---|---|---|---|
| MySQL | <表名> | <中文名> | `<URL>` | 读/写/读写 | 🟢/🟡/🔴 |
| ES | <索引名> | <含义> | `<URL>` | 读/写 | 🟢 |
| Redis | <key 模式> | <用途:缓存/锁/计数> | `<URL>` | 读写 | 🟢 |

## 字段说明
> MySQL / ES 按"表/索引"逐个列字段；Redis 按 key 模式单独描述。字段含义/类型/默认值据后端 实体/DTO/Mapper/建表 SQL。
> **枚举/状态字段**：在「说明」里注明对应枚举类与取值含义（如 `status：见 com.xxx.XxxStatusEnum，1待处理/2处理中/3完成`），取值全集在 `apis/<接口>.md` 枚举段与 `enums-global.md`，避免只留 `status int` 让重建看不懂。

### [MySQL] <table_name>（<业务含义> · 主键 <pk>）
| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `id` | bigint | 是 | 无 | 主键 |
| `is_active` | int | 是 | 1 | 是否有效 |
| `created_date` | datetime | 是 | CURRENT_TIMESTAMP | 创建时间 |
| `updated_date` | datetime | 是 | CURRENT_TIMESTAMP | 更新时间 |
| `created_id` | bigint | 是 | 0 | 创建人 ID |
| `updated_id` | bigint | 是 | 0 | 更新人 ID |
| `trace_id` | varchar(64) | 否 | 空字符串 | 链路追踪 ID |
| `<field_name>` | `<type>` | 是 / 否 | `<默认值>` | `<说明>` |

### [ES] <索引名>（<业务含义> · doc id = <主键字段>）
| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `<field_name>` | `keyword / text / long / date …` | `<说明 / 是否分词 / 是否同步自 MySQL 哪列>` |

### [Redis] <key 模式>（用途：缓存/锁/计数/会话）
- **数据结构**: string / hash / list / set / zset
- **Key 组成**: `<如 video:detail:{id}；{id}=业务主键，来源…>`
- **Value 结构**: `<string→JSON结构；hash→字段清单；其它→元素含义>`
- **TTL**: `<过期时间 / 无（持久）>`
- **读写**: 读 / 写 / 读写
- （hash 结构可补字段表）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `<hash field>` | `<type>` | `<说明>` |
```
> **存储类型归类**：MySQL 表（Mapper/SQL）、ES 索引（`ElasticsearchRestTemplate`/`RestHighLevelClient`）、Redis Key（`RedisTemplate`/`Redisson`/缓存注解）——调用链里出现哪种就归哪类；外部接口本身不在此。
> MySQL/ES 用「字段表」；**Redis 不套用 字段/必填/默认值 表**，按上面的 key/value 描述（hash 才补字段表）。
