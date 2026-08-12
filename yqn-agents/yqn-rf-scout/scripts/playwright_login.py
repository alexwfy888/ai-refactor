#!/usr/bin/env python
"""Log in to passport.iyunquna.com via playwright-cli and print the session cookie.

Usage:
    YQN_COMPOSER_USER=... YQN_COMPOSER_PASSWORD=... playwright_login.py
    playwright_login.py <account> <password>

Env vars:
    YQN_COMPOSER_USER        login account (overridden by CLI arg 1)
    YQN_COMPOSER_PASSWORD    login password (overridden by CLI arg 2)
    PWCLI                    path to the local playwright wrapper (auto-detected)
    PLAYWRIGHT_CLI_SESSION   browser session id (default: yqn-composer-login)
    NPM_CONFIG_CACHE         npm cache dir (defaults to the system temp dir)

The script prints ONLY the cookie string to stdout on success. All diagnostics
go to stderr.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


LOGIN_URL = (
    "https://passport.iyunquna.com/login?"
    "redirect=https%3A%2F%2Fops.iyunquna.com%2Fdevops%2Fhome"
)
COOKIE_DOMAIN_RE = re.compile(r"^(.*?) \(domain: ([^,]+)")


def log(message: str) -> None:
    print(f"[playwright_login] {message}", file=sys.stderr)


def resolve_pwcli() -> str:
    filename = "playwright_cli.cmd" if os.name == "nt" else "playwright_cli.sh"
    if os.environ.get("PWCLI"):
        pwcli = Path(os.environ["PWCLI"]).expanduser()
    else:
        pwcli = Path()
        for parent in Path(__file__).resolve().parents:
            candidates = [
                parent / ".cursor" / "skills" / "playwright" / "scripts" / filename,
                parent / "cursor" / "skills" / "playwright" / "scripts" / filename,
                # tracer ships its own wrapper; reuse it when the standalone
                # playwright skill isn't installed (e.g. inside this repo).
                parent / "yqn-rf-tracer" / "scripts" / filename,
                parent / "agents" / "yqn-rf-tracer" / "scripts" / filename,
                parent / "yqn-agents" / "yqn-rf-tracer" / "scripts" / filename,
                # Legacy location kept as a last-resort compatibility fallback.
                parent / "agents" / "yqn-refactor-tracer" / "scripts" / filename,
            ]
            hit = next((c for c in candidates if c.is_file()), None)
            if hit:
                pwcli = hit
                break

    if not pwcli.is_file():
        raise SystemExit(
            "[playwright_login] error: playwright wrapper not found. "
            "Set PWCLI or install .cursor/skills/playwright/scripts first."
        )

    if os.name != "nt" and not os.access(pwcli, os.X_OK):
        raise SystemExit(
            f"[playwright_login] error: playwright wrapper is not executable: {pwcli}"
        )

    return str(pwcli)


def ensure_cli_runtime() -> None:
    if shutil.which("npx") is None and shutil.which("pnpm") is None:
        raise SystemExit(
            "[playwright_login] error: neither npx nor pnpm found on PATH. "
            "Install Node.js/npm or make pnpm available first."
        )


def build_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("NPM_CONFIG_CACHE", str(Path(tempfile.gettempdir()) / "yqn-npm-cache"))
    env.setdefault("PLAYWRIGHT_CLI_SESSION", "yqn-composer-login")
    return env


def write_login_script(account: str, password: str) -> Path:
    playwright_dir = Path(".playwright-cli")
    playwright_dir.mkdir(exist_ok=True)
    script_path = playwright_dir / f"yqn-login-{os.getpid()}.js"
    script_body = f"""async (page) => {{
  const account = {json.dumps(account)};
  const password = {json.dumps(password)};
  await page.getByRole('textbox', {{ name: '账户' }}).fill(account);
  await page.getByRole('textbox', {{ name: '密码' }}).fill(password);
  await page.getByRole('button', {{ name: '登录' }}).click();
  try {{
    await page.waitForURL(function (u) {{
      return String(u).indexOf('/login') === -1;
    }}, {{ timeout: 15000 }});
  }} catch (e) {{
    return {{ ok: false, url: page.url(), reason: String(e) }};
  }}
  return {{ ok: true, url: page.url() }};
}}
"""
    script_path.write_text(script_body, encoding="utf-8")
    return script_path


def run_command(
    args: list[str],
    *,
    env: dict[str, str],
    capture_output: bool = False,
    merge_stderr: bool = False,
) -> subprocess.CompletedProcess[str]:
    kwargs: dict[str, object] = {
        "env": env,
        "text": True,
    }
    if capture_output:
        kwargs["stdout"] = subprocess.PIPE
        kwargs["stderr"] = subprocess.STDOUT if merge_stderr else subprocess.PIPE
    else:
        kwargs["stdout"] = subprocess.DEVNULL
    return subprocess.run(args, **kwargs)


def extract_cookie(raw_output: str) -> str:
    cookies: list[str] = []
    for line in raw_output.splitlines():
        match = COOKIE_DOMAIN_RE.match(line.strip())
        if not match:
            continue
        pair, domain = match.groups()
        if domain.endswith("iyunquna.com"):
            cookies.append(pair)
    return "; ".join(cookies)


def _pwcli_eval(pwcli: str, env: dict[str, str], expr: str) -> str:
    """Run `pwcli --raw eval <expr>` and return the last non-empty output line.

    Returns "" on any failure (page mid-navigation, etc.) so callers can simply
    keep polling.
    """
    try:
        proc = subprocess.run(
            [pwcli, "--raw", "eval", expr],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=False,
        )
    except Exception:
        return ""
    lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def manual_login(env: dict[str, str], timeout_s: int) -> tuple[int, str]:
    """Open the login page in a *headed* browser and let the user log in by hand.

    Polls the browser until it navigates away from passport/login (i.e. landed
    on ops.iyunquna.com) and a *.iyunquna.com session cookie is present, then
    returns the cookie. No credentials are handled by this process.
    """
    pwcli = resolve_pwcli()

    subprocess.run([pwcli, "close"], env=env, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, text=True, check=False)

    log(f"opening {LOGIN_URL} (headed) for manual login")
    open_result = subprocess.run(
        [pwcli, "open", LOGIN_URL, "--headed"],
        env=env,
        stdout=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    if open_result.returncode != 0:
        return open_result.returncode or 1, ""

    log("已弹出登录页：请在浏览器窗口中完成登录（账号/密码/二次验证）。")
    log(f"登录并跳转成功后会自动捕获 cookie（最长等待 {timeout_s}s）……")

    deadline = time.time() + timeout_s
    cookie = ""
    while time.time() < deadline:
        href = _pwcli_eval(pwcli, env, "location.href")
        cookie_list = subprocess.run(
            [pwcli, "--raw", "cookie-list"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=False,
        )
        cookie = extract_cookie(cookie_list.stdout or "")
        # Success: navigated off the passport login page AND we hold a cookie.
        if cookie and href and "passport.iyunquna.com" not in href and "/login" not in href:
            log(f"detected login at {href}; captured {len(cookie)} bytes of cookie")
            subprocess.run([pwcli, "close"], env=env, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, text=True, check=False)
            return 0, cookie
        time.sleep(3)

    if cookie:
        log("已超时但抓到了 cookie（未确认跳转），仍尝试返回。")
        return 0, cookie
    log("等待登录超时，未捕获到 cookie。")
    return 3, ""


def main(argv: list[str]) -> int:
    account = argv[1] if len(argv) > 1 else os.environ.get("YQN_COMPOSER_USER", "")
    password = argv[2] if len(argv) > 2 else os.environ.get("YQN_COMPOSER_PASSWORD", "")
    # Manual mode is the default: pop up the login page and let the user log in.
    # Automated form-filling only kicks in when BOTH account and password are
    # supplied (and YQN_COMPOSER_MANUAL is not forcing manual).
    force_manual = os.environ.get("YQN_COMPOSER_MANUAL") == "1"

    ensure_cli_runtime()
    env = build_env()

    if force_manual or not (account and password):
        timeout_s = int(os.environ.get("YQN_COMPOSER_LOGIN_TIMEOUT", "240"))
        code, cookie = manual_login(env, timeout_s)
        if code == 0 and cookie:
            print(cookie)
        return code

    pwcli = resolve_pwcli()

    subprocess.run(
        [pwcli, "close"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
        check=False,
    )

    log(f"opening {LOGIN_URL}")
    open_result = subprocess.run(
        [pwcli, "open", LOGIN_URL],
        env=env,
        stdout=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    if open_result.returncode != 0:
        return open_result.returncode or 1

    temp_script = write_login_script(account, password)
    try:
        log(f"submitting credentials (account={account})")
        run_code = run_command(
            [pwcli, "--raw", "run-code", f"--filename={temp_script}"],
            env=env,
            capture_output=True,
            merge_stderr=True,
        )
        combined_output = run_code.stdout or ""
        result_line = combined_output.strip().splitlines()[-1] if combined_output.strip() else ""

        if '"ok":true' not in result_line:
            log(f"login appears to have failed. run-code response: {result_line}")
            return 3

        log(f"login ok: {result_line}")

        cookie_list = subprocess.run(
            [pwcli, "--raw", "cookie-list"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=False,
        )
        cookie = extract_cookie(cookie_list.stdout or "")
        if not cookie:
            log("no cookies captured for *.iyunquna.com; login probably didn't stick")
            return 3

        log(f"captured {len(cookie)} bytes of cookie")
        print(cookie)
        return 0
    finally:
        try:
            temp_script.unlink()
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
