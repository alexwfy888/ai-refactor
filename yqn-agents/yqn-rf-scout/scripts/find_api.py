#!/usr/bin/env python
"""Locate a low-code API: resolve a gateway URL to its process.id via the ops
`/api/apiList` endpoint, and (optionally) log in to obtain the session cookie.

This is a *locator-only* slice extracted from yqn-api-composer's process_edit.py
— it does NOT edit flows/schemas/scripts. scout uses it solely to turn a
front-end gateway URL (e.g. "/api/call/cursor_detail_v1") into a process.id, so
the local processDefine.json can then be found by id.

Subcommands:
    login                         Pop up a headed browser for manual login and
                                  cache the cookie (delegates to
                                  playwright_login.py next to this file).
    find  --app-id <id> --url ... Resolve a URL/tail to one process.id.
    find  --app-id <id> --grep .. Browse matching APIs.

Cookie precedence: --cookie > $YQN_COMPOSER_COOKIE > ~/.cache/yqn-composer/cookie.txt
(the same file login writes, shared with yqn-api-composer).
"""

from __future__ import annotations

import argparse
import json
import os
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

OPS_BASE_URL = "https://gw-ops.iyunquna.com/api/42080"
API_LIST_PATH = "/api/apiList"

_ENVELOPE_GUID = "5a4bd207-fe53-4602-8024-22ed1664eb62"
_ENVELOPE_X_SOURCE_APP_ID = "63008"
_HEADERS_BASE = {
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "User-Agent": "yqn-rf-scout/find_api (+stdlib)",
    "Origin": "https://ops.iyunquna.com",
    "Referer": "https://ops.iyunquna.com/",
}


# --------------------------------------------------------------------------- #
# cookie
# --------------------------------------------------------------------------- #

def _cache_root() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "yqn-composer"


def _cookie_path() -> Path:
    return _cache_root() / "cookie.txt"


def _read_cookie(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    env = os.environ.get("YQN_COMPOSER_COOKIE")
    if env:
        return env
    p = _cookie_path()
    if p.exists():
        try:
            raw = p.read_text(encoding="utf-8").strip()
            return raw or None
        except OSError:
            return None
    return None


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #

def _raw_post(url: str, body: dict, cookie: str | None, timeout: int = 20) -> dict | None:
    """POST JSON with a one-shot unverified-SSL fallback (macOS root-CA issue)."""
    data = json.dumps(body).encode("utf-8")

    def _do(ctx: ssl.SSLContext | None) -> dict:
        req = urllib.request.Request(url, data=data, method="POST")
        for k, v in _HEADERS_BASE.items():
            req.add_header(k, v)
        if cookie:
            req.add_header("Cookie", cookie)
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return json.loads(resp.read().decode("utf-8"))

    noverify = os.environ.get("YQN_COMPOSER_SSL_NOVERIFY") == "1"
    contexts: list[ssl.SSLContext | None] = (
        [ssl._create_unverified_context()] if noverify else [None, ssl._create_unverified_context()]
    )
    last: Exception | None = None
    for i, ctx in enumerate(contexts):
        try:
            return _do(ctx)
        except urllib.error.URLError as exc:
            last = exc
            msg = str(getattr(exc, "reason", None) or exc)
            if ("certificate verify failed" in msg.lower()) and i + 1 < len(contexts):
                print("[warn] SSL cert verification failed; retrying unverified "
                      "(set YQN_COMPOSER_SSL_NOVERIFY=1 to silence).", file=sys.stderr)
                continue
            break
        except (TimeoutError, json.JSONDecodeError) as exc:
            last = exc
            break
    print(f"[warn] HTTP call failed ({last}).", file=sys.stderr)
    return None


def _api_list(app_id: str, keyword: str, cookie: str, page: int = 1, size: int = 20) -> list[dict]:
    body = {
        "header": {
            "xSourceAppId": _ENVELOPE_X_SOURCE_APP_ID,
            "guid": _ENVELOPE_GUID,
            "lang": "zh",
            "timezone": "Asia/Shanghai",
        },
        "model": {
            "appId": str(app_id),
            "categoryId": -1,
            "isShowMyChanged": 0,
            "keyword": keyword,
            "page": page,
            "size": size,
        },
    }
    payload = _raw_post(OPS_BASE_URL + API_LIST_PATH, body, cookie=cookie)
    if payload is None:
        return []
    if not payload.get("success"):
        print(f"[warn] /api/apiList non-success: {payload.get('msg')!r}", file=sys.stderr)
        return []
    data = payload.get("data")
    if isinstance(data, dict):
        return data.get("content") or data.get("list") or data.get("records") or []
    if isinstance(data, list):
        return data
    return []


_PATH_KEYS = ("path", "url", "apiPath", "apiUrl", "requestPath", "fullPath", "code")


def _record_paths(item: dict) -> list[str]:
    out = []
    for k in _PATH_KEYS:
        v = item.get(k)
        if isinstance(v, str) and v:
            out.append(v)
    return out


def _find_by_url(app_id: str, url: str, cookie: str) -> dict | None:
    keyword = url.strip()
    tails = [keyword]
    if "/api/call/" in keyword:
        tails.append("/api/call/" + keyword.split("/api/call/", 1)[1])
    tails.append(keyword.rstrip("/").rsplit("/", 1)[-1])  # last segment
    for kw in dict.fromkeys(t for t in tails if t):
        candidates = _api_list(app_id, kw, cookie)
        if not candidates:
            continue
        for c in candidates:
            for p in _record_paths(c):
                if p == keyword or p.endswith(keyword) or keyword.endswith(p):
                    return c
        if len(candidates) == 1:
            return candidates[0]
    return None


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #

def cmd_login(args: argparse.Namespace) -> int:
    helper = Path(__file__).parent / "playwright_login.py"
    if not helper.exists():
        raise SystemExit(f"helper not found: {helper}")
    env = os.environ.copy()
    # Manual mode by default: no creds in env -> playwright_login pops up the page.
    if not (args.account and args.password):
        env.pop("YQN_COMPOSER_USER", None)
        env.pop("YQN_COMPOSER_PASSWORD", None)
        env["YQN_COMPOSER_MANUAL"] = "1"
        env["YQN_COMPOSER_LOGIN_TIMEOUT"] = str(max(30, args.timeout - 20))
        print("[*] 即将弹出浏览器登录页，请在窗口中手动登录……", file=sys.stderr)
    else:
        env["YQN_COMPOSER_USER"] = args.account
        env["YQN_COMPOSER_PASSWORD"] = args.password
    try:
        proc = subprocess.run([sys.executable, str(helper)], env=env,
                              stdout=subprocess.PIPE, stderr=None, text=True,
                              timeout=args.timeout)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"login timed out after {args.timeout}s")
    cookie = (proc.stdout or "").strip()
    if proc.returncode != 0 or not cookie:
        raise SystemExit(f"login failed (exit {proc.returncode})")
    out = _cookie_path()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(cookie, encoding="utf-8")
    try:
        os.chmod(out, 0o600)
    except OSError:
        pass
    print(f"[*] cookie ({len(cookie)} bytes) saved to {out}")
    return 0


def cmd_find(args: argparse.Namespace) -> int:
    cookie = _read_cookie(args.cookie)
    if not cookie:
        raise SystemExit(
            "no cookie available. Run `find_api.py login` first "
            "(or set $YQN_COMPOSER_COOKIE / pass --cookie)."
        )
    if args.url:
        rec = _find_by_url(args.app_id, args.url, cookie)
        if not rec:
            raise SystemExit(
                f"No API matched url={args.url!r} in appId={args.app_id}. "
                f"Cookie may be stale (re-run login) or appId wrong; "
                f"try --grep <keyword> to browse."
            )
        paths = _record_paths(rec)
        print(f"process.id={rec.get('id')}")
        print(f"  name : {rec.get('apiName') or rec.get('name') or rec.get('processName') or ''}")
        if paths:
            print(f"  path : {paths[0]}")
        print(f"  code : {rec.get('code') or ''}")
        print(
            "\n[next] locate the flow dir by id:\n"
            f"  rg -l '\"id\"\\s*:\\s*\"?{rec.get('id')}\"?' <be_repo> --glob 'processDefine.json'",
            file=sys.stderr,
        )
        return 0

    items = _api_list(args.app_id, args.grep or "", cookie, size=args.limit)
    if not items:
        raise SystemExit(f"No APIs for appId={args.app_id} (grep={args.grep!r}).")
    print(f"{'process.id':<22} {'name':<34} path")
    print("-" * 100)
    for it in items:
        name = (it.get("apiName") or it.get("name") or it.get("processName") or "")[:34]
        paths = _record_paths(it)
        print(f"{str(it.get('id','?')):<22} {name:<34} {paths[0] if paths else ''}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="find_api", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    lp = sub.add_parser("login", help="Manual (headed) login; cache the cookie.")
    lp.add_argument("--account", default=None, help="(optional) auto-fill account")
    lp.add_argument("--password", default=None, help="(optional) auto-fill password")
    lp.add_argument("--timeout", type=int, default=300)
    lp.set_defaults(func=cmd_login)

    fp = sub.add_parser("find", help="Resolve a gateway URL to its process.id.")
    fp.add_argument("--app-id", required=True, help="App that hosts the API (the <appId> in /api/<appId>/...)")
    fp.add_argument("--url", default="", help="Gateway URL or tail, e.g. /api/call/cursor_detail_v1")
    fp.add_argument("--grep", default="", help="Browse APIs by fuzzy keyword (when --url omitted)")
    fp.add_argument("--cookie", default=None, help="Override session cookie")
    fp.add_argument("--limit", type=int, default=20)
    fp.set_defaults(func=cmd_find)

    args = ap.parse_args(argv[1:])
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
