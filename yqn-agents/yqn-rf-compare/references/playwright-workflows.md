# Playwright CLI Workflows

本文件定义 YQN-RF-Compare 的 CLI-first Playwright 工作流，包括登录态复用、中文环境、验收对比和产物约束。

## Standard Interaction Loop

```bash
pwcli open <url>
pwcli snapshot
pwcli click e3
pwcli snapshot
```

原则：

- 打开页面后先 `snapshot`。
- 每次显著 UI 变化后重新 `snapshot`。
- 使用最新快照里的 `eX` 做交互。
- 失败时先补 `snapshot` / `console` / `requests`，再判断是否 blocked。

## Login State Reuse

登录由 compare 编排器集中完成。test 子代理不各自弹登录窗口。

```bash
export PLAYWRIGHT_CLI_SESSION="$slug"
pwcli state-load <login-state.json>
pwcli open <base_url+url>
pwcli snapshot
```

若打开后跳到登录页：

- 不手动登录。
- 标记 `BLOCKED`。
- 在 `04-qa/compare/<slug>.md` 记录登录态失效证据，并回报编排器重新 setup 或转环境阻塞。

## Form And Write Flow

```bash
pwcli open <url>
pwcli snapshot
pwcli fill e1 "value"
pwcli select e2 "option"
pwcli click e3
pwcli snapshot
pwcli requests
```

护栏：

- 生产环境停在提交前一步。
- qa 环境按 R6 可提交，记录提交前参数来源、提交后接口/响应/反馈/状态流转。
- 自动保存或输入即提交控件先记录，不输入，除非明确授权。

## Network Capture

```bash
pwcli requests
pwcli request <index>
pwcli request-body <index>
pwcli response-body <index>
```

对比接口契约时记录：

- method
- 去噪后的 URL；形如 `/api/<appId>/...` 时拆出 `appId` 与 `endpoint_after_appId`
- 触发动作
- 请求关键字段
- 响应状态与响应结构样本
- 低代码网关 URL / 传统 REST / 外部接口判断，以及与基线/当前 REQ 契约的差异

## Screenshots

```bash
pwcli screenshot --full-page
pwcli resize 1920 2200
pwcli screenshot <table-ref>
```

截图用于失败证据和功能展示对比，不穷举每种数据态。弹窗/抽屉必须保留完整视口上下文图，不能只截浮层内容区来判断形态。

## Debugging

```bash
pwcli console warning
pwcli requests
pwcli tracing-start
# reproduce
pwcli tracing-stop
pwcli screenshot
```

常见处理：

- 元素 ref 失效：重新 `snapshot`。
- 页面语言/时区不对：确认没有显式 `--config` 覆盖默认 `playwright_cli_zh_cn.config.json`。
- 页面渲染异常：临时 `--headed` + `resize`，必要时标 `needs_headed_shot=true` 交编排器串行补截。
