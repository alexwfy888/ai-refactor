# dependencies-global.md 模板（根，全局**后端**第三方依赖，第4步第二段-B `target:deps` 产出）

> 收/不收口径与 Maven 坐标规则**权威定义见 `../shared-rules.md` R1**；下面是汇总产物的格式要求。
> **只汇总后端"跨进程/远程"依赖**：递归汇总全局 `apis/*.md` + 各单元 `pages/**/apis/*.md` 的"第三方依赖"段去重而成，**每条必带真实 Maven 坐标 g:a:v**，并集中列出相关 pom 依赖片段，方便重构时一次性引入。
>
> **只收**：① yqn 其它服务的 client（Feign/Dubbo/RPC，本 be_repo 内无实现）；② 外部三方 SDK/开放平台（海康/宇视等设备 SDK、短信/支付/物流/OCR/地图/对象存储…）。
> **一律不收**（常见误入，必须剔除）：
> - 前端 / 低代码资产、仓库路径（那是被重构项目本身，不是依赖）。
> - **本项目自身的服务/模块/appId**（如本次重构的 40081/40084/40098 自身）——是项目本体不是依赖。
> - **本 be_repo 内可定位实现的本地 Bean/Service/Util**（如 `VideoCameraManager`）——内部代码。
> - **中间件/基础设施**：Redis（含 `RedissonLockUtil` 锁）、MQ（RabbitMQ/Kafka）、ES、Apollo 配置、DB、序列号——这些写在各 `apis/<接口>.md` 的「中间件」段，不进本文件。
>
> **坐标必填**：每条都要有真实 `g:a:v`；查不到留「缺口」并标 🟡，**禁止写"项目内 client/坐标未展开/—"占位**。本地 Feign 声明则注明「无独立 jar + 上游服务名」。

````markdown
# 全局后端第三方依赖 — <项目名>

## 1. 依赖/服务清单（后端，跨进程/远程）
| 依赖/服务 | 类型(RPC/Feign/Dubbo/HTTP/SDK) | 归属(yqn内部其它服务/外部三方) | 被哪些接口/页面用 | 调用目的 | Maven 坐标(g:a:v) | 置信度 |
|---|---|---|---|---|---|---|
| WMS 仓库服务 `IWmsWarehouseClient` | Feign | yqn内部其它服务 | video-search / 首页 | 按 warehouseId 补仓库编码 | `com.yqn.wms:wms-warehouse-client:1.8.2` | 🟢 |
| 海康设备 SDK | 第三方 SDK | 外部三方 | 录像机刷新/状态 | 登录设备、读通道 | `com.hikvision:artemis-sdk:1.1.x` | 🟡 |

## 2. Maven 依赖（pom 片段，重构时引入）
```xml
<dependency>
  <groupId>com.yqn.wms</groupId>
  <artifactId>wms-warehouse-client</artifactId>
  <version>1.8.2</version>
</dependency>
```

## 3. 缺口
- <🔴/🟡 pom 里找不到坐标 / 版本不明：依赖名 + 已查过哪些 pom/依赖树 + 原因>
````
