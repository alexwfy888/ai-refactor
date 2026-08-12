# Playwright CLI Reference

Tracer 自带 `playwright-cli` 包装脚本；使用方式参考通用 `$playwright` skill，但入口固定为本 skill 的 `scripts/playwright_cli.*`。优先使用本地 wrapper，不依赖全局安装。

## 初始化

Unix / macOS / Git Bash / WSL:

```bash
export PWCLI="$SKILL_DIR/scripts/playwright_cli.sh"
chmod +x "$PWCLI" 2>/dev/null || true
alias pwcli="$PWCLI"
export PLAYWRIGHT_CLI_SESSION="$slug"
```

Windows `cmd.exe`:

```bat
set "PWCLI=%SKILL_DIR%\scripts\playwright_cli.cmd"
set "PLAYWRIGHT_CLI_SESSION=%slug%"
```

wrapper 内部逻辑：

- 优先 `npx --yes --package @playwright/cli playwright-cli`
- 无 `npx` 时回退 `pnpm dlx @playwright/cli`
- bundled pnpm 场景下若 `node` 不在 PATH，会自动补相邻 Node 目录
- `PLAYWRIGHT_CLI_SESSION` 会自动注入 `--session`
- `open` / `attach` 无显式 `--config` 时，自动注入 `playwright_cli_zh_cn.config.json`

## Core

```bash
pwcli open https://example.com
pwcli open https://example.com --headed
pwcli close
pwcli snapshot
pwcli click e3
pwcli dblclick e7
pwcli type "search terms"
pwcli press Enter
pwcli fill e5 "user@example.com"
pwcli drag e2 e8
pwcli hover e4
pwcli select e9 "option-value"
pwcli upload ./document.pdf
pwcli check e12
pwcli uncheck e12
pwcli eval "document.title"
pwcli eval "el => el.textContent" e5
pwcli dialog-accept
pwcli dialog-dismiss
pwcli resize 1920 1080
```

## Navigation

```bash
pwcli go-back
pwcli go-forward
pwcli reload
```

## Save As

```bash
pwcli screenshot
pwcli screenshot --full-page
pwcli screenshot e5
pwcli pdf
```

## Tabs

```bash
pwcli tab-list
pwcli tab-new
pwcli tab-new https://example.com/page
pwcli tab-close
pwcli tab-select 0
```

## Network And DevTools

```bash
pwcli requests
pwcli requests --static
pwcli request <index>
pwcli request-body <index>
pwcli response-body <index>
pwcli console
pwcli console warning
pwcli tracing-start
pwcli tracing-stop
```

## Storage State

编排器集中登录后，可用同一 session 保存登录态；子代理只加载并复用。

```bash
pwcli state-save login-state.json
pwcli state-load login-state.json
```

## Guardrails

- 引用 `e12` 这类元素 id 前必须先 `snapshot`。
- 导航、弹窗/抽屉开关、Tab 切换、DOM 大变动后重新 `snapshot`。
- 引用失效时重新 `snapshot` 后再操作。
- 优先用 `click` / `fill` / `select` 等显式命令，不用 `eval` / `run-code` 绕过交互。
- 危险确认弹窗遵守 tracer 安全护栏；生产只读，qa 按 R6。
- 截图和 trace 放在本单元 `screenshots/` 或 compare/tracer 指定产物目录，不新建无关顶层目录。
