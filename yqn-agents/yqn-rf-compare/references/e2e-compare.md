# 逐单元 E2E 对比执行规程

**本规程由编排器派发的 `yqn-agent-test` 子代理执行**（每单元一个，≤2 并行）；编排器只 setup 登录、fan-out、巡检、收结果。每个调度单元（page / linked-page / dialog）一轮 E2E：用 playwright 跑新系统，按逆向基线**二维对比**（**功能等价口径**：① 功能行为 ② 接口契约），产单元结果。

## 1. 准备

- **登录新系统**：**加载编排器 setup 阶段已导出的登录态直接复用**。编排器固定用本 skill 的 `scripts/playwright_cli.sh` / `scripts/playwright_cli.cmd` 打开 headed 页面，让用户手动完成登录；登录完成后 `state-save` 导出登录态。test 子代理不各自登录、不弹窗。
- **Playwright 入口**：命令参考见 `references/playwright-cli.md`，操作循环见 `references/playwright-workflows.md`；Unix/macOS/Git Bash/WSL 用 `scripts/playwright_cli.sh`，Windows `cmd.exe` 用 `scripts/playwright_cli.cmd`。
- **中文环境**：`locale: zh-CN`、`timezoneId: Asia/Shanghai`、`Accept-Language: zh-CN,zh;q=0.9`。
- **linked-page 单元**：优先直接打开目标 URL；若目标 URL 依赖运行时列表行参数，则按基线 `open_path` 从来源页点击进入。
- **dialog 单元**：先按基线 `open_path` 进父页 → 触发打开弹窗/抽屉，再测其内部。
- 等待用 `domcontentloaded` + 关键元素断言，不滥用 `networkidle`。

## 2. 脚本来源（测什么）

| 来源 | 用途 |
|---|---|
| `pages/<slug>/test-cases.md` | 主：验收场景（Gherkin）= E2E 步骤与断言；含正例 + 规则反例 + 权限/边界 |
| `pages/<slug>/dynamic.md` 第5节 | 补：真实操作链路（点哪、填什么、触发什么）作为脚本骨架 |
| `pages/<slug>/requirements.md` 第3节 | 业务规则全集 → 校验/联动/显隐/状态流转的断言点 |
| `pages/<slug>/apis/*.md` + 全局 `apis/*.md` | `api_refactor=no` 时的旧接口契约基线（字段/必填/枚举/固定参数） |
| 当前 REQ `02-architecture/api-design.md` | `api_refactor=yes` 或 `url_refactor=yes` 时的新接口契约/新旧 URL 映射基线 |

> 界面展示的列/字段/状态由 test-cases + requirements 的功能断言覆盖，在功能维度核对。

## 3. 二维对比基线（怎么算通过）

### ① 功能行为
- 按 test-cases 场景操作后，页面结果/列表数据/状态流转/成功失败反馈与基线断言一致（**qa 测试环境可点击提交，验证提交后真实结果**，R6；生产只读）。
- **界面展示元素**也在此维度核对：该有的**列/字段/操作/状态**是否都在、是否按响应渲染——依据 test-cases 功能断言 + requirements 展示结果（如"表格列含 X/Y/Z"、"详情显示这些字段"）。
- 业务规则反例：触发后出现预期校验/拦截/提示文案。
- **列表行依赖功能对比（R5，见 `yqn-rf-analyze` 技能下的 `references/shared-rules.md`）**：行操作列（调整/确认/操作历史/删除等）、行点击跳转、批量操作可用态属"有数据才有"——**新系统列表空时先只读非破坏取数**（放宽筛选/换日期/换仓库/翻页，qa 授权可造最小数据）让列表出数据再测，**不得因空态跳过行操作验收**。基线侧：若逆向基线该单元行依赖标 `needs-recapture`/`data-unavailable`（R5 未补回）→ 无基线可比，标 BLOCKED / 归因「需求/基线」交用户，不默认通过。

### ② 接口契约
- `api_refactor=no`：抓新系统该操作发出的请求/响应，与逆向 `apis/<接口>.md` 字段级契约逐字段比对：字段名、必填、类型、**枚举取值（全限定类名列全的那些值）**、固定参数是否一致。
- `api_refactor=yes`：不再用逆向 `apis/` 的字段名/结构硬判新系统；改用当前 REQ 的 `02-architecture/api-design.md` 校验新请求/响应契约自洽，同时核对逆向 `requirements.md` / `test-cases.md` 覆盖的旧功能在新契约中都有可验证承载。
- 外部接口（基线标 `external`）：只校"是否按相同形态调用"，不校上游内部实现。
- `url_refactor=no`：接口 URL/method 对应关系以逆向「按钮→接口映射」为准。
- `url_refactor=yes`：不要求沿用旧 URL/method；需按 `02-architecture/api-design.md` 的新旧 URL 映射或页面操作→接口映射校验，新系统操作必须落到新设计接口。

#### URL 拆分口径

形如 `/api/<appId>/...` 的网关请求必须拆成两段对比：

- `appId`：`/api/` 后的应用号，表示网关应用/服务归属。
- `endpoint_after_appId`：`/api/<appId>/` 后面的业务接口路径，**这部分才是业务 URL**。

`url_refactor=no` 时，只要求沿用逆向业务接口路径 + method；**appId 不一致本身不判错**。appId 作为网关/环境/部署应用号线索记录即可。判错与归因按下列口径：

| 差异 | 维度 | 默认归因 | 说明 |
|---|---|---|---|
| appId 不同，`endpoint_after_appId` 相同 | 不判错 | 不归因 | 仅记录 `appId_changed` 证据。例如预期 `/api/40086/.../attendance_week/v2/list`，实际 `/api/41086/.../attendance_week/v2/list`，业务接口路径一致则通过 URL 对比。 |
| appId 相同，`endpoint_after_appId` 不同 | URL 映射 | frontend | 多为前端请求路径/接口封装映射错；若前端按 `api-design.md` 调用而后端未提供，再改归 backend。 |
| appId 和 `endpoint_after_appId` 都不同 | URL 映射 | unclear → 补证据 | 只因 `endpoint_after_appId` 不同而判错；先查前端调用代码、当前 REQ `api-design.md`、网关/后端注册证据，再归 frontend/backend/env。 |

缺陷/证据报告必须列出 `expected_appId`、`actual_appId`、`expected_endpoint_after_appId`、`actual_endpoint_after_appId`，不要只写整串 URL；但 URL 映射是否 FAIL 只看 `endpoint_after_appId` + method，避免把应用号差异误判成业务接口路径错误。

## 4. 三维重写开关对比策略（关键）

> 权威定义见 `yqn-rf-analyze` 技能下的 `references/shared-rules.md` R3，本节是对比环节的落地。
> **前提**：`test-cases.md` 只写自然语言功能验收、**不写接口细节、不写死逆向时的旧数据值**（数据会变）。数据对比**不是**比对逆向时记的旧值，而是按下表在 compare 当下实时取数。

### `table_refactor`
| 取值 | 策略 |
|---|---|
| `no`（表不重构，库表复用） | **可做实时数据 diff**：提供旧系统 base_url 时，新旧**并跑同一操作、diff 同一时刻两边返回数据**是否一致（实时取数对比，不依赖逆向旧值）；未提供旧系统则只做功能/契约对比 |
| `yes`（表重构） | **只对比功能/规则/当前契约**：库表已重设计、旧数据不可比；断言只看功能行为、校验/联动规则、以及接口契约是否符合当前对比口径 |

> 两种情况 test-cases 都只做自然语言功能验收；接口契约由 `apis/` 或当前 REQ 设计单独校验；数据 diff 仅在 `no` 且有旧系统时、以**实时取数**方式做。

### `api_refactor` / `url_refactor`
| 开关 | `no` | `yes` |
|---|---|---|
| `api_refactor` | 按逆向 `apis/` 字段级契约逐字段对比 | 按当前 REQ `02-architecture/api-design.md` 校验新契约；逆向 `apis/` 只作旧功能覆盖参考 |
| `url_refactor` | 按逆向按钮→接口映射校验 URL/method | 按当前 REQ `api-design.md` 的新旧 URL 映射或页面操作→新接口映射校验，不因 URL 不同判错 |

## 5. 单元结果（落 `04-qa/compare/<slug>.md`）

`slug` 含 `/` 时保留目录层级，例如 `vcr-list/import-camera-drawer` 落到 `04-qa/compare/vcr-list/import-camera-drawer.md`；截图/trace 放 `04-qa/compare/<slug>/...`。缺陷 ID 用 `slug-safe`（把 `/` 替换为 `-`）生成：`CMP-<slug-safe>-<序号>`。

```markdown
# 对比结果 — <slug>（<kind> · <url/open_path>）
- 轮次: <第N轮>
- 结论: PASS | FAIL | BLOCKED
- 对比口径: table_refactor=<no/yes>，api_refactor=<no/yes>，url_refactor=<no/yes>，实时数据对比=<是/否>，旧契约对比=<是/否>，旧URL对比=<是/否>

## 失败/阻塞明细
| # | 维度(功能行为/接口契约/URL映射/数据/环境/需求) | 现象 | 预期(基线来源) | 实际 | 证据 | 归因(前端/后端/数据/环境/需求) |
|---|---|---|---|---|---|---|

## 通过项
- <场景/接口/界面 简述>

## 证据
- 截图/trace: `04-qa/compare/<slug>/...`
- 关键请求/响应、console/pageerror 摘要
```
