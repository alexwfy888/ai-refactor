#!/usr/bin/env python
"""Edit a YQN low-code processDefine.json via structured CLI commands.

The AI only needs to specify *what* node to add and *where*; this script
handles all the boilerplate: ID generation, snowflake scriptId allocation,
diagram coordinates, Flow_xxx edge records, and redundant-field expansion
(code == id, classFullName == entityCode, methodName == simpleName, ...).

For `model` / `generalDataQueryService` nodes, it can additionally look up
`objectId` / `methodType` / `returnType` / `parameters` / `executePlan.entityCode`
from the ops Mapper registry (same endpoints as `yqn-gitstatics/.../scripts/
model_generator.py`), and gracefully falls back to local heuristics when no
cookie is configured.

Usage (run inside the repo containing processDefine.json):

    python process_edit.py [global-opts] <api_dir> <subcommand> [args...]

Global options
--------------

    --cookie COOKIE      Ops session cookie (default: $YQN_COMPOSER_COOKIE)
    --app-id APP_ID      Target business app id for Mapper lookup; usually the
                         app.id from the target module's application.properties
    --offline            Skip online lookup even if a cookie is configured

Subcommands
-----------

    list                 Overview of nodes, edges, and a mermaid preview.
    add-node             Add a new node (optionally inserted at a position).
    apply-flow           Insert many nodes from one JSON/YAML file (linear chain).
    remove-node          Delete a node; by default reconnects its predecessors
                         to its successors so the flow stays connected.
    connect              Add a single edge (A -> B).
    disconnect           Delete the edge A -> B.
    beautify-layout      Normalize node coordinates and edge polylines.
    set                  Modify fields of an existing node (key=value pairs).
    set-msg              Safely edit a msg node with MQ-model-aware validation.
    refresh-index        Re-fetch Mapper/method index from the ops API.
    list-mappers         Print Mapper classes known to the ops registry.
    list-msg-models      Print MQ message models known to the ops registry.
    list-methods         Print methods (and their parameters) of a Mapper.

Run `python process_edit.py <api_dir> <subcommand> -h` for command-specific
options. For `refresh-index` / `list-mappers` / `list-methods` you may pass any
dummy value as <api_dir> (e.g. '.').

Examples
--------

    # 1. Warm the Mapper index once (after logging in to ops.iyunquna.com, copy
    #    the `Cookie:` header out of a network panel request):
    export YQN_COMPOSER_COOKIE='lk=...; JSESSIONID=...'
    python process_edit.py . refresh-index

    # 2. See what is already there.
    python process_edit.py api_2416814859471872 list

    # 3. Add a new model node (objectId / methodType / returnType auto-populated
    #    from the ops API; falls back to heuristics offline).
    python process_edit.py api_2416814859471872 add-node \
        --type model --name 查询-asn单明细 \
        --mapper com.yqn.framework.composer.dao.AsnOrderItemMapper \
        --method selectByExample \
        --param example:com.yqn.framework.composer.domain.AsnOrderItemExample \
        --execute-script \
        --between Model_3OS Model_2BF

    # 4. Remove a node but keep the flow connected
    python process_edit.py api_2416814859471872 remove-node --id Model_7EK

    # 5. Search mappers / inspect methods (online index required)
    python process_edit.py . list-mappers --grep AsnOrder
    python process_edit.py . list-methods \
        --mapper com.yqn.framework.composer.dao.AsnOrderMapper
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import random
import re as _re
import string
import sys
import time
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


# --------------------------------------------------------------------------- #
# I/O
# --------------------------------------------------------------------------- #


def resolve_pd_path(api_dir: str) -> Path:
    p = Path(api_dir)
    if p.is_file() and p.name == "processDefine.json":
        return p
    if p.is_dir():
        pd = p / "processDefine.json"
        if pd.exists():
            return pd
    raise SystemExit(f"processDefine.json not found under: {api_dir}")


def load_pd(api_dir: str) -> tuple[Path, dict]:
    path = resolve_pd_path(api_dir)
    with path.open("r", encoding="utf-8") as f:
        return path, json.load(f)


def _dump_json(value: Any, indent: int = 4, level: int = 0) -> str:
    """JSON dump that matches the Jackson-like style used by the engine.

    Key differences vs `json.dumps(indent=4)`:
      - empty arrays become `[\\n<indent>]` (not `[]`)
      - empty objects become `{\\n<indent>}` (not `{}`)
    This keeps diffs clean when AI edits a processDefine.json produced by the
    Java side.
    """
    pad_inner = " " * (indent * (level + 1))
    pad_outer = " " * (indent * level)
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        if not value:
            return f"[\n{pad_outer}]"
        parts = [f"{pad_inner}{_dump_json(v, indent, level + 1)}" for v in value]
        return "[\n" + ",\n".join(parts) + f"\n{pad_outer}]"
    if isinstance(value, dict):
        if not value:
            return f"{{\n{pad_outer}}}"
        parts = []
        for k, v in value.items():
            key_str = json.dumps(str(k), ensure_ascii=False)
            parts.append(f"{pad_inner}{key_str}: {_dump_json(v, indent, level + 1)}")
        return "{\n" + ",\n".join(parts) + f"\n{pad_outer}}}"
    # Fallback for unexpected types (e.g. tuple) — coerce via standard json.
    return json.dumps(value, ensure_ascii=False)


# --------------------------------------------------------------------------- #
# Dry-run infrastructure
# --------------------------------------------------------------------------- #
# When `--dry-run` is passed at the top level, every write action
# (save_pd / rename-node's Java edits / login's cookie file write) prints a
# preview to stderr instead of touching the filesystem. This is a module-level
# switch because it needs to cross argparse boundaries — subparsers don't
# inherit global flags by default.

_DRY_RUN: bool = False


def _set_dry_run(enabled: bool) -> None:
    global _DRY_RUN
    _DRY_RUN = bool(enabled)


def is_dry_run() -> bool:
    return _DRY_RUN


def _print_diff(path: Path, old_text: str, new_text: str, *, label: str = "") -> None:
    """Emit a unified diff of a pending write to stderr."""
    import difflib
    rel = str(path)
    hdr_a = f"a/{rel}"
    hdr_b = f"b/{rel}"
    diff = difflib.unified_diff(
        old_text.splitlines(keepends=True),
        new_text.splitlines(keepends=True),
        fromfile=hdr_a,
        tofile=hdr_b,
        n=3,
    )
    tag = f"[dry-run{(' '+label) if label else ''}]"
    chunk = "".join(diff)
    if not chunk:
        print(f"{tag} (no changes) {rel}", file=sys.stderr)
        return
    print(f"{tag} would modify {rel}:", file=sys.stderr)
    sys.stderr.write(chunk)
    if not chunk.endswith("\n"):
        sys.stderr.write("\n")


def save_pd(path: Path, pd: dict) -> None:
    new_text = _dump_json(pd, indent=4, level=0) + "\n"
    if _DRY_RUN:
        old_text = path.read_text(encoding="utf-8") if path.exists() else ""
        _print_diff(path, old_text, new_text, label="processDefine.json")
        return
    with path.open("w", encoding="utf-8") as f:
        f.write(new_text)


# --------------------------------------------------------------------------- #
# Mapper / method online index
#
# Mirrors the approach of yqn-gitstatics/.../scripts/model_generator.py:
#   POST .../obj/mapper/list  -> [{"mapperClassName", "objectId", ...}]
#   POST .../obj/method/list  -> [{"methodName", "parameters", "executePlan",
#                                  "customMethodType", "returnType", ...}]
# These server-side fields are authoritative. We prefer them over the heuristic
# inference (_infer_method_type / _infer_return_type) whenever available.
# Results are cached on disk so the API is only called once per app-id session.
# --------------------------------------------------------------------------- #


DEFAULT_OPS_BASE_URL = "https://gw-ops.iyunquna.com/api/42080"
DEFAULT_APP_ID = "42081"


def _cache_root() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "yqn-composer"


def _default_cache_path(app_id: str) -> Path:
    return _cache_root() / f"mapper_index_{app_id}.json"


def _default_cookie_path() -> Path:
    """On-disk fallback for the session cookie.

    Priority used by `get_mapper_index()`: CLI `--cookie` > $YQN_COMPOSER_COOKIE
    > this file. Written by the `login` subcommand after a successful
    playwright-driven authentication.
    """
    return _cache_root() / "cookie.txt"


def _read_cookie_file() -> str | None:
    p = _default_cookie_path()
    if not p.exists():
        return None
    try:
        raw = p.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return raw or None


class MapperIndex:
    """Lazy, cached lookup for Mapper / method metadata from the ops API.

    The cache stores *everything we've ever fetched* on disk, keyed by app id,
    so subsequent invocations stay fully offline until the user runs
    `refresh-index` or deletes the cache file.

    If no cookie is configured (or the call fails), lookups return `None` and
    the caller should fall back to local heuristics. This keeps the tool usable
    offline / without credentials.
    """

    _MAPPER_LIST_PATH = "/obj/mapper/list"
    _METHOD_LIST_PATH = "/obj/method/list"
    # childProcess lookup lives on the same /api/42080 gateway as mappers (so
    # it reuses `self._base_url`) but requires a cookie AND the larger
    # header+model envelope.
    _PROCESS_LIST_PATH = "/process/list"
    _MQ_MODEL_LIST_PATH = "/mq/model/list"
    # api list (devops "应用列表 / 接口列表") lives on the same /api/42080 gateway,
    # requires a cookie + the header+model envelope, and is the authoritative way
    # to resolve a low-code gateway URL (e.g. "/api/call/cursor_detail_v1") to its
    # process.id when the local processDefine.json cannot be matched by name.
    _API_LIST_PATH = "/api/apiList"
    # integrate_api lookup lives under a different ops path (/api/42070/...),
    # so we use a dedicated base URL; the endpoint does NOT require a cookie.
    _INTEGRATE_API_BASE = "https://gw-ops.iyunquna.com/api/42070/yqn_integrate/bg/integrate_api/v2"
    _INTEGRATE_API_PATH = "/get_by_appid_name"

    # UA kept generic; no browser-fingerprint headers required (the gateway only
    # validates the session cookie in practice).
    _HEADERS_BASE = {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
        "User-Agent": "yqn-composer/process_edit (+stdlib)",
        "Origin": "https://ops.iyunquna.com",
        "Referer": "https://ops.iyunquna.com/",
    }

    def __init__(
        self,
        cookie: str | None = None,
        app_id: str = DEFAULT_APP_ID,
        base_url: str = DEFAULT_OPS_BASE_URL,
        cache_path: Path | None = None,
        timeout: int = 20,
        verbose: bool = False,
    ) -> None:
        # Cookie resolution precedence: explicit arg / CLI > env > disk cache.
        self._cookie = (
            cookie
            or os.environ.get("YQN_COMPOSER_COOKIE")
            or _read_cookie_file()
            or None
        )
        self._app_id = app_id
        self._base_url = base_url.rstrip("/")
        self._cache_path = cache_path or _default_cache_path(app_id)
        self._timeout = timeout
        self._verbose = verbose
        self._cache: dict = self._load_cache()
        # Track the online state for the current process so we only warn once.
        self._warned_no_cookie = False
        self._warned_http = False
        self._warned_ssl = False
        # Pre-seed the unverified switch from env var (useful inside CI where
        # the Python install lacks proper root CAs).
        self._ssl_noverify = os.environ.get("YQN_COMPOSER_SSL_NOVERIFY") == "1"

    # ---- cache I/O -------------------------------------------------------

    def _load_cache(self) -> dict:
        if self._cache_path.exists():
            try:
                with self._cache_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("app_id") == self._app_id:
                    return data
            except (OSError, json.JSONDecodeError):
                pass
        return {
            "app_id": self._app_id,
            "fetched_at": None,
            "mappers": [],
            "methods_by_object_id": {},
        }

    def _save_cache(self) -> None:
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        with self._cache_path.open("w", encoding="utf-8") as f:
            json.dump(self._cache, f, indent=2, ensure_ascii=False)

    # ---- HTTP ------------------------------------------------------------

    # A stable guid baked into the YQN request header envelope. The real
    # front-end generates a fresh one per tab; the backend doesn't seem to care
    # as long as it's well-formed. A fixed guid keeps requests cacheable.
    _ENVELOPE_GUID = "5a4bd207-fe53-4602-8024-22ed1664eb62"
    _ENVELOPE_X_SOURCE_APP_ID = "63008"
    @classmethod
    def _wrap_model(cls, model_body: dict, with_header: bool = False) -> dict:
        """Build a request envelope accepted by the ops gateway.

        Most endpoints just want `{"model": {...}}`. Some newer ones (e.g.
        `/process/list`) additionally require a `header` block with
        xSourceAppId/guid/lang/timezone; pass `with_header=True` for those.
        """
        body: dict[str, Any] = {"model": model_body}
        if with_header:
            body["header"] = {
                "xSourceAppId": cls._ENVELOPE_X_SOURCE_APP_ID,
                "guid": cls._ENVELOPE_GUID,
                "lang": "zh",
                "timezone": "Asia/Shanghai",
            }
        return body

    @classmethod
    def _wrap_mq_model_list(cls, app_id: str | int, keyword: str, page: int, size: int) -> dict:
        return {
            "header": {
                "xSourceAppId": cls._ENVELOPE_X_SOURCE_APP_ID,
                "guid": cls._ENVELOPE_GUID,
                "lang": "zh",
                "timezone": "Asia/Shanghai",
            },
            "model": {
                "appId": str(app_id),
                "categoryId": -1,
                "keyword": keyword,
                "page": page,
                "size": size,
            },
        }

    def _raw_post(self, url: str, body: dict, *, cookie: str | None = None) -> dict | None:
        """Low-level POST with automatic SSL fallback.

        `body` is serialized verbatim — callers are responsible for building
        the correct envelope (see `_wrap_model`).

        On `CERTIFICATE_VERIFY_FAILED` (common on macOS Pythons that don't ship
        system root CAs), transparently retries once with an unverified SSL
        context and warns the user. Users can pre-disable verification via
        env `YQN_COMPOSER_SSL_NOVERIFY=1`.

        Returns the parsed JSON payload on success; None on failure (with a
        one-shot warning printed to stderr).
        """
        data = json.dumps(body).encode("utf-8")

        def _do(ctx: ssl.SSLContext | None) -> dict:
            req = urllib.request.Request(url, data=data, method="POST")
            for k, v in self._HEADERS_BASE.items():
                req.add_header(k, v)
            if cookie:
                req.add_header("Cookie", cookie)
            with urllib.request.urlopen(req, timeout=self._timeout, context=ctx) as resp:
                return json.loads(resp.read().decode("utf-8"))

        contexts: list[ssl.SSLContext | None] = []
        if self._ssl_noverify:
            contexts.append(ssl._create_unverified_context())
        else:
            contexts.append(None)  # default verified context
            contexts.append(ssl._create_unverified_context())  # fallback

        last_exc: Exception | None = None
        for i, ctx in enumerate(contexts):
            try:
                return _do(ctx)
            except urllib.error.URLError as exc:
                last_exc = exc
                # Recognize cert failures so we can transparently fall back.
                reason = getattr(exc, "reason", None)
                msg = str(reason or exc)
                cert_fail = "CERTIFICATE_VERIFY_FAILED" in msg or "certificate verify failed" in msg
                if cert_fail and i + 1 < len(contexts):
                    if not self._warned_ssl:
                        print(
                            "[warn] system SSL cert verification failed; retrying with "
                            "unverified context (set YQN_COMPOSER_SSL_NOVERIFY=1 to skip "
                            "this warning, or install root CAs for this Python).",
                            file=sys.stderr,
                        )
                        self._warned_ssl = True
                    self._ssl_noverify = True  # stick with unverified for the rest of this process
                    continue
                break
            except (TimeoutError, json.JSONDecodeError) as exc:
                last_exc = exc
                break
        if not self._warned_http:
            print(f"[warn] HTTP call failed ({last_exc}); falling back.", file=sys.stderr)
            self._warned_http = True
        return None

    def _post(self, path: str, body: dict, *, with_header: bool = False) -> Any:
        if not self._cookie:
            if not self._warned_no_cookie:
                print(
                    "[warn] YQN_COMPOSER_COOKIE not set; online lookup disabled, "
                    "falling back to heuristics. "
                    "Set env YQN_COMPOSER_COOKIE (or pass --cookie) to enable authoritative lookups.",
                    file=sys.stderr,
                )
                self._warned_no_cookie = True
            return None
        url = self._base_url + path
        payload = self._raw_post(url, self._wrap_model(body, with_header=with_header), cookie=self._cookie)
        if payload is None:
            return None
        if not payload.get("success"):
            if not self._warned_http:
                print(
                    f"[warn] API {path} returned non-success: {payload.get('msg')!r}; "
                    "falling back.",
                    file=sys.stderr,
                )
                self._warned_http = True
            return None
        return payload.get("data")

    def _post_enveloped(self, path: str, envelope: dict) -> Any:
        if not self._cookie:
            if not self._warned_no_cookie:
                print(
                    "[warn] YQN_COMPOSER_COOKIE not set; online lookup disabled, "
                    "falling back to heuristics. "
                    "Set env YQN_COMPOSER_COOKIE (or pass --cookie) to enable authoritative lookups.",
                    file=sys.stderr,
                )
                self._warned_no_cookie = True
            return None
        url = self._base_url + path
        payload = self._raw_post(url, envelope, cookie=self._cookie)
        if payload is None:
            return None
        if not payload.get("success"):
            if not self._warned_http:
                print(
                    f"[warn] API {path} returned non-success: {payload.get('msg')!r}; "
                    "falling back.",
                    file=sys.stderr,
                )
                self._warned_http = True
            return None
        return payload.get("data")

    # ---- public ----------------------------------------------------------

    def _mapper_list(self, force: bool = False) -> list[dict]:
        if not force and self._cache.get("mappers"):
            return self._cache["mappers"]
        data = self._post(self._MAPPER_LIST_PATH, {"appId": self._app_id})
        if data is None:
            return self._cache.get("mappers") or []
        self._cache["mappers"] = data
        self._cache["fetched_at"] = int(time.time())
        self._save_cache()
        if self._verbose:
            print(f"[info] fetched {len(data)} mappers for appId={self._app_id}", file=sys.stderr)
        return data

    def _method_list(self, object_id: int, force: bool = False) -> list[dict]:
        cache = self._cache.setdefault("methods_by_object_id", {})
        key = str(object_id)
        if not force and key in cache:
            return cache[key]
        data = self._post(self._METHOD_LIST_PATH, {"id": object_id, "appId": self._app_id})
        if data is None:
            return cache.get(key) or []
        cache[key] = data
        self._save_cache()
        if self._verbose:
            print(
                f"[info] fetched {len(data)} methods for objectId={object_id}",
                file=sys.stderr,
            )
        return data

    def find_mapper(self, class_full_name: str) -> dict | None:
        for m in self._mapper_list():
            if m.get("mapperClassName") == class_full_name:
                return m
        return None

    def find_method(self, class_full_name: str, method_name: str) -> dict | None:
        mapper = self.find_mapper(class_full_name)
        if not mapper or mapper.get("objectId") is None:
            return None
        for m in self._method_list(int(mapper["objectId"])):
            if m.get("methodName") == method_name:
                return m
        return None

    def lookup_model(self, class_full_name: str, method_name: str) -> dict | None:
        """Return merged info for a (mapper, method) pair, or None if unknown.

        Keys: objectId, methodType, returnType, parameters, entityCode.
        """
        mapper = self.find_mapper(class_full_name)
        if not mapper or mapper.get("objectId") is None:
            return None
        method = self.find_method(class_full_name, method_name)
        if not method:
            return None
        ep = method.get("executePlan") or {}
        return {
            "objectId": int(mapper["objectId"]),
            "methodType": method.get("customMethodType"),
            "returnType": method.get("returnType"),
            "parameters": method.get("parameters") or [],
            "entityCode": ep.get("entityCode"),
        }

    # ---- integrate_api (serviceTask) -----------------------------------

    def _post_no_auth(self, url: str, body: dict) -> dict | None:
        """POST to a public-ish ops endpoint that doesn't need a cookie.

        Returns the `data` payload or None on failure. Failures are logged once
        per process so callers can fall back to heuristic / manual mode.
        """
        payload = self._raw_post(url, self._wrap_model(body), cookie=None)
        if payload is None:
            return None
        if not payload.get("success"):
            if not self._warned_http:
                print(
                    f"[warn] integrate_api returned non-success: {payload.get('msg')!r}",
                    file=sys.stderr,
                )
                self._warned_http = True
            return None
        return payload.get("data")

    def lookup_integrate_api(self, app_id: str | int, api_name: str) -> dict | None:
        """Fetch (and cache) the integrate_api record for (appId, apiName).

        Keeps cached responses under `cache["integrate_apis"][appId][apiName]`.
        Uses the public `/yqn_integrate/bg/integrate_api/v2/get_by_appid_name`
        endpoint which does NOT require auth.
        """
        app_id_str = str(app_id)
        cache = self._cache.setdefault("integrate_apis", {})
        by_app = cache.setdefault(app_id_str, {})
        if api_name in by_app:
            return by_app[api_name]
        url = self._INTEGRATE_API_BASE + self._INTEGRATE_API_PATH
        data = self._post_no_auth(url, {"appId": app_id_str, "apiName": api_name})
        if not data:
            return None
        by_app[api_name] = data
        self._save_cache()
        if self._verbose:
            print(f"[info] fetched integrate_api: appId={app_id_str}, apiName={api_name!r}",
                  file=sys.stderr)
        return data

    # ---- child-process (childProcess) ----------------------------------

    def list_child_processes(
        self,
        host_app_id: str | int,
        keyword: str = "",
        page: int = 1,
        size: int = 50,
        *,
        force: bool = False,
    ) -> list[dict]:
        """Query `/process/list` for sub-processes in `host_app_id`.

        Results are cached by (host_app_id, keyword). A blank keyword returns
        the first page of every process in that app.

        Returns a list of dicts. Each record typically has at least `id`,
        `name`, `categoryId`, `code`. Fields beyond that are preserved as-is so
        later builders can opportunistically pick up requestType/responseType
        if the server returns them.
        """
        host_app_id_str = str(host_app_id)
        cache = self._cache.setdefault("child_processes", {})
        by_app = cache.setdefault(host_app_id_str, {})
        cache_key = f"kw={keyword}|page={page}|size={size}"
        if not force and cache_key in by_app:
            return by_app[cache_key]
        model_body = {
            "appId": host_app_id_str,
            "categoryId": -1,
            "isShowMyChanged": 0,
            "keyword": keyword,
            "page": page,
            "size": size,
        }
        data = self._post(self._PROCESS_LIST_PATH, model_body, with_header=True)
        if data is None:
            return by_app.get(cache_key) or []
        # Gateway may return either a raw list or a paginated envelope like
        # {content:[...], total:N, page:1}. Be liberal in what we accept.
        if isinstance(data, dict):
            items = data.get("content") or data.get("list") or data.get("records") or []
        elif isinstance(data, list):
            items = data
        else:
            items = []
        by_app[cache_key] = items
        self._save_cache()
        if self._verbose:
            print(
                f"[info] fetched {len(items)} child processes for "
                f"hostAppId={host_app_id_str}, keyword={keyword!r}",
                file=sys.stderr,
            )
        return items

    def find_child_process(self, host_app_id: str | int, process_name: str) -> dict | None:
        """Find one sub-process by *exact* name OR *exact* code.

        Server-side /process/list does a fuzzy keyword match. We then filter
        locally for an exact hit on `processName` (display name) or `code`
        (stable identifier); if no exact match and only one candidate came
        back, we accept it.
        """
        candidates = self.list_child_processes(host_app_id, keyword=process_name)
        # Exact match on processName, name, or code (in that order of preference).
        for c in candidates:
            if (c.get("processName") or "") == process_name:
                return c
            if (c.get("name") or "") == process_name:
                return c
            if (c.get("code") or "") == process_name:
                return c
        # Fallback: unique keyword match
        if len(candidates) == 1:
            return candidates[0]
        return None

    # ---- api list (URL -> process.id) ----------------------------------

    @staticmethod
    def _api_record_paths(item: dict) -> list[str]:
        """Collect every path/url-ish string from an apiList record.

        The gateway is inconsistent about field names across apps, so we look
        at all the usual suspects and let the caller match against them.
        """
        keys = ("path", "url", "apiPath", "apiUrl", "requestPath", "fullPath", "code")
        out: list[str] = []
        for k in keys:
            v = item.get(k)
            if isinstance(v, str) and v:
                out.append(v)
        return out

    def list_apis(
        self,
        app_id: str | int,
        keyword: str = "",
        page: int = 1,
        size: int = 20,
        *,
        force: bool = False,
    ) -> list[dict]:
        """Query `/api/apiList` for low-code APIs in `app_id`.

        `keyword` does a server-side fuzzy match; pass the gateway URL tail
        (e.g. "/api/call/cursor_detail_v1") to find the API behind a URL.
        Results are cached by (app_id, keyword). Each record typically carries
        at least `id` (= process.id), a name, and a path/url field.
        """
        app_id_str = str(app_id)
        cache = self._cache.setdefault("apis", {})
        by_app = cache.setdefault(app_id_str, {})
        cache_key = f"kw={keyword}|page={page}|size={size}"
        if not force and cache_key in by_app:
            return by_app[cache_key]
        model_body = {
            "appId": app_id_str,
            "categoryId": -1,
            "isShowMyChanged": 0,
            "keyword": keyword,
            "page": page,
            "size": size,
        }
        data = self._post(self._API_LIST_PATH, model_body, with_header=True)
        if data is None:
            return by_app.get(cache_key) or []
        if isinstance(data, dict):
            items = data.get("content") or data.get("list") or data.get("records") or []
        elif isinstance(data, list):
            items = data
        else:
            items = []
        by_app[cache_key] = items
        self._save_cache()
        if self._verbose:
            print(
                f"[info] fetched {len(items)} apis for appId={app_id_str}, keyword={keyword!r}",
                file=sys.stderr,
            )
        return items

    def find_api_by_url(self, app_id: str | int, url: str) -> dict | None:
        """Resolve a gateway URL (or its tail) to a single apiList record.

        Strategy: search with the URL as keyword, then prefer a candidate whose
        path/url field exactly equals or ends with the URL tail. If no exact hit
        but only one candidate came back, accept it.
        """
        keyword = url.strip()
        # The server matches on the registered path; the front-end URL often
        # carries an "/api/<appId>" prefix and "/api/call/<service>" segment.
        # Try the full string first, then progressively shorter tails.
        tails = [keyword]
        if "/api/call/" in keyword:
            tails.append("/api/call/" + keyword.split("/api/call/", 1)[1])
        tails.append(keyword.rstrip("/").rsplit("/", 1)[-1])  # last segment
        seen: list[dict] = []
        for kw in dict.fromkeys(t for t in tails if t):
            candidates = self.list_apis(app_id, keyword=kw)
            if not candidates:
                continue
            seen = candidates
            for c in candidates:
                for p in self._api_record_paths(c):
                    if p == keyword or p.endswith(keyword) or keyword.endswith(p):
                        return c
            if len(candidates) == 1:
                return candidates[0]
        return None

    # ---- msg (MQ model) -------------------------------------------------

    @staticmethod
    def _normalize_msg_model_record(item: dict) -> dict:
        out = dict(item)
        if out.get("modelId") is None and out.get("id") is not None:
            out["modelId"] = out.get("id")
        if not out.get("modelName"):
            out["modelName"] = out.get("description") or out.get("name")
        if not out.get("connection"):
            out["connection"] = out.get("mqConnection")
        if not out.get("exchange"):
            out["exchange"] = out.get("exchangeName")
        return out

    def list_msg_models(
        self,
        host_app_id: str | int,
        keyword: str = "",
        page: int = 1,
        size: int = 20,
        *,
        force: bool = False,
    ) -> list[dict]:
        host_app_id_str = str(host_app_id)
        cache = self._cache.setdefault("msg_models", {})
        by_app = cache.setdefault(host_app_id_str, {})
        cache_key = f"kw={keyword}|page={page}|size={size}"
        if not force and cache_key in by_app:
            cached = by_app[cache_key] or []
            normalized = [
                self._normalize_msg_model_record(it)
                for it in cached
                if isinstance(it, dict)
            ]
            by_app[cache_key] = normalized
            return normalized
        envelope = self._wrap_mq_model_list(host_app_id_str, keyword, page, size)
        data = self._post_enveloped(self._MQ_MODEL_LIST_PATH, envelope)
        if data is None:
            return by_app.get(cache_key) or []
        if isinstance(data, dict):
            items = data.get("content") or data.get("list") or data.get("records") or []
        elif isinstance(data, list):
            items = data
        else:
            items = []
        items = [
            self._normalize_msg_model_record(it)
            for it in items
            if isinstance(it, dict)
        ]
        by_app[cache_key] = items
        self._save_cache()
        if self._verbose:
            print(
                f"[info] fetched {len(items)} msg models for "
                f"hostAppId={host_app_id_str}, keyword={keyword!r}",
                file=sys.stderr,
            )
        return items

    def find_msg_model(self, host_app_id: str | int, model_name: str) -> dict | None:
        candidates = self.list_msg_models(host_app_id, keyword=model_name)
        for c in candidates:
            if (c.get("modelName") or "") == model_name:
                return c
            if (c.get("name") or "") == model_name:
                return c
            if (c.get("description") or "") == model_name:
                return c
        if len(candidates) == 1:
            return candidates[0]
        return None

    def list_available_mappers(self) -> list[str]:
        return sorted(
            (m.get("mapperClassName") or "") for m in self._mapper_list() if m.get("mapperClassName")
        )

    def list_available_methods(self, class_full_name: str) -> list[str]:
        mapper = self.find_mapper(class_full_name)
        if not mapper:
            return []
        return sorted(
            (m.get("methodName") or "") for m in self._method_list(int(mapper["objectId"]))
            if m.get("methodName")
        )

    def refresh(self) -> tuple[int, int]:
        """Clear the cache and re-fetch everything. Returns (mappers, methods)."""
        self._cache = {
            "app_id": self._app_id,
            "fetched_at": None,
            "mappers": [],
            "methods_by_object_id": {},
        }
        mappers = self._mapper_list(force=True)
        total_methods = 0
        for m in mappers:
            oid = m.get("objectId")
            if oid is None:
                continue
            total_methods += len(self._method_list(int(oid), force=True))
        return len(mappers), total_methods


# Global index instance, built lazily from CLI flags / environment.
_MAPPER_INDEX: MapperIndex | None = None


def get_mapper_index(args: argparse.Namespace | None = None) -> MapperIndex:
    global _MAPPER_INDEX
    if _MAPPER_INDEX is not None:
        return _MAPPER_INDEX
    cookie = None
    app_id = DEFAULT_APP_ID
    base_url = os.environ.get("YQN_COMPOSER_BASE_URL") or DEFAULT_OPS_BASE_URL
    if args is not None:
        cookie = getattr(args, "cookie", None) or cookie
        app_id = getattr(args, "app_id", None) or os.environ.get("YQN_COMPOSER_APP_ID") or app_id
        if getattr(args, "offline", False):
            cookie = None  # force heuristic path
    else:
        app_id = os.environ.get("YQN_COMPOSER_APP_ID") or app_id
    _MAPPER_INDEX = MapperIndex(cookie=cookie, app_id=app_id, base_url=base_url)
    return _MAPPER_INDEX


# --------------------------------------------------------------------------- #
# ID allocation
# --------------------------------------------------------------------------- #


def _collect_existing_ids(pd: dict) -> tuple[set[str], set[str], set[int]]:
    node_ids: set[str] = {n["id"] for n in pd.get("nodes", [])}
    edge_ids: set[str] = {ln["id"] for ln in pd.get("lines", []) if ln.get("id")}
    script_ids: set[int] = set()
    for n in pd.get("nodes", []):
        for key in ("scriptId", "executeScriptId", "assertScriptId", "inputScriptId"):
            v = n.get(key)
            if isinstance(v, int):
                script_ids.add(v)
        for v in (n.get("inputScriptIds") or {}).values():
            if isinstance(v, int):
                script_ids.add(v)
        for pbt in n.get("parameterBulidTypes") or []:
            v = pbt.get("input")
            if isinstance(v, int):
                script_ids.add(v)
    return node_ids, edge_ids, script_ids


_NODE_ID_PREFIX = {
    "startEvent": "StartEvent",
    "endEvent": "Event",
    "model": "Model",
    "assembleTask": "Script",
    "dslAssembleTask": "Script",
    "serviceTask": "ServiceTask",
    "generalDataQueryService": "GeneralDataQueryService",
    "es": "ES",
    "childProcess": "ChildProcess",
    "fileService": "FileService",
    "parallelGatewayV2": "parallelGatewayV2",
    "parallelGateway": "parallelGateway",
    "complexGateway": "ComplexGateway",
    "exclusiveGatewayV2": "exclusiveGatewayV2",
    "exclusiveGateway": "exclusiveGateway",
    "validTask": "ValidTask",
    "msg": "Msg",
    "lock": "Lock",
    "unlock": "Unlock",
    "loop": "Loop",
    "break": "Break",
    "continue": "Continue",
    "transactionBegin": "TransactionBegin",
    "transactionCommit": "TransactionCommit",
    "catchStarted": "CatchStarted",
    "catchEnded": "CatchEnded",
    "textAnnotation": "TextAnnotation",
}


def gen_node_id(node_type: str, existing: set[str]) -> str:
    prefix = _NODE_ID_PREFIX.get(node_type, node_type)
    # Event-ish node types follow the bpmn.io convention: 7 lowercase alnum.
    if node_type in ("startEvent", "endEvent", "catchStarted", "catchEnded"):
        alphabet = string.ascii_lowercase + string.digits
        width = 7
    elif node_type in (
        "parallelGatewayV2",
        "parallelGateway",
        "complexGateway",
        "exclusiveGatewayV2",
        "exclusiveGateway",
    ):
        alphabet = string.ascii_lowercase + string.digits
        width = 5
    else:
        # Business nodes: 1 digit + 2 uppercase letters, e.g. "Model_2BF".
        alphabet = None  # handled below
        width = 3

    for _ in range(500):
        if alphabet is None:
            suffix = random.choice(string.digits) + "".join(
                random.choices(string.ascii_uppercase, k=2)
            )
        else:
            suffix = "".join(random.choices(alphabet, k=width))
        candidate = f"{prefix}_{suffix}"
        if candidate not in existing:
            return candidate
    raise RuntimeError(f"Failed to allocate unique node id for type={node_type}")


def gen_edge_id(existing: set[str]) -> str:
    alphabet = string.ascii_lowercase + string.digits
    for _ in range(500):
        candidate = "Flow_" + "".join(random.choices(alphabet, k=7))
        if candidate not in existing:
            return candidate
    raise RuntimeError("Failed to allocate unique edge id")


# Snowflake layout calibrated to match the real YQN ops-assigned scriptIds
# (e.g. 2416944952429568 — 52 bits, 16 decimal digits).
# Epoch is Twitter's classic 2015-01-01 UTC; ms-offset today is ~38-39 bits and
# shifting by 12 low-random bits yields a ~51-bit id which always renders as
# 16 decimal digits (2^50 ~ 1.12e15 > 1e15). This keeps AI-generated ids
# visually indistinguishable from platform-issued ones.
_SNOWFLAKE_EPOCH_MS = 1420070400000  # 2015-01-01 UTC
_SNOWFLAKE_RAND_BITS = 12


def gen_script_id(existing: set[int]) -> int:
    """Return a snowflake-ish 16-digit long id, unique within the process."""
    for _ in range(500):
        ts = int(time.time() * 1000) - _SNOWFLAKE_EPOCH_MS
        if ts < 0:
            ts = 0  # clock skew / pre-epoch systems — fall back to 0
        rnd = random.getrandbits(_SNOWFLAKE_RAND_BITS)
        candidate = (ts << _SNOWFLAKE_RAND_BITS) | rnd
        if candidate not in existing:
            existing.add(candidate)
            return candidate
    raise RuntimeError("Failed to allocate unique script id")


# --------------------------------------------------------------------------- #
# Graph helpers
# --------------------------------------------------------------------------- #


def nodes_by_id(pd: dict) -> dict[str, dict]:
    return {n["id"]: n for n in pd.get("nodes", [])}


def find_node(pd: dict, node_id: str) -> dict:
    for n in pd.get("nodes", []):
        if n["id"] == node_id:
            return n
    raise SystemExit(f"Node not found: {node_id}")


def out_edges(pd: dict, node_id: str) -> list[dict]:
    return [ln for ln in pd.get("lines", []) if ln.get("sourceRef") == node_id]


def in_edges(pd: dict, node_id: str) -> list[dict]:
    return [ln for ln in pd.get("lines", []) if ln.get("targetRef") == node_id]


def find_edge(pd: dict, src: str, tgt: str) -> dict | None:
    for ln in pd.get("lines", []):
        if ln.get("sourceRef") == src and ln.get("targetRef") == tgt:
            return ln
    return None


# --------------------------------------------------------------------------- #
# Choice value helpers (for connect / validate)
# --------------------------------------------------------------------------- #


# Node types whose outgoing edges carry a `choiceValue` picked from a fixed set.
_FIXED_CHOICE_VALUES: dict[str, list[str]] = {
    "catchStarted": ["try", "catch", "finally"],
    "loop": ["next", "end"],
}

_GATEWAY_TYPES_FOR_CHOICE = {
    "parallelGatewayV2",
    "parallelGateway",
    "exclusiveGatewayV2",
    "exclusiveGateway",
}


def _parse_choice_value_def(node: dict) -> list[str]:
    """Return the list of `value` strings declared in the node's choiceValueDef.

    `choiceValueDef` is stored as a *JSON-encoded string*; missing / malformed
    definitions yield an empty list.
    """
    raw = node.get("choiceValueDef")
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return []
    out: list[str] = []
    for item in parsed if isinstance(parsed, list) else []:
        if isinstance(item, dict) and item.get("value") is not None:
            out.append(str(item["value"]))
    return out


# --------------------------------------------------------------------------- #
# Schema (req.json / resp.json) infrastructure
#
# A YQN API directory ships four artifacts per side:
#   req/req.json          <- JSON Schema, the source of truth
#   req/req_jdefine.json  <- list of Java class names to generate, e.g.
#                           ["RequestModel"] or ["SkuLot","SkuInfoVO",...]
#   req/RequestModel.java <- top-level POJO regenerated from req.json
#   req/<Other>.java      <- subtype POJOs for inline nested objects
#
# We edit req.json (the schema) and then regenerate every .java + the
# _jdefine.json list. External types (those with `existingJavaType`) are
# referenced but never generated.
# --------------------------------------------------------------------------- #


_JAVA_TYPE_BY_PRIMITIVE = {
    "long": "java.lang.Long",
    "string": "java.lang.String",
    "integer": "java.lang.Integer",
    "int": "java.lang.Integer",
    "boolean": "java.lang.Boolean",
    "bool": "java.lang.Boolean",
    "number": "java.math.BigDecimal",
    "decimal": "java.math.BigDecimal",
}


# Primitive json-schema `type` keywords the engine expects verbatim. We map
# the CLI-friendly shorthand onto these.
_PRIMITIVE_SCHEMA_TYPES = {
    "long": "long",
    "string": "string",
    "integer": "integer",
    "int": "integer",
    "boolean": "boolean",
    "bool": "boolean",
    "number": "number",
    "decimal": "number",
}


def _parse_type_spec(spec: str) -> dict:
    """Translate a CLI `--type` shorthand into a JSON-schema property fragment.

    Supported forms:
      long / string / integer / boolean / number / decimal
      list<primitive>                          -> array of primitive
      list<com.some.FQN>                       -> array of external class
      list<LocalClassName>                     -> array of a sibling subtype
      com.some.FQN / cn.hutool.core.xxx.ClassY -> external class
      LocalClassName (with dot-free name)      -> reserved for same-schema subtype
    """
    spec = (spec or "").strip()
    if not spec:
        raise SystemExit("--type is required")

    # list<T>
    if spec.lower().startswith("list<") and spec.endswith(">"):
        inner = spec[len("list<"):-1].strip()
        item = _parse_type_spec(inner)
        # Compute the outer list's javaType
        inner_java = item.get("javaType") or item.get("existingJavaType")
        if not inner_java:
            raise SystemExit(f"cannot resolve list element type from {inner!r}")
        return {
            "type": "array",
            "items": item,
            "javaType": f"java.util.List<{inner_java}>",
        }

    lower = spec.lower()
    if lower in _PRIMITIVE_SCHEMA_TYPES:
        return {
            "type": _PRIMITIVE_SCHEMA_TYPES[lower],
            "javaType": _JAVA_TYPE_BY_PRIMITIVE[lower],
        }

    # Fully-qualified class name (heuristic: has a dot and looks like Java pkg)
    if "." in spec and _re.match(r"^[a-zA-Z_][\w.]*$", spec):
        return {
            "type": "object",
            # `properties` is deliberately omitted — the engine & codegen only
            # need `javaType` / `existingJavaType` for external classes.
            "javaType": spec,
            "existingJavaType": spec,
            "isPublicClass": True,
        }

    # A bare identifier — treat as a same-schema local subtype reference.
    # We emit just the javaType; if the subtype isn't defined yet elsewhere in
    # the schema, the Java generator will still compile (as long as the user
    # adds that class via another schema-add-field call).
    if _re.match(r"^[A-Z][A-Za-z0-9_]*$", spec):
        return {
            "type": "object",
            "javaType": spec,
            "required": [],
        }

    raise SystemExit(
        f"unrecognized --type {spec!r}. "
        f"Use one of: long/string/integer/boolean/number, "
        f"list<T>, or a fully-qualified Java class name."
    )


def _load_schema(api_dir_str: str, side: str) -> tuple[Path, Path, dict, list]:
    """Return (schema_path, jdefine_path, schema, jdefine)."""
    if side not in ("req", "resp"):
        raise SystemExit(f"--in must be 'req' or 'resp', got {side!r}")
    api_dir = Path(api_dir_str)
    if api_dir.is_file() and api_dir.name == "processDefine.json":
        api_dir = api_dir.parent
    schema_file = api_dir / side / f"{side}.json"
    jdefine_file = api_dir / side / f"{side}_jdefine.json"
    if not schema_file.exists():
        raise SystemExit(f"{schema_file} not found — is this a valid api_* directory?")
    with schema_file.open("r", encoding="utf-8") as f:
        schema = json.load(f)
    jdefine: list = []
    if jdefine_file.exists():
        with jdefine_file.open("r", encoding="utf-8") as f:
            jdefine = json.load(f)
    return schema_file, jdefine_file, schema, jdefine


def _jackson_style_dump(value: Any, indent: int = 2, level: int = 0) -> str:
    """Serialize a JSON-like value in Jackson's `writerWithDefaultPrettyPrinter`
    style used by the engine for req.json / resp.json.

    Key differences vs stock `json.dumps(indent=2)`:
      - KV separator is `" : "` (space both sides of the colon)
      - Empty arrays serialize as `[ ]` (single space), not `[]`
    Trailing newline is appended by the caller.
    """
    pad_outer = " " * (indent * level)
    pad_inner = " " * (indent * (level + 1))
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        if not value:
            return "[ ]"
        # Jackson's pretty-printer keeps arrays-of-primitives inline (e.g.
        # `[ "id" ]`) but expands arrays containing objects/arrays.
        all_scalar = all(
            not isinstance(v, (dict, list)) for v in value
        )
        if all_scalar:
            inline_parts = [_jackson_style_dump(v, indent, level + 1) for v in value]
            return "[ " + ", ".join(inline_parts) + " ]"
        parts = [f"{pad_inner}{_jackson_style_dump(v, indent, level + 1)}" for v in value]
        return "[\n" + ",\n".join(parts) + f"\n{pad_outer}]"
    if isinstance(value, dict):
        if not value:
            return "{ }"
        parts = []
        for k, v in value.items():
            key_str = json.dumps(str(k), ensure_ascii=False)
            parts.append(f"{pad_inner}{key_str} : {_jackson_style_dump(v, indent, level + 1)}")
        return "{\n" + ",\n".join(parts) + f"\n{pad_outer}}}"
    return json.dumps(value, ensure_ascii=False)


def _save_schema(path: Path, schema: dict) -> None:
    """Persist a JSON Schema byte-identical to engine-emitted style."""
    text = _jackson_style_dump(schema, indent=2, level=0)
    if is_dry_run():
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        _print_diff(path, old, text, label=path.name)
        return
    path.write_text(text, encoding="utf-8")


def _save_jdefine(path: Path, names: list[str]) -> None:
    # Match the engine-emitted format: compact, no spaces, NO trailing newline.
    text = json.dumps(names, ensure_ascii=False, separators=(",", ":"))
    if is_dry_run():
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        _print_diff(path, old, text, label=path.name)
        return
    path.write_text(text, encoding="utf-8")


def _find_class_props(schema: dict, class_name: str | None) -> dict:
    """Locate the `properties` dict for a given javaType (subtype) in the schema.

    When class_name is None (or matches the top-level javaType), returns the
    schema's own `properties`. Otherwise recursively searches for an inline
    nested object whose javaType equals `class_name`, and returns its
    `properties` dict (creating an empty one if missing).

    Raises SystemExit if the class isn't found.
    """
    # Top-level shortcut.
    if class_name is None:
        return schema.setdefault("properties", {})

    def _walk(node: Any) -> dict | None:
        if not isinstance(node, dict):
            return None
        jt = node.get("javaType")
        # Only match *inline* subtypes (has properties or is declared here).
        # `existingJavaType` means external — we don't generate it and can't
        # edit it here.
        if jt == class_name and not node.get("existingJavaType"):
            return node.setdefault("properties", {})
        # Recurse into properties and items.
        for v in (node.get("properties") or {}).values():
            got = _walk(v)
            if got is not None:
                return got
        items = node.get("items")
        if items is not None:
            got = _walk(items)
            if got is not None:
                return got
        return None

    # Is class_name the outermost javaType?
    if schema.get("javaType") == class_name and not schema.get("existingJavaType"):
        return schema.setdefault("properties", {})

    hit = _walk(schema)
    if hit is None:
        raise SystemExit(
            f"class {class_name!r} not found in schema. "
            f"Use `schema-list` to see the existing class hierarchy. "
            f"(If you want to add a new subtype, define its containing field "
            f"with --type <className> first, then populate it with follow-up "
            f"schema-add-field --class <className> calls.)"
        )
    return hit


def _find_class_node(schema: dict, class_name: str) -> dict | None:
    """Like _find_class_props but returns the whole object node, or None."""
    if schema.get("javaType") == class_name:
        return schema

    def _walk(node: Any) -> dict | None:
        if not isinstance(node, dict):
            return None
        if node.get("javaType") == class_name and not node.get("existingJavaType"):
            return node
        for v in (node.get("properties") or {}).values():
            got = _walk(v)
            if got is not None:
                return got
        items = node.get("items")
        if items is not None:
            got = _walk(items)
            if got is not None:
                return got
        return None

    return _walk(schema)


def _required_list_for(schema: dict, class_name: str | None) -> list:
    """Return (and create if necessary) the `required: []` array for the target class."""
    if class_name is None:
        return schema.setdefault("required", [])
    node = _find_class_node(schema, class_name)
    if node is None:
        raise SystemExit(f"class {class_name!r} not found in schema")
    return node.setdefault("required", [])


def _schema_root_class_name(schema: dict, side: str) -> str:
    """Return the top-level class name, defaulting to RequestModel / ResponseModel."""
    return schema.get("javaType") or ("RequestModel" if side == "req" else "ResponseModel")


def valid_edge_choice_values(source_node: dict) -> list[str] | None:
    """Return the allowed `choiceValue` literals for edges leaving `source_node`.

    Returns:
        - A list of allowed values when the source node's type constrains them
          (e.g. gateways, catchStarted, loop).
        - `None` when the source type doesn't prescribe a choice set (plain
          sequenceFlow from a Model / ServiceTask / etc. — any value is fine,
          typically there is no choiceValue at all).
    """
    t = source_node.get("type")
    if t in _FIXED_CHOICE_VALUES:
        return list(_FIXED_CHOICE_VALUES[t])
    if t in _GATEWAY_TYPES_FOR_CHOICE:
        return _parse_choice_value_def(source_node)
    return None


# --------------------------------------------------------------------------- #
# Diagram / layout
# --------------------------------------------------------------------------- #

_NODE_W = 100
_NODE_H = 80
_EVENT_W = 36
_EVENT_H = 36
_GW_W = 50
_GW_H = 50
_Y_STEP = 140
_X_STEP = 220
_CENTER_X = 610


def _default_size(node_type: str) -> tuple[int, int]:
    if node_type in ("startEvent", "endEvent", "catchStarted", "catchEnded"):
        return _EVENT_W, _EVENT_H
    if node_type in (
        "parallelGatewayV2",
        "parallelGateway",
        "complexGateway",
        "exclusiveGatewayV2",
        "exclusiveGateway",
    ):
        return _GW_W, _GW_H
    return _NODE_W, _NODE_H


def _diagram_str(x: float, y: float, w: int, h: int) -> dict[str, str]:
    return {"x": str(int(round(x))), "y": str(int(round(y))), "width": str(w), "height": str(h)}


def _node_center(node: dict) -> tuple[float, float]:
    d = node.get("diagram") or {}
    try:
        x = float(d.get("x", 600))
        y = float(d.get("y", 0))
        w = float(d.get("width", _NODE_W))
        h = float(d.get("height", _NODE_H))
    except (TypeError, ValueError):
        return 600.0, 0.0
    return x + w / 2, y + h / 2


def _node_xy(node: dict) -> tuple[float, float]:
    d = node.get("diagram") or {}
    try:
        return float(d.get("x", 600)), float(d.get("y", 0))
    except (TypeError, ValueError):
        return 600.0, 0.0


def _max_y(pd: dict) -> float:
    ys = []
    for n in pd.get("nodes", []):
        try:
            ys.append(float((n.get("diagram") or {}).get("y", 0)))
        except (TypeError, ValueError):
            continue
    return max(ys) if ys else 0.0


def compute_node_diagram(
    pd: dict,
    node_type: str,
    anchor_after: str | None = None,
    anchor_before: str | None = None,
    between: tuple[str, str] | None = None,
) -> dict[str, str]:
    w, h = _default_size(node_type)
    if between:
        a = find_node(pd, between[0])
        b = find_node(pd, between[1])
        ax, ay = _node_xy(a)
        bx, by = _node_xy(b)
        x = (ax + bx) / 2
        y = (ay + by) / 2
        return _diagram_str(x, y, w, h)
    if anchor_after:
        a = find_node(pd, anchor_after)
        ax, ay = _node_xy(a)
        return _diagram_str(ax, ay + _Y_STEP, w, h)
    if anchor_before:
        b = find_node(pd, anchor_before)
        bx, by = _node_xy(b)
        return _diagram_str(bx, by - _Y_STEP, w, h)
    return _diagram_str(600, _max_y(pd) + _Y_STEP, w, h)


def _rect_of(node: dict) -> tuple[float, float, float, float] | None:
    d = node.get("diagram") or {}
    try:
        x = float(d.get("x", 0))
        y = float(d.get("y", 0))
        w = float(d.get("width", _NODE_W))
        h = float(d.get("height", _NODE_H))
    except (TypeError, ValueError):
        return None
    return x, y, w, h


def _rects_overlap(a: dict, b: dict) -> bool:
    ra = _rect_of(a)
    rb = _rect_of(b)
    if ra is None or rb is None:
        return False
    ax, ay, aw, ah = ra
    bx, by, bw, bh = rb
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def _shift_node_y(node: dict, dy: float) -> None:
    d = node.setdefault("diagram", {})
    try:
        y = float(d.get("y", 0))
    except (TypeError, ValueError):
        return
    d["y"] = str(int(round(y + dy)))


def _set_node_pos(node: dict, x: float, y: float) -> None:
    d = node.setdefault("diagram", {})
    _, _, w, h = (_rect_of(node) or (0.0, 0.0, *_default_size(node.get("type", ""))))
    d["x"] = str(int(round(x)))
    d["y"] = str(int(round(y)))
    d["width"] = str(int(round(w)))
    d["height"] = str(int(round(h)))


def _resolve_overlaps(pd: dict, new_id: str) -> set[str]:
    """After inserting `new_id`, if its bounding box overlaps any existing node,
    push the overlapping node and every node with y >= its y downward by
    _Y_STEP. Iterate a few times in case the shift creates a new collision.

    Returns the set of node ids that were moved (never includes new_id).
    """
    new_node = find_node(pd, new_id)
    moved: set[str] = set()
    for _ in range(8):
        colliders: list[dict] = []
        for n in pd.get("nodes", []):
            if n.get("id") == new_id:
                continue
            if _rects_overlap(n, new_node):
                colliders.append(n)
        if not colliders:
            break
        try:
            threshold = min(float((c.get("diagram") or {}).get("y", 0)) for c in colliders)
        except (TypeError, ValueError):
            break
        for n in pd.get("nodes", []):
            if n.get("id") == new_id:
                continue
            d = n.get("diagram") or {}
            try:
                y = float(d.get("y", 0))
            except (TypeError, ValueError):
                continue
            if y >= threshold - 0.01:
                _shift_node_y(n, _Y_STEP)
                moved.add(n["id"])
    return moved


def _recompute_edges_touching(pd: dict, node_ids: set[str]) -> None:
    """Rewrite the `diagram` polyline of every edge whose sourceRef/targetRef
    is in `node_ids`."""
    if not node_ids:
        return
    for e in pd.get("lines", []):
        s = e.get("sourceRef")
        t = e.get("targetRef")
        if (s in node_ids) or (t in node_ids):
            if s and t:
                e["diagram"] = compute_edge_diagram(pd, s, t)


def compute_edge_diagram(pd: dict, src_id: str, tgt_id: str) -> list[dict[str, str]]:
    """Return a 2-point polyline going from source bottom-center to target top-center.

    Matches the bpmn.io style used by the stock editor.
    """
    src = find_node(pd, src_id)
    tgt = find_node(pd, tgt_id)
    sd = src.get("diagram") or {}
    td = tgt.get("diagram") or {}
    try:
        sx = float(sd.get("x", 600)) + float(sd.get("width", _NODE_W)) / 2
        sy = float(sd.get("y", 0)) + float(sd.get("height", _NODE_H))
        tx = float(td.get("x", 600)) + float(td.get("width", _NODE_W)) / 2
        ty = float(td.get("y", 0))
    except (TypeError, ValueError):
        sx, sy = _node_center(src)
        tx, ty = _node_center(tgt)
    return [
        {"x": str(int(round(sx))), "y": str(int(round(sy)))},
        {"x": str(int(round(tx))), "y": str(int(round(ty)))},
    ]


def _sequence_edges(pd: dict) -> list[dict]:
    return [ln for ln in pd.get("lines", []) if ln.get("type") == "sequenceFlow"]


def _layout_nodes(pd: dict) -> list[dict]:
    return [n for n in pd.get("nodes", []) if n.get("type") != "textAnnotation"]


def _layout_node_ids(pd: dict) -> set[str]:
    return {n.get("id") for n in _layout_nodes(pd) if n.get("id")}


def _edge_midpoint(diagram: list[dict[str, str]]) -> tuple[float, float] | None:
    if not diagram:
        return None
    try:
        first = diagram[0]
        last = diagram[-1]
        x1 = float(first.get("x", 0))
        y1 = float(first.get("y", 0))
        x2 = float(last.get("x", 0))
        y2 = float(last.get("y", 0))
    except (TypeError, ValueError):
        return None
    return (x1 + x2) / 2.0, (y1 + y2) / 2.0


def _recompute_edge_label_diagram(edge: dict) -> None:
    label = edge.get("labelDiagram")
    if label is None and not (edge.get("name") or edge.get("choiceValue")):
        return
    midpoint = _edge_midpoint(edge.get("diagram") or [])
    if midpoint is None:
        return
    width = "11"
    height = "14"
    if isinstance(label, dict):
        width = str(label.get("width", width))
        height = str(label.get("height", height))
    x, y = midpoint
    edge["labelDiagram"] = {
        "x": str(int(round(x + 10))),
        "y": str(int(round(y - 18))),
        "width": width,
        "height": height,
    }


def _recompute_all_edge_diagrams(pd: dict) -> None:
    for edge in _sequence_edges(pd):
        src = edge.get("sourceRef")
        tgt = edge.get("targetRef")
        if not src or not tgt:
            continue
        edge["diagram"] = compute_edge_diagram(pd, src, tgt)
        _recompute_edge_label_diagram(edge)


def _layout_start_y(pd: dict) -> float:
    ys = []
    for node in _layout_nodes(pd):
        try:
            ys.append(float((node.get("diagram") or {}).get("y", 0)))
        except (TypeError, ValueError):
            continue
    return min(ys) if ys else -238.0


def _compute_layout_depths(pd: dict) -> dict[str, int]:
    node_ids = _layout_node_ids(pd)
    adjacency: dict[str, list[str]] = {}
    indegree: dict[str, int] = {nid: 0 for nid in node_ids}
    for edge in _sequence_edges(pd):
        src = edge.get("sourceRef")
        tgt = edge.get("targetRef")
        if src not in node_ids or tgt not in node_ids:
            continue
        adjacency.setdefault(src, []).append(tgt)
        indegree[tgt] = indegree.get(tgt, 0) + 1

    starts = [n.get("id") for n in pd.get("nodes", []) if n.get("type") == "startEvent" and n.get("id") in node_ids]
    if not starts:
        starts = [nid for nid, deg in indegree.items() if deg == 0]

    depths: dict[str, int] = {}
    queue: list[str] = [nid for nid in starts if nid]
    for nid in queue:
        depths[nid] = 0

    while queue:
        cur = queue.pop(0)
        cur_depth = depths[cur]
        for nxt in adjacency.get(cur, []):
            next_depth = cur_depth + 1
            if nxt not in depths or next_depth < depths[nxt]:
                depths[nxt] = next_depth
                queue.append(nxt)

    if len(depths) != len(node_ids):
        remainder = [
            find_node(pd, nid) for nid in node_ids if nid not in depths
        ]
        remainder.sort(key=lambda n: (_node_xy(n)[1], _node_xy(n)[0], n.get("id", "")))
        base = (max(depths.values()) + 1) if depths else 0
        for offset, node in enumerate(remainder):
            depths[node["id"]] = base + offset
    return depths


def _beautify_layout(
    pd: dict,
    *,
    center_x: float = _CENTER_X,
    start_y: float | None = None,
    y_step: float = _Y_STEP,
    x_step: float = _X_STEP,
    lines_only: bool = False,
) -> tuple[int, int]:
    if lines_only:
        _recompute_all_edge_diagrams(pd)
        return 0, len(_sequence_edges(pd))

    depths = _compute_layout_depths(pd)
    if start_y is None:
        start_y = _layout_start_y(pd)

    by_depth: dict[int, list[dict]] = {}
    for node in _layout_nodes(pd):
        nid = node.get("id")
        if not nid:
            continue
        by_depth.setdefault(depths.get(nid, 0), []).append(node)

    moved = 0
    for depth in sorted(by_depth):
        nodes = by_depth[depth]
        nodes.sort(key=lambda n: (_node_xy(n)[0], _node_xy(n)[1], n.get("id", "")))
        count = len(nodes)
        for index, node in enumerate(nodes):
            _, _, width, _ = (_rect_of(node) or (0.0, 0.0, *_default_size(node.get("type", ""))))
            target_center_x = center_x + (index - (count - 1) / 2.0) * x_step
            target_x = target_center_x - width / 2.0
            target_y = start_y + depth * y_step
            old_x, old_y = _node_xy(node)
            if abs(old_x - target_x) > 0.01 or abs(old_y - target_y) > 0.01:
                moved += 1
            _set_node_pos(node, target_x, target_y)

    _recompute_all_edge_diagrams(pd)
    return moved, len(_sequence_edges(pd))


# --------------------------------------------------------------------------- #
# Edge mutations
# --------------------------------------------------------------------------- #


def _add_edge(pd: dict, src: str, tgt: str, *, name: str = "", choice_value: str | None = None) -> dict:
    _, edge_ids, _ = _collect_existing_ids(pd)
    eid = gen_edge_id(edge_ids)
    edge: dict[str, Any] = {
        "id": eid,
        "type": "sequenceFlow",
        "code": eid,
        "name": name or "",
        "diagram": compute_edge_diagram(pd, src, tgt),
        "sourceRef": src,
        "targetRef": tgt,
    }
    if choice_value is not None:
        edge["choiceValue"] = choice_value
    pd.setdefault("lines", []).append(edge)
    return edge


def _remove_edge(pd: dict, src: str, tgt: str) -> bool:
    lines = pd.get("lines", [])
    for i, ln in enumerate(lines):
        if ln.get("sourceRef") == src and ln.get("targetRef") == tgt:
            lines.pop(i)
            return True
    return False


def splice_after(pd: dict, new_id: str, anchor_id: str) -> None:
    """Insert NEW after A: every A->X becomes NEW->X, plus A->NEW.

    Rewrites the re-used edge's `diagram` to match the new endpoints. Without
    this, the old bottom/top coordinates of the original source stay baked in,
    causing repeated splice-after inserts to drift the polyline endpoints (you
    end up with e.g. Script->End edge rendered as ValidTask-bottom → End-top).
    """
    find_node(pd, anchor_id)  # validate
    outs = out_edges(pd, anchor_id)
    for e in outs:
        e["sourceRef"] = new_id
        e["diagram"] = compute_edge_diagram(pd, new_id, e["targetRef"])
    _add_edge(pd, anchor_id, new_id)


def splice_before(pd: dict, new_id: str, anchor_id: str) -> None:
    """Insert NEW before B: every X->B becomes X->NEW, plus NEW->B.

    Rewrites the re-used edge's `diagram` (see splice_after for the rationale).
    """
    find_node(pd, anchor_id)
    ins = in_edges(pd, anchor_id)
    for e in ins:
        e["targetRef"] = new_id
        e["diagram"] = compute_edge_diagram(pd, e["sourceRef"], new_id)
    _add_edge(pd, new_id, anchor_id)


def splice_between(pd: dict, new_id: str, a_id: str, b_id: str) -> None:
    """Replace A->B with A->NEW->B."""
    if not _remove_edge(pd, a_id, b_id):
        raise SystemExit(f"No edge {a_id} -> {b_id}; cannot splice between them")
    _add_edge(pd, a_id, new_id)
    _add_edge(pd, new_id, b_id)


# --------------------------------------------------------------------------- #
# Node builders (per type)
# --------------------------------------------------------------------------- #


def _parse_kv_list(items: list[str] | None, label: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for raw in items or []:
        if ":" not in raw:
            raise SystemExit(f"--{label} expects NAME:TYPE, got: {raw}")
        k, v = raw.split(":", 1)
        out.append((k.strip(), v.strip()))
    return out


def _infer_method_type(method_name: str) -> int | None:
    """Guess Mapper method kind used by the engine.

    Values observed in real processDefine.json:
      4  -> selectByPrimaryKey
      6  -> selectByExample / selectByXxxExample (List return)
      14 -> selectOneByExample
    Returns None when we don't know — AI / user should override via set.
    """
    mn = method_name.lower()
    if mn == "selectbyprimarykey":
        return 4
    if mn == "selectoneByExample".lower():
        return 14
    if mn.startswith("select") and "example" in mn:
        return 6
    return None


def _infer_return_type(
    method_name: str,
    params: list[tuple[str, str]],
    entity_code: str | None,
) -> str | None:
    mn = method_name.lower()
    entity_fqn = None
    # Try to derive entity fully-qualified name from the first Example param
    for _, t in params:
        if t.endswith("Example"):
            entity_fqn = t[: -len("Example")]
            break
    if mn == "selectbyprimarykey" and entity_fqn:
        return entity_fqn
    if mn == "selectoneByExample".lower() and entity_fqn:
        return entity_fqn
    if mn.startswith("select") and entity_fqn:
        return f"java.util.List<{entity_fqn}>"
    return None


def build_model_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    if not args.mapper or not args.method:
        raise SystemExit("--mapper and --method are required for type=model")

    # 1. Try the authoritative online index first (see MapperIndex). When it
    #    succeeds, `info` gives us the exact objectId / methodType / returnType /
    #    parameters / executePlan.entityCode that the live runtime uses.
    #    Explicit CLI overrides still take precedence below.
    info = get_mapper_index(args).lookup_model(args.mapper, args.method)

    # 2. Parameters: prefer CLI --param, then online info, then error.
    cli_params = _parse_kv_list(args.param, "param")
    if cli_params:
        params = cli_params
    elif info and info.get("parameters"):
        params = [(p.get("name"), p.get("type")) for p in info["parameters"]]
    else:
        raise SystemExit(
            "At least one --param NAME:TYPE is required for type=model "
            "(e.g. --param example:com.yqn.framework.composer.domain.FooExample). "
            "Alternatively, configure YQN_COMPOSER_COOKIE so the parameters can be "
            "fetched from the live Mapper registry."
        )

    input_script_ids: dict[str, int] = {}
    parameter_build_types: list[dict] = []
    parameters: list[dict] = []
    for pname, ptype in params:
        if not pname or not ptype:
            raise SystemExit(f"Bad parameter (name={pname!r}, type={ptype!r})")
        sid = gen_script_id(script_ids)
        input_script_ids[pname] = sid
        parameters.append({"type": ptype, "name": pname})
        parameter_build_types.append(
            {"name": pname, "type": "input", "input": sid, "classpath": ptype}
        )

    # 3. entityCode for executePlan. Priority: CLI -> online info -> short name.
    entity_code = args.entity_code
    if entity_code is None and info:
        entity_code = info.get("entityCode")
    if entity_code is None:
        short = args.mapper.rsplit(".", 1)[-1]
        if short.endswith("Mapper"):
            entity_code = short[: -len("Mapper")]

    node: dict[str, Any] = {
        "id": node_id,
        "type": "model",
        "name": args.name,
        "diagram": diagram,
        "code": node_id,
        "scripts": {"executeScriptId": {"type": "input" if args.execute_script else "view"}},
        "classFullName": args.mapper,
        "parameters": parameters,
        "simpleName": args.method,
        "methodName": args.method,
        "responseLocked": False,
        "inputScriptIds": input_script_ids,
        "parameterBulidTypes": parameter_build_types,
    }

    if args.execute_script:
        node["executeScriptId"] = gen_script_id(script_ids)

    node["entityCode"] = args.mapper
    node["interfaceCode"] = args.method

    # 4. objectId: CLI > online info > omit (engine will reject, but at least we
    #    don't invent one).
    object_id = args.object_id
    if object_id is None and info:
        object_id = info.get("objectId")
    if object_id is not None:
        node["objectId"] = object_id
    elif not info:
        print(
            f"[warn] objectId unknown for {args.mapper}#{args.method}; "
            "the runtime likely requires it. Pass --object-id, or set "
            "YQN_COMPOSER_COOKIE to enable online lookup.",
            file=sys.stderr,
        )

    execute_plan: dict[str, Any] = {}
    if entity_code:
        execute_plan["entityCode"] = entity_code
    execute_plan["showVOs"] = list(args.show_vo or [])
    node["executePlan"] = execute_plan

    # 5. methodType: CLI > online (customMethodType) > heuristic (3 known names).
    method_type = args.method_type
    if method_type is None and info:
        method_type = info.get("methodType")
    if method_type is None:
        method_type = _infer_method_type(args.method)
    if method_type is not None:
        node["methodType"] = method_type

    # 6. returnType: CLI > online > heuristic.
    return_type = args.return_type
    if return_type is None and info:
        return_type = info.get("returnType")
    if return_type is None:
        return_type = _infer_return_type(args.method, params, entity_code)
    if return_type:
        node["returnType"] = return_type

    node["selectedPath"] = list(args.selected_path or [])
    return node


def build_assemble_task_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    return {
        "id": node_id,
        "type": "assembleTask",
        "name": args.name,
        "diagram": diagram,
        "code": node_id,
        "scriptId": args.script_id if args.script_id is not None else gen_script_id(script_ids),
    }


def build_simple_event_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    _script_ids: set[int],
) -> dict:
    # startEvent / endEvent: minimal structure, no scripts.
    node_type = args.type
    return {
        "id": node_id,
        "type": node_type,
        "diagram": diagram,
        "code": node_id,
    }


def build_parallel_gateway_v2_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    node: dict[str, Any] = {
        "id": node_id,
        "type": "parallelGatewayV2",
        "name": args.name or "并行网关",
        "diagram": diagram,
        "code": node_id,
        "scripts": {"scriptId": {"type": "input" if args.router_script else "view"}},
        "choiceValueDef": args.choice_def
        or '[{"name":"是","value":"true"},{"name":"否","value":"false"}]',
    }
    if args.router_script:
        node["scriptId"] = gen_script_id(script_ids)
    return node


def build_complex_gateway_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    _script_ids: set[int],
) -> dict:
    return {
        "id": node_id,
        "type": "complexGateway",
        "name": args.name or "聚合网关",
        "diagram": diagram,
        "code": node_id,
    }


def build_exclusive_gateway_v2_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    node: dict[str, Any] = {
        "id": node_id,
        "type": "exclusiveGatewayV2",
        "name": args.name or "排他网关",
        "diagram": diagram,
        "code": node_id,
        "scripts": {"scriptId": {"type": "input"}},
        "choiceValueDef": args.choice_def
        or '[{"name":"是","value":"true"},{"name":"否","value":"false"}]',
        "scriptId": gen_script_id(script_ids),
    }
    return node


_MAVEN_COORD_RE = _re.compile(
    r"<groupId>\s*([^<]+?)\s*</groupId>.*?<artifactId>\s*([^<]+?)\s*</artifactId>",
    _re.DOTALL,
)


def _parse_maven_coords(pom_info: str | None) -> tuple[str | None, str | None]:
    """Extract (groupId, artifactId) from a `<dependency>...</dependency>` blob.

    Returns (None, None) when the input is missing or malformed.
    """
    if not pom_info:
        return None, None
    m = _MAVEN_COORD_RE.search(pom_info)
    if not m:
        return None, None
    return m.group(1), m.group(2)


def build_service_task_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    # 1. Try the public integrate_api endpoint first when both identifiers were
    #    provided. This fills the entire methodObj (id/appId/appName/
    #    applicationCode/name/path/dependencyReqClassName/dependencyRespClassName/
    #    groupId/artifactId) with server-authoritative values.
    info = None
    if args.integrate_app_id and args.integrate_api_name:
        info = get_mapper_index(args).lookup_integrate_api(
            args.integrate_app_id, args.integrate_api_name
        )
        if info is None:
            print(
                f"[warn] integrate_api not found for appId={args.integrate_app_id}, "
                f"apiName={args.integrate_api_name!r}; using manual fields only.",
                file=sys.stderr,
            )

    method_obj: dict[str, Any] = {}
    if info:
        method_obj["id"] = info.get("id")
        if info.get("appId") is not None:
            method_obj["appId"] = str(info["appId"])
        if info.get("serviceName"):
            method_obj["appName"] = info["serviceName"]
            method_obj["applicationCode"] = info["serviceName"]
        if info.get("apiName"):
            method_obj["name"] = info["apiName"]
        if info.get("apiUrl"):
            method_obj["path"] = info["apiUrl"]
        if info.get("dependencyReqClassName"):
            method_obj["dependencyReqClassName"] = info["dependencyReqClassName"]
        if info.get("dependencyRespClassName"):
            method_obj["dependencyRespClassName"] = info["dependencyRespClassName"]
        group_id, artifact_id = _parse_maven_coords(info.get("mavenPomInfo"))
        if group_id:
            method_obj["groupId"] = group_id
        if artifact_id:
            method_obj["artifactId"] = artifact_id

    # 2. CLI overrides — these always win over online values.
    if args.app_name:
        method_obj["appName"] = args.app_name
        method_obj.setdefault("applicationCode", args.app_name)
    if args.path:
        method_obj["path"] = args.path
    if args.dep_req_class:
        method_obj["dependencyReqClassName"] = args.dep_req_class
    if args.dep_resp_class:
        method_obj["dependencyRespClassName"] = args.dep_resp_class

    node: dict[str, Any] = {
        "id": node_id,
        "type": "serviceTask",
        "name": args.name or (info.get("apiName") if info else ""),
        "diagram": diagram,
        "code": node_id,
        "methodObj": method_obj,
        "parameterBulidType": "input",
    }
    if args.input_script:
        node["inputScriptId"] = gen_script_id(script_ids)
    if args.execute_script:
        node["executeScriptId"] = gen_script_id(script_ids)
    if args.assert_script:
        node["assertScriptId"] = gen_script_id(script_ids)
    # Stash the resolved info for `cmd_add_node` to surface.
    if info:
        node["_resolved_integrate_api_"] = {
            "serviceName": info.get("serviceName"),
            "apiUrl": info.get("apiUrl"),
            "appId": info.get("appId"),
        }
    return node


def build_general_data_query_service_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    """`generalDataQueryService` has essentially the same shape as `model`."""
    node = build_model_node(args, node_id, diagram, script_ids)
    node["type"] = "generalDataQueryService"
    return node


# ES parameter defaults — applied when the user only supplied --repo/--method but
# no --param (almost always the case: queryBuilder + pageParam is the convention).
_ES_DEFAULT_PARAMS = [
    ("queryBuilder", "org.elasticsearch.index.query.QueryBuilder"),
    ("pageParam", "com.yqn.framework.composer.common.dto.es.PageParam"),
]


def build_es_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    if not args.repo or not args.method:
        raise SystemExit("--repo and --method are required for type=es")
    params = _parse_kv_list(args.param, "param") or list(_ES_DEFAULT_PARAMS)

    input_script_ids: dict[str, int] = {}
    parameter_build_types: list[dict] = []
    for pname, ptype in params:
        sid = gen_script_id(script_ids)
        input_script_ids[pname] = sid
        parameter_build_types.append(
            {"name": pname, "type": "input", "classpath": ptype}
        )

    node: dict[str, Any] = {
        "id": node_id,
        "type": "es",
        "name": args.name,
        "diagram": diagram,
        "code": node_id,
        "repositoryClassPath": args.repo,
        "methodName": args.method,
        "inputScriptIds": input_script_ids,
        "parameterBulidTypes": parameter_build_types,
    }
    if args.execute_script:
        node["executeScriptId"] = gen_script_id(script_ids)
    return node


def build_valid_task_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    return {
        "id": node_id,
        "type": "validTask",
        "name": args.name,
        "diagram": diagram,
        "code": node_id,
        "scriptId": args.script_id if args.script_id is not None else gen_script_id(script_ids),
    }


def build_msg_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    info, msg_model_id, msg_model_name, msg_app_id = _resolve_msg_model_info(
        args,
        msg_model_id=args.msg_model_id,
        msg_model_name=args.msg_model_name,
        msg_app_id=args.msg_app_id,
    )
    connection = args.connection or (info.get("connection") if info else None) or (
        info.get("mqConnection") if info else None
    )
    exchange = args.exchange or (info.get("exchange") if info else None) or (
        info.get("exchangeName") if info else None
    )
    routing_key = args.routing_key or (info.get("routingKey") if info else None)

    if not (connection and exchange and routing_key):
        raise SystemExit(
            "type=msg requires --connection, --exchange, and --routing-key "
            "(unless they can be auto-filled from --msg-model-name). "
            "Example: --connection yqnc_wms --exchange 40081_wms_exchange "
            "--routing-key wms.asnOrder.create"
        )

    node = {
        "id": node_id,
        "type": "msg",
        "name": args.name or "消息发送",
        "diagram": diagram,
        "code": node_id,
        "connection": connection,
        "exchange": exchange,
        "routingKey": routing_key,
        "scriptId": args.script_id if args.script_id is not None else gen_script_id(script_ids),
        "enableAfterCommit": bool(args.enable_after_commit),
    }
    if msg_model_id is not None:
        node["modelId"] = msg_model_id
    if msg_model_name:
        node["modelName"] = msg_model_name
    if info:
        node["_resolved_msg_model_"] = {
            "appId": str(msg_app_id),
            "modelId": msg_model_id,
            "modelName": msg_model_name or info.get("modelName") or info.get("name"),
        }
    return node


def build_lock_like_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    """Shared builder for `lock` and `unlock` — both have an inputScriptId that
    returns an object with a `lockKeys: List<String>` field.
    """
    return {
        "id": node_id,
        "type": args.type,  # "lock" or "unlock"
        "name": args.name or ("加锁" if args.type == "lock" else "解锁"),
        "diagram": diagram,
        "code": node_id,
        "parameterBulidType": "input",
        "inputScriptId": gen_script_id(script_ids),
    }


def _infer_child_process_types(process_id: int) -> tuple[str, str]:
    """Guess requestType/responseType from the stock api_<id> package layout.

    YQN's convention is:
        com.yqn.framework.composer.api.api_<id>.req.RequestModel
        com.yqn.framework.composer.api.api_<id>.resp.ResponseModel
    Some older projects use `.process.<name>` instead of `.api.api_<id>` but
    `api_<id>` is the common default and matches the code-gen templates.
    """
    base = f"com.yqn.framework.composer.api.api_{process_id}"
    return f"{base}.req.RequestModel", f"{base}.resp.ResponseModel"


def build_child_process_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    # 1. Online resolution when --child-host-app-id + --child-process-name given.
    info = None
    if args.child_host_app_id and args.child_process_name:
        info = get_mapper_index(args).find_child_process(
            args.child_host_app_id, args.child_process_name
        )
        if info is None:
            print(
                f"[warn] child process not found for hostAppId={args.child_host_app_id}, "
                f"name={args.child_process_name!r}; using manual fields only. "
                f"Try `list-child-processes --child-host-app-id {args.child_host_app_id} "
                f"--grep <keyword>` to browse candidates.",
                file=sys.stderr,
            )

    # 2. Resolve processId: CLI > online > error
    process_id = args.process_id
    if process_id is None and info:
        try:
            process_id = int(info.get("id"))
        except (TypeError, ValueError):
            process_id = None
    if process_id is None:
        raise SystemExit(
            "--process-id is required for type=childProcess "
            "(or pass --child-host-app-id + --child-process-name to look it up online)"
        )

    # 3. Resolve requestType/responseType.
    #    Priority: CLI > online (if response carries them) > api_<id> convention.
    request_type = args.request_type
    response_type = args.response_type
    if info:
        # The API might return these under slightly different names; try a few.
        for k in ("requestType", "dependencyReqClassName", "reqClassName"):
            if not request_type and info.get(k):
                request_type = info[k]
                break
        for k in ("responseType", "dependencyRespClassName", "respClassName"):
            if not response_type and info.get(k):
                response_type = info[k]
                break
    if not request_type or not response_type:
        guess_req, guess_resp = _infer_child_process_types(process_id)
        if not request_type:
            request_type = guess_req
        if not response_type:
            response_type = guess_resp
        if not info:  # only warn when we're fully guessing without server signal
            print(
                f"[warn] --request-type / --response-type inferred from api_<id> "
                f"convention; override explicitly if the sub-process uses a "
                f"non-standard package (req={_short_type(request_type)}, "
                f"resp={_short_type(response_type)})",
                file=sys.stderr,
            )

    # Display name: prefer CLI, then online (processName → name → code).
    display_name = args.name or ""
    if not display_name and info:
        display_name = info.get("processName") or info.get("name") or info.get("code") or ""

    node: dict[str, Any] = {
        "id": node_id,
        "type": "childProcess",
        "name": display_name,
        "diagram": diagram,
        "code": node_id,
        "processId": process_id,
        "requestType": request_type,
        "responseType": response_type,
        "parameterBulidType": "input",
        "inputScriptId": gen_script_id(script_ids),
    }
    if args.execute_script:
        node["scripts"] = {"executeScriptId": {"type": "input"}}
        node["executeScriptId"] = gen_script_id(script_ids)
    # Diagnostics surfaced by cmd_add_node (stripped before serialization).
    if info:
        node["_resolved_child_process_"] = {
            "processId": process_id,
            "name": info.get("processName") or info.get("name"),
            "code": info.get("code"),
            "category": info.get("categoryName"),
            "source": "online",
        }
    return node


def build_file_service_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    script_ids: set[int],
) -> dict:
    node: dict[str, Any] = {
        "id": node_id,
        "type": "fileService",
        "name": args.name or "文件服务",
        "diagram": diagram,
        "code": node_id,
        "parameterBulidType": "input",
        "inputScriptId": gen_script_id(script_ids),
    }
    if args.method_type is not None:
        node["methodType"] = args.method_type
    return node


def build_minimal_node(
    args: argparse.Namespace,
    node_id: str,
    diagram: dict,
    _script_ids: set[int],
) -> dict:
    """Fallback: build a skeleton node the user can refine via `set`."""
    node: dict[str, Any] = {
        "id": node_id,
        "type": args.type,
        "diagram": diagram,
        "code": node_id,
    }
    if args.name:
        node["name"] = args.name
    return node


NODE_BUILDERS = {
    "model": build_model_node,
    "generalDataQueryService": build_general_data_query_service_node,
    "assembleTask": build_assemble_task_node,
    "startEvent": build_simple_event_node,
    "endEvent": build_simple_event_node,
    "parallelGatewayV2": build_parallel_gateway_v2_node,
    "complexGateway": build_complex_gateway_node,
    "exclusiveGatewayV2": build_exclusive_gateway_v2_node,
    "serviceTask": build_service_task_node,
    "es": build_es_node,
    "validTask": build_valid_task_node,
    "msg": build_msg_node,
    "lock": build_lock_like_node,
    "unlock": build_lock_like_node,
    "childProcess": build_child_process_node,
    "fileService": build_file_service_node,
}


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #


def _short(s: str, n: int = 30) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"


def _short_type(java_type: str | None) -> str:
    """Strip package prefix from a Java type signature (preserve generics).

    E.g. `java.util.List<com.yqn.framework.composer.domain.Foo>` -> `List<Foo>`.
    """
    if not java_type:
        return "?"
    def strip(m: _re.Match) -> str:
        return m.group(0).rsplit(".", 1)[-1]
    return _re.sub(r"[a-zA-Z_][\w.]*", strip, java_type)


def cmd_list(args: argparse.Namespace) -> int:
    _, pd = load_pd(args.api_dir)
    nbi = nodes_by_id(pd)
    print(f"# {Path(args.api_dir).name}")
    print(f"nodes: {len(pd.get('nodes', []))}, edges: {len(pd.get('lines', []))}\n")

    print("## Nodes")
    print(f"{'id':<28} {'type':<22} {'name':<30} scripts")
    print("-" * 100)
    for n in pd.get("nodes", []):
        scripts = []
        for key in ("scriptId", "executeScriptId", "assertScriptId", "inputScriptId"):
            if n.get(key):
                scripts.append(f"{key}={n[key]}")
        for k, v in (n.get("inputScriptIds") or {}).items():
            scripts.append(f"input.{k}={v}")
        print(
            f"{n['id']:<28} {n.get('type', ''):<22} "
            f"{_short(n.get('name', ''), 30):<30} "
            f"{', '.join(scripts) if scripts else '-'}"
        )

    print("\n## Edges")
    print(f"{'from':<28} -> {'to':<28} {'label':<20} choice")
    print("-" * 100)
    for ln in pd.get("lines", []):
        name = ln.get("name") or ""
        choice = ln.get("choiceValue") or ""
        print(
            f"{ln.get('sourceRef', ''):<28} -> {ln.get('targetRef', ''):<28} "
            f"{_short(name, 20):<20} {choice}"
        )

    # simple mermaid preview
    print("\n## Mermaid")
    print("```mermaid")
    print("flowchart TD")
    for n in pd.get("nodes", []):
        t = n.get("type", "")
        lbl = f"{n['id']}<br/>{n.get('name','')}" if n.get("name") else n["id"]
        lbl = lbl.replace('"', "")
        if t in ("startEvent", "endEvent"):
            print(f"    {n['id']}(({lbl}))")
        elif t in (
            "parallelGatewayV2",
            "parallelGateway",
            "complexGateway",
            "exclusiveGatewayV2",
            "exclusiveGateway",
        ):
            print(f"    {n['id']}{{{lbl}}}")
        else:
            print(f'    {n["id"]}["{lbl}"]')
    for ln in pd.get("lines", []):
        s = ln.get("sourceRef")
        t = ln.get("targetRef")
        if not (s and t):
            continue
        label = ln.get("name") or ln.get("choiceValue") or ""
        if label:
            print(f"    {s} -->|{label}| {t}")
        else:
            print(f"    {s} --> {t}")
    print("```")
    return 0


def add_node_inplace(
    pd: dict, args: argparse.Namespace
) -> tuple[str, dict | None, dict | None, dict | None]:
    """Insert a new node into `pd` (mutates in place). Returns
    (new_node_id, resolved_integrate|None, resolved_child|None, resolved_msg|None).

    Does not load/save JSON — callers use this for batch `apply-flow` and tests.
    """
    # Position flags are mutually exclusive.
    specified = sum(1 for x in (args.after, args.before, args.between) if x)
    if specified > 1:
        raise SystemExit("--after / --before / --between are mutually exclusive")

    node_ids, _, script_ids = _collect_existing_ids(pd)
    node_id = args.id or gen_node_id(args.type, node_ids)
    if node_id in node_ids:
        raise SystemExit(f"Node id already exists: {node_id}")

    diagram = compute_node_diagram(
        pd,
        args.type,
        anchor_after=args.after,
        anchor_before=args.before,
        between=tuple(args.between) if args.between else None,
    )

    builder = NODE_BUILDERS.get(args.type, build_minimal_node)
    node = builder(args, node_id, diagram, script_ids)

    # Strip any internal metadata prefixed with `_..._` before we serialize the
    # node into the processDefine.json. Builders may stash diagnostic info there
    # (e.g. serviceTask.integrate_api resolution); we print it below but don't
    # write it to disk.
    resolved_integrate = node.pop("_resolved_integrate_api_", None)
    resolved_child = node.pop("_resolved_child_process_", None)
    resolved_msg = node.pop("_resolved_msg_model_", None)

    pd.setdefault("nodes", []).append(node)

    # Connect according to position flag.
    if args.after:
        splice_after(pd, node_id, args.after)
    elif args.before:
        splice_before(pd, node_id, args.before)
    elif args.between:
        splice_between(pd, node_id, args.between[0], args.between[1])

    # Resolve any coordinate collision (e.g. `--after A` where A already has
    # a successor directly below it): push the colliding subgraph down and
    # recompute every affected edge polyline. Without this, previously-inserted
    # nodes stack onto the same (x, y) as the new one.
    moved = _resolve_overlaps(pd, node_id)
    _recompute_edges_touching(pd, moved | {node_id})

    return node_id, resolved_integrate, resolved_child, resolved_msg


def cmd_add_node(args: argparse.Namespace) -> int:
    path, pd = load_pd(args.api_dir)
    node_id, resolved_integrate, resolved_child, resolved_msg = add_node_inplace(pd, args)
    save_pd(path, pd)
    node = find_node(pd, node_id)
    print(f"[+] Added node: {node_id} (type={args.type})")
    if resolved_integrate:
        print(
            f"    integrate_api resolved -> appId={resolved_integrate.get('appId')}, "
            f"service={resolved_integrate.get('serviceName')!r}, "
            f"path={resolved_integrate.get('apiUrl')!r}"
        )
    if resolved_child:
        print(
            f"    child process resolved -> processId={resolved_child.get('processId')}, "
            f"name={resolved_child.get('name')!r}"
        )
    if resolved_msg:
        print(
            f"    msg model resolved -> appId={resolved_msg.get('appId')}, "
            f"modelId={resolved_msg.get('modelId')}, "
            f"name={resolved_msg.get('modelName')!r}"
        )
    # Surface any generated script ids so the caller knows to create Script_xxx.java files.
    sid_fields = []
    for key in ("scriptId", "executeScriptId", "assertScriptId", "inputScriptId"):
        if node.get(key):
            sid_fields.append(f"{key}={node[key]}")
    for k, v in (node.get("inputScriptIds") or {}).items():
        sid_fields.append(f"inputScriptIds.{k}={v}")
    if sid_fields:
        print(f"    allocated scriptIds -> {', '.join(sid_fields)}")
    return 0


def cmd_remove_node(args: argparse.Namespace) -> int:
    path, pd = load_pd(args.api_dir)
    find_node(pd, args.id)  # validate

    preds = [e["sourceRef"] for e in in_edges(pd, args.id)]
    succs = [e["targetRef"] for e in out_edges(pd, args.id)]

    # Remove the node.
    pd["nodes"] = [n for n in pd.get("nodes", []) if n["id"] != args.id]
    # Remove any edges touching it.
    pd["lines"] = [
        ln
        for ln in pd.get("lines", [])
        if ln.get("sourceRef") != args.id and ln.get("targetRef") != args.id
    ]

    # Reconnect preds -> succs (cartesian product) unless disabled.
    reconnected = 0
    if not args.no_reconnect:
        for p in preds:
            for s in succs:
                if not find_edge(pd, p, s):
                    _add_edge(pd, p, s)
                    reconnected += 1

    save_pd(path, pd)
    print(
        f"[-] Removed node: {args.id} "
        f"(preds={len(preds)}, succs={len(succs)}, reconnected={reconnected})"
    )
    return 0


def cmd_connect(args: argparse.Namespace) -> int:
    path, pd = load_pd(args.api_dir)
    src_node = find_node(pd, args.from_)
    find_node(pd, args.to)
    if find_edge(pd, args.from_, args.to):
        raise SystemExit(f"Edge already exists: {args.from_} -> {args.to}")

    # Validate --choice-value against the source node's constraint set.
    allowed = valid_edge_choice_values(src_node)
    if args.choice_value is not None and allowed is not None:
        if args.choice_value not in allowed:
            raise SystemExit(
                f"--choice-value {args.choice_value!r} is not allowed for edges "
                f"leaving {args.from_} (type={src_node.get('type')!r}). "
                f"Allowed values: {allowed if allowed else '(none defined; fix choiceValueDef on the node first)'}"
            )
    elif args.choice_value is None and allowed and not args.allow_missing_choice:
        # Gateway with a choice set but no value given — warn, don't hard-fail,
        # because complexGateway and some sequenceFlows don't need one.
        print(
            f"[warn] edge leaving {args.from_} (type={src_node.get('type')!r}) "
            f"usually carries a choiceValue from {allowed}; "
            f"pass --choice-value, or --allow-missing-choice to silence.",
            file=sys.stderr,
        )

    edge = _add_edge(pd, args.from_, args.to, name=args.label or "", choice_value=args.choice_value)
    save_pd(path, pd)
    print(f"[+] Added edge: {edge['id']} ({args.from_} -> {args.to})")
    return 0


def cmd_disconnect(args: argparse.Namespace) -> int:
    path, pd = load_pd(args.api_dir)
    if not _remove_edge(pd, args.from_, args.to):
        raise SystemExit(f"Edge not found: {args.from_} -> {args.to}")
    save_pd(path, pd)
    print(f"[-] Removed edge: {args.from_} -> {args.to}")
    return 0


def cmd_beautify_layout(args: argparse.Namespace) -> int:
    path, pd = load_pd(args.api_dir)
    moved, edge_count = _beautify_layout(
        pd,
        center_x=args.center_x,
        start_y=args.start_y,
        y_step=args.y_step,
        x_step=args.x_step,
        lines_only=args.lines_only,
    )
    save_pd(path, pd)
    mode = "lines-only" if args.lines_only else "nodes+lines"
    tag = "[dry-run] would beautify" if is_dry_run() else "[*] beautified"
    print(f"{tag}: layout ({mode}, moved_nodes={moved}, recomputed_edges={edge_count})")
    return 0


def _coerce_value(v: str) -> Any:
    # Allow JSON literals (true/false/null/number/"quoted"/array/object) via a leading '='.
    # For ergonomics, the common case is just a plain string.
    if v.startswith("@"):
        return json.loads(v[1:])
    if v in ("true", "false"):
        return v == "true"
    if v == "null":
        return None
    # Try int / float
    try:
        if "." in v:
            return float(v)
        return int(v)
    except ValueError:
        return v


def _resolve_msg_model_info(
    args: argparse.Namespace,
    *,
    msg_model_id: int | None,
    msg_model_name: str | None,
    msg_app_id: str | int | None,
    warn_prefix: str = "msg",
) -> tuple[dict | None, int | None, str | None, str]:
    resolved_app_id = str(msg_app_id or getattr(args, "app_id", None) or DEFAULT_APP_ID)
    info = None
    if msg_model_name:
        info = get_mapper_index(args).find_msg_model(resolved_app_id, msg_model_name)
        if info is None:
            print(
                f"[warn] {warn_prefix} model not found for hostAppId={resolved_app_id}, "
                f"name={msg_model_name!r}; using manual fields only. "
                f"Try `list-msg-models --msg-app-id {resolved_app_id} --grep <keyword>` to browse candidates.",
                file=sys.stderr,
            )
        elif msg_model_id is None:
            try:
                msg_model_id = int(info.get("modelId"))
            except (TypeError, ValueError):
                msg_model_id = None
    return info, msg_model_id, msg_model_name, resolved_app_id


def cmd_set(args: argparse.Namespace) -> int:
    path, pd = load_pd(args.api_dir)
    node = find_node(pd, args.id)
    for kv in args.set or []:
        if "=" not in kv:
            raise SystemExit(f"--set expects key=value, got: {kv}")
        key, value = kv.split("=", 1)
        key = key.strip()
        node[key] = _coerce_value(value.strip())
        # Keep node id/code in sync.
        if key == "id":
            node["code"] = node["id"]
    save_pd(path, pd)
    print(f"[*] Updated node: {args.id}")
    return 0


def cmd_set_msg(args: argparse.Namespace) -> int:
    path, pd = load_pd(args.api_dir)
    node = find_node(pd, args.id)
    if node.get("type") != "msg":
        raise SystemExit(f"node {args.id!r} is not type=msg")

    changed = False

    def _assign(key: str, value: Any) -> None:
        nonlocal changed
        if value is None:
            return
        if node.get(key) != value:
            node[key] = value
            changed = True

    _assign("name", args.name)
    _assign("connection", args.connection)
    _assign("exchange", args.exchange)
    _assign("routingKey", args.routing_key)
    _assign("scriptId", args.script_id)
    if args.enable_after_commit is not None:
        _assign("enableAfterCommit", args.enable_after_commit)

    info, msg_model_id, msg_model_name, msg_app_id = _resolve_msg_model_info(
        args,
        msg_model_id=args.msg_model_id,
        msg_model_name=args.msg_model_name,
        msg_app_id=args.msg_app_id,
        warn_prefix="set-msg",
    )
    if info:
        # Unless explicitly overridden on the CLI, follow the authoritative MQ model metadata.
        if args.connection is None:
            _assign("connection", info.get("connection") or info.get("mqConnection"))
        if args.exchange is None:
            _assign("exchange", info.get("exchange") or info.get("exchangeName"))
        if args.routing_key is None:
            _assign("routingKey", info.get("routingKey"))
    _assign("modelId", msg_model_id)
    _assign("modelName", msg_model_name)

    if not node.get("connection"):
        raise SystemExit(f"msg node {args.id!r} is missing connection")
    if not node.get("exchange"):
        raise SystemExit(f"msg node {args.id!r} is missing exchange")
    if not node.get("routingKey"):
        raise SystemExit(f"msg node {args.id!r} is missing routingKey")
    if node.get("scriptId") in (None, "", 0, "0"):
        raise SystemExit(f"msg node {args.id!r} is missing scriptId")

    save_pd(path, pd)
    print(f"[*] Updated msg node: {args.id}")
    if info:
        print(
            f"    msg model resolved -> appId={msg_app_id}, "
            f"modelId={msg_model_id}, "
            f"name={msg_model_name!r}"
        )
    if not changed:
        print("    no fields changed")
    return 0


def cmd_refresh_index(args: argparse.Namespace) -> int:
    idx = get_mapper_index(args)
    if idx._cookie is None:
        raise SystemExit(
            "No cookie configured. Set env YQN_COMPOSER_COOKIE (or pass --cookie) "
            "before refreshing the index."
        )
    n_map, n_methods = idx.refresh()
    print(f"[*] refreshed index: {n_map} mappers, {n_methods} methods total "
          f"(cached at {idx._cache_path})")
    return 0


def cmd_list_mappers(args: argparse.Namespace) -> int:
    idx = get_mapper_index(args)
    names = idx.list_available_mappers()
    if not names:
        raise SystemExit(
            "No mappers in the cache and no cookie configured. "
            "Run `refresh-index` (with YQN_COMPOSER_COOKIE set) first."
        )
    if args.grep:
        needle = args.grep.lower()
        names = [n for n in names if needle in n.lower()]
    limit = args.limit
    total = len(names)
    if limit and total > limit:
        names = names[:limit]
    for n in names:
        print(n)
    if total > len(names):
        print(f"... ({total - len(names)} more, raise --limit to show)", file=sys.stderr)
    return 0


def _api_dir_from_pd_path(pd_path: Path) -> Path:
    """Given /path/to/api_XXX/processDefine.json, return /path/to/api_XXX."""
    return pd_path.parent


def _collect_required_script_ids(pd: dict) -> dict[int, str]:
    """Return {scriptId: context_string} for every Java scriptId referenced
    in the nodes (inputScriptId / executeScriptId / assertScriptId / scriptId /
    inputScriptIds.*).

    DSL-mode nodes are skipped — their scripts are JSON, not Java.
    """
    out: dict[int, str] = {}
    for n in pd.get("nodes", []):
        nid = n.get("id", "?")
        ntype = n.get("type", "?")
        if (n.get("parameterBulidType") or "").lower() == "dsl":
            # DSL node — scripts are .json, not .java, skip.
            continue
        for key in ("scriptId", "executeScriptId", "assertScriptId", "inputScriptId"):
            v = n.get(key)
            if isinstance(v, int):
                out.setdefault(v, f"{nid}({ntype}).{key}")
        for k, v in (n.get("inputScriptIds") or {}).items():
            if isinstance(v, int):
                out.setdefault(v, f"{nid}({ntype}).inputScriptIds[{k}]")
    return out


def cmd_rename_node(args: argparse.Namespace) -> int:
    """Rename a node's id and propagate the change everywhere.

    Steps:
      1. Update node.id / node.code in processDefine.json
      2. Rewrite every line.sourceRef / line.targetRef that pointed at it
      3. Patch any Java source under <api_dir>/script that uses
         `@YqnResource("oldId")`, substituting the new id

    Honours the global --dry-run: on dry-run, shows the unified diff of every
    modified file without touching anything.
    """
    path, pd = load_pd(args.api_dir)
    api_dir = _api_dir_from_pd_path(path)
    node = find_node(pd, args.old_id)  # raises if not found
    new_id = args.new_id
    if args.old_id == new_id:
        raise SystemExit("--new-id must differ from --old-id")
    # Conflict check.
    for n in pd.get("nodes", []):
        if n.get("id") == new_id:
            raise SystemExit(f"--new-id {new_id!r} already exists in the flow")

    # 1/2 update JSON.
    node["id"] = new_id
    node["code"] = new_id
    rewritten_edges = 0
    for ln in pd.get("lines", []):
        if ln.get("sourceRef") == args.old_id:
            ln["sourceRef"] = new_id
            rewritten_edges += 1
        if ln.get("targetRef") == args.old_id:
            ln["targetRef"] = new_id
            rewritten_edges += 1
    save_pd(path, pd)

    # 3. Scan Java source under <api_dir>/script and patch @YqnResource("oldId").
    #    Also handle the less common `@YqnResource(value = "oldId")` form.
    java_changes = 0
    script_dir = api_dir / "script"
    pattern = _re.compile(
        r'(@YqnResource\s*\(\s*(?:value\s*=\s*)?")' + _re.escape(args.old_id) + r'(")'
    )
    if not args.skip_java and script_dir.is_dir():
        for f in sorted(script_dir.glob("Script_*.java")):
            try:
                old_text = f.read_text(encoding="utf-8")
            except OSError as e:
                print(f"[warn] cannot read {f}: {e}", file=sys.stderr)
                continue
            new_text, n_subs = pattern.subn(r'\1' + new_id + r'\2', old_text)
            if n_subs == 0:
                continue
            java_changes += n_subs
            if is_dry_run():
                _print_diff(f, old_text, new_text, label=f.name)
            else:
                f.write_text(new_text, encoding="utf-8")

    tag = "[dry-run] would rename" if is_dry_run() else "[*] renamed"
    print(
        f"{tag}: {args.old_id} -> {new_id} "
        f"(edges rewritten: {rewritten_edges}, @YqnResource refs patched: {java_changes})"
    )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    """Run a batch of static checks against a processDefine.json.

    Exit code 0 when no issues; 1 when warnings only; 2 when errors.
    """
    path, pd = load_pd(args.api_dir)
    api_dir = _api_dir_from_pd_path(path)
    nbi = nodes_by_id(pd)
    nodes = pd.get("nodes", [])
    lines = pd.get("lines", [])

    errors: list[str] = []
    warnings: list[str] = []

    # 0. Top-level `process` metadata (registration / codegen hooks).
    proc = pd.get("process")
    if isinstance(proc, dict):
        pid = proc.get("id")
        if pid in (None, "", 0, "0"):
            errors.append(
                "process.id is missing or placeholder — fix via init-contract --process-id "
                "or set process.id to the real API snowflake id"
            )
        if not (proc.get("packageName") or "").strip():
            warnings.append("process.packageName is empty — confirm against the ops contract")
        if not (proc.get("requestClassName") or "").strip():
            warnings.append("process.requestClassName is missing")
        if not (proc.get("responseClassName") or "").strip():
            warnings.append("process.responseClassName is missing")
    elif proc is not None:
        warnings.append("`process` field is not an object — unexpected for api contracts")

    # 1. Duplicate node ids / edge ids.
    seen_ids: set[str] = set()
    for n in nodes:
        nid = n.get("id")
        if not nid:
            errors.append(f"node without id: {n}")
        elif nid in seen_ids:
            errors.append(f"duplicate node id: {nid}")
        else:
            seen_ids.add(nid)

    seen_edge_ids: set[str] = set()
    for ln in lines:
        eid = ln.get("id")
        if not eid:
            warnings.append(f"edge without id: {ln.get('sourceRef')} -> {ln.get('targetRef')}")
        elif eid in seen_edge_ids:
            errors.append(f"duplicate edge id: {eid}")
        else:
            seen_edge_ids.add(eid)

    # 2. Node.id == Node.code (engine invariant).
    for n in nodes:
        if n.get("id") and n.get("code") and n["id"] != n["code"]:
            errors.append(
                f"node {n['id']}: `code` ({n.get('code')!r}) != `id` — engine will mis-route"
            )

    # 3. Upload metadata required by ops for data-access nodes.
    for n in nodes:
        node_type = n.get("type")
        if node_type not in {"model", "generalDataQueryService"}:
            continue
        object_id = n.get("objectId")
        if object_id in (None, "", 0, "0"):
            errors.append(
                f"node {n.get('id', '?')} ({node_type}) is missing objectId — "
                "ops upload will reject this node"
            )

    # 3b. Msg nodes should have complete MQ metadata.
    for n in nodes:
        if n.get("type") != "msg":
            continue
        nid = n.get("id", "?")
        for key in ("connection", "exchange", "routingKey"):
            if not str(n.get(key) or "").strip():
                errors.append(f"node {nid} (msg) is missing {key}")
        if n.get("scriptId") in (None, "", 0, "0"):
            errors.append(f"node {nid} (msg) is missing scriptId")
        if n.get("modelId") in (None, "", 0, "0"):
            warnings.append(
                f"node {nid} (msg) is missing modelId — "
                "recommend filling it from /mq/model/list before upload"
            )
        if not str(n.get("modelName") or "").strip():
            warnings.append(
                f"node {nid} (msg) is missing modelName — "
                "recommend filling it from /mq/model/list before upload"
            )

    # 4. Dangling edges (sourceRef / targetRef not in nodes).
    for ln in lines:
        s = ln.get("sourceRef")
        t = ln.get("targetRef")
        if not s or s not in nbi:
            errors.append(f"edge {ln.get('id', '?')}: sourceRef={s!r} not found in nodes")
        if not t or t not in nbi:
            errors.append(f"edge {ln.get('id', '?')}: targetRef={t!r} not found in nodes")

    # 5. Invalid choiceValue per source-node type.
    for ln in lines:
        s = ln.get("sourceRef")
        if s not in nbi:
            continue
        allowed = valid_edge_choice_values(nbi[s])
        cv = ln.get("choiceValue")
        if allowed is not None and cv is not None and cv not in allowed:
            errors.append(
                f"edge {s}->{ln.get('targetRef')}: choiceValue={cv!r} not in {allowed} "
                f"(source type {nbi[s].get('type')})"
            )

    # 6. Gateway pairing.
    parallel_count = sum(1 for n in nodes if n.get("type") == "parallelGatewayV2")
    complex_count = sum(1 for n in nodes if n.get("type") == "complexGateway")
    if parallel_count and complex_count == 0:
        warnings.append(
            f"{parallel_count} parallelGatewayV2 node(s) but no complexGateway to join them; "
            "the flow may not terminate correctly"
        )

    # catchStarted without catchEnded (or vice versa).
    catch_started = sum(1 for n in nodes if n.get("type") == "catchStarted")
    catch_ended = sum(1 for n in nodes if n.get("type") == "catchEnded")
    if catch_started != catch_ended:
        warnings.append(
            f"catchStarted={catch_started} but catchEnded={catch_ended} — "
            "exception handling blocks should come in pairs"
        )

    # 7. Reachability from startEvent and to endEvent.
    starts = [n["id"] for n in nodes if n.get("type") == "startEvent"]
    ends = [n["id"] for n in nodes if n.get("type") == "endEvent"]
    if not starts:
        errors.append("no startEvent node found — the engine needs exactly one entry")
    if not ends:
        errors.append("no endEvent node found — the engine needs at least one exit")

    # forward reach from startEvents
    fwd: dict[str, list[str]] = {}
    rev: dict[str, list[str]] = {}
    for ln in lines:
        s, t = ln.get("sourceRef"), ln.get("targetRef")
        if s and t:
            fwd.setdefault(s, []).append(t)
            rev.setdefault(t, []).append(s)

    def _bfs(seeds: list[str], adjacency: dict[str, list[str]]) -> set[str]:
        seen: set[str] = set(seeds)
        stack = list(seeds)
        while stack:
            cur = stack.pop()
            for nxt in adjacency.get(cur, []):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    reach_from_start = _bfs(starts, fwd) if starts else set()
    reach_to_end = _bfs(ends, rev) if ends else set()

    for n in nodes:
        nid = n.get("id")
        if not nid:
            continue
        t = n.get("type")
        # Skip textAnnotation — it's metadata, not part of the flow.
        if t == "textAnnotation":
            continue
        if starts and nid not in reach_from_start:
            warnings.append(f"node {nid} ({t}) is unreachable from startEvent")
        if ends and nid not in reach_to_end and t != "endEvent":
            warnings.append(f"node {nid} ({t}) cannot reach any endEvent")

    # 8. scriptId references with no corresponding Script_<id>.java file.
    script_dir = api_dir / "script"
    required = _collect_required_script_ids(pd)
    if required and not args.skip_script_files:
        if not script_dir.is_dir():
            warnings.append(
                f"script directory not found at {script_dir}; "
                f"{len(required)} scriptIds are referenced but no .java files exist yet"
            )
        else:
            existing: set[int] = set()
            for f in script_dir.glob("Script_*.java"):
                stem = f.stem  # Script_12345
                try:
                    existing.add(int(stem[len("Script_"):]))
                except ValueError:
                    continue
            for sid, ctx in required.items():
                if sid not in existing:
                    errors.append(
                        f"scriptId {sid} referenced by {ctx} but {script_dir}/Script_{sid}.java is missing"
                    )
            # Orphan .java files (present but not referenced).
            for sid in existing:
                if sid not in required:
                    warnings.append(
                        f"Script_{sid}.java exists but no node references it (orphan)"
                    )

    # 9. Duplicate scriptIds across nodes.
    script_id_refs: dict[int, list[str]] = {}
    for n in nodes:
        nid = n.get("id", "?")
        for key in ("scriptId", "executeScriptId", "assertScriptId", "inputScriptId"):
            v = n.get(key)
            if isinstance(v, int):
                script_id_refs.setdefault(v, []).append(f"{nid}.{key}")
        for k, v in (n.get("inputScriptIds") or {}).items():
            if isinstance(v, int):
                script_id_refs.setdefault(v, []).append(f"{nid}.inputScriptIds[{k}]")
    for sid, refs in script_id_refs.items():
        if len(refs) > 1:
            errors.append(f"scriptId {sid} referenced by multiple sites: {refs}")

    # Print report.
    def _dump(section: str, items: list[str]) -> None:
        if not items:
            return
        print(f"## {section} ({len(items)})")
        for it in items:
            print(f"  - {it}")
        print()

    api_name = api_dir.name
    print(f"# validate: {api_name}")
    print(f"nodes={len(nodes)} edges={len(lines)} scriptIds-referenced={len(required)}")
    print()
    _dump("ERRORS", errors)
    _dump("WARNINGS", warnings)
    if not errors and not warnings:
        print("all checks passed")
        return 0
    print(f"SUMMARY: errors={len(errors)} warnings={len(warnings)}")
    return 2 if errors else 1


def cmd_login(args: argparse.Namespace) -> int:
    """Drive playwright-cli to log into passport.iyunquna.com and persist the
    resulting session cookie to ~/.cache/yqn-composer/cookie.txt.

    Default mode is **manual**: a real (headed) browser pops up with the login
    page and the user logs in by hand (account / password / 2FA); the cookie is
    captured automatically once the page redirects to ops.iyunquna.com. If both
    --account and --password (or $YQN_COMPOSER_USER/$YQN_COMPOSER_PASSWORD) are
    given, it falls back to automated form-filling.

    After this, every subsequent `process_edit.py` invocation will
    transparently use the cached cookie (no need to `export YQN_COMPOSER_COOKIE`).
    """
    import subprocess

    account = args.account or os.environ.get("YQN_COMPOSER_USER")
    password = args.password or os.environ.get("YQN_COMPOSER_PASSWORD")
    manual = bool(getattr(args, "manual", False) or not (account and password))

    script = Path(__file__).parent / "playwright_login.py"
    if not script.exists():
        raise SystemExit(
            f"helper not found: {script}. Your process_edit.py install is incomplete."
        )

    env = os.environ.copy()
    # The helper picks manual vs automated by presence of credentials; keep them
    # out of the env in manual mode so a stray env var can't trigger auto-fill.
    if manual:
        env.pop("YQN_COMPOSER_USER", None)
        env.pop("YQN_COMPOSER_PASSWORD", None)
        env["YQN_COMPOSER_MANUAL"] = "1"
        # Give the user time to log in; leave headroom under the subprocess timeout.
        env["YQN_COMPOSER_LOGIN_TIMEOUT"] = str(max(30, args.timeout - 20))
        print("[*] 即将弹出浏览器登录页，请在窗口中手动登录……", file=sys.stderr)
    else:
        env["YQN_COMPOSER_USER"] = account
        env["YQN_COMPOSER_PASSWORD"] = password
        print(f"[*] logging in as {account!r} via playwright...", file=sys.stderr)

    try:
        # Stream the helper's stderr live (so the manual-login prompt shows up
        # immediately); capture only stdout, which is just the cookie string.
        proc = subprocess.run(
            [sys.executable, str(script)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=None,
            text=True,
            timeout=args.timeout,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(f"login timed out after {args.timeout}s")

    if proc.returncode != 0:
        raise SystemExit(f"login failed (exit {proc.returncode})")
    # The helper logs progress to stderr; stdout is just the cookie string.
    cookie = (proc.stdout or "").strip()
    if not cookie:
        raise SystemExit("login produced no cookie")

    out_path = _default_cookie_path()
    if is_dry_run():
        print(f"[dry-run] would save {len(cookie)}-byte cookie to {out_path} "
              f"(mode 0600)", file=sys.stderr)
        return 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Permissions: 0600 — cookie is a credential.
    out_path.write_text(cookie, encoding="utf-8")
    try:
        os.chmod(out_path, 0o600)
    except OSError:
        pass
    print(f"[*] cookie ({len(cookie)} bytes) saved to {out_path}")
    print("    future process_edit.py invocations will pick it up automatically.")
    return 0


# --------------------------------------------------------------------------- #
# Schema subcommands (req.json / resp.json)
# --------------------------------------------------------------------------- #


def _short_java(fqn: str | None) -> str:
    if not fqn:
        return "?"
    # Keep generics visible but strip packages.
    def strip(m: _re.Match) -> str:
        return m.group(0).rsplit(".", 1)[-1]
    return _re.sub(r"[a-zA-Z_][\w.]*", strip, fqn)


def _format_type(prop: dict) -> str:
    """Pretty type for schema-list: e.g. `Long`, `List<SkuInfoVO>`, `IdAndDescDTO (ext)`."""
    jt = prop.get("javaType")
    if prop.get("existingJavaType"):
        return f"{_short_java(jt)} (ext)"
    if jt:
        return _short_java(jt)
    t = prop.get("type")
    return t or "?"


def _render_schema_tree(
    props: dict, required: set[str], indent: int, lines: list[str]
) -> None:
    for name, prop in (props or {}).items():
        if not isinstance(prop, dict):
            continue
        pad = "  " * indent
        req_mark = "*" if name in required else " "
        desc = prop.get("description", "")
        desc_tail = f"  -- {desc}" if desc else ""
        lines.append(f"{pad}{req_mark} {name}: {_format_type(prop)}{desc_tail}")
        # Recurse into inline subtypes (not existingJavaType).
        sub_props = None
        sub_required = set(prop.get("required") or [])
        if prop.get("type") == "object" and not prop.get("existingJavaType"):
            sub_props = prop.get("properties") or {}
        elif prop.get("type") == "array":
            items = prop.get("items") or {}
            if items.get("type") == "object" and not items.get("existingJavaType"):
                sub_props = items.get("properties") or {}
                sub_required = set(items.get("required") or [])
        if sub_props:
            _render_schema_tree(sub_props, sub_required, indent + 1, lines)


def _make_property_from_spec(entry: dict) -> dict:
    """Build a schema property fragment from an `init-contract` spec entry.

    Entry shape:
        {"name": "...", "type": "...", "description": "?", "required": false, "disabled": false}
    """
    if "type" not in entry:
        raise SystemExit(f"field spec missing `type`: {entry}")
    frag = _parse_type_spec(entry["type"])
    if entry.get("description"):
        frag["description"] = entry["description"]
    if entry.get("disabled"):
        frag["disabled"] = True
    return frag


def _apply_spec_inplace(schema: dict, spec: dict, *, schema_label: str) -> None:
    """Merge a spec (fields + subtypes) into `schema` in-place.

    The spec is applied in two passes:
      1. `fields` — each one is appended to the top-level `properties`. Any
         bare-identifier type (e.g. "WarehouseVO") creates a shell nested
         object with empty `properties`, ready to receive subtype fields.
      2. `subtypes` — for every declared subtype name, find its shell node in
         the schema (via `_find_class_node`) and populate its `properties`
         with the listed fields.

    Finally, validate that every bare-identifier subtype referenced by any
    field has either been defined in `subtypes` OR exists as an external FQN
    (caught earlier by `_parse_type_spec`). Undefined subtypes raise a clear
    error instead of silently generating broken Java.
    """
    if not isinstance(spec, dict):
        raise SystemExit(f"{schema_label} spec must be a JSON object, got {type(spec).__name__}")

    # Pass 1: top-level fields.
    top_props = schema.setdefault("properties", {})
    top_req = schema.setdefault("required", [])
    for entry in spec.get("fields") or []:
        name = entry.get("name")
        if not name:
            raise SystemExit(f"{schema_label} field missing `name`: {entry}")
        if name in top_props:
            raise SystemExit(f"{schema_label} duplicate field `{name}`")
        top_props[name] = _make_property_from_spec(entry)
        if entry.get("required") and name not in top_req:
            top_req.append(name)

    # Pass 2: subtypes.
    subtypes = spec.get("subtypes") or {}
    if subtypes and not isinstance(subtypes, dict):
        raise SystemExit(f"{schema_label} `subtypes` must be an object/dict")
    for cls_name, fields in subtypes.items():
        if not isinstance(fields, list):
            raise SystemExit(f"{schema_label} subtype `{cls_name}` must be a list of fields")
        node = _find_class_node(schema, cls_name)
        if node is None:
            raise SystemExit(
                f"{schema_label} subtype `{cls_name}` is not referenced by any field. "
                f"Add a top-level or parent field with `--type {cls_name}` (or "
                f"`--type list<{cls_name}>`) first."
            )
        cls_props = node.setdefault("properties", {})
        cls_req = node.setdefault("required", [])
        for entry in fields:
            name = entry.get("name")
            if not name:
                raise SystemExit(f"{schema_label} subtype `{cls_name}` field missing `name`: {entry}")
            if name in cls_props:
                raise SystemExit(
                    f"{schema_label} duplicate field `{name}` in subtype `{cls_name}`"
                )
            cls_props[name] = _make_property_from_spec(entry)
            if entry.get("required") and name not in cls_req:
                cls_req.append(name)

    # Pass 3: validate every bare-identifier subtype reference is defined.
    referenced: set[str] = set()

    def _collect_refs(node: Any) -> None:
        if not isinstance(node, dict):
            return
        jt = node.get("javaType")
        if (
            node.get("type") == "object"
            and jt
            and not node.get("existingJavaType")
            and "." not in jt
        ):
            referenced.add(jt)
        for v in (node.get("properties") or {}).values():
            _collect_refs(v)
        items = node.get("items")
        if items is not None:
            _collect_refs(items)

    _collect_refs(schema)
    root_name = _schema_root_class_name(schema, "req")  # side doesn't matter here
    referenced.discard(root_name)
    referenced.discard("RequestModel")
    referenced.discard("ResponseModel")
    undefined = [
        name for name in referenced
        if not (node := _find_class_node(schema, name)) or not node.get("properties")
    ]
    if undefined:
        raise SystemExit(
            f"{schema_label} references undefined subtype(s) {undefined}. "
            f"Either declare their fields under `subtypes.<ClassName>: [...]`, "
            f"or use a fully-qualified class name (e.g. com.yqn.cpf.dto.IdAndDescDTO) "
            f"to reference an external class."
        )


def _load_spec_arg(inline: str | None, file_path: str | None, label: str) -> dict:
    """Return a spec dict from either an inline JSON string or a file path.

    Returns `{}` when neither is provided (i.e. caller wants an empty schema).
    """
    if inline and file_path:
        raise SystemExit(f"--{label}-spec and --{label}-spec-file are mutually exclusive")
    if inline:
        try:
            return json.loads(inline)
        except json.JSONDecodeError as e:
            raise SystemExit(f"--{label}-spec is not valid JSON: {e}")
    if file_path:
        p = Path(file_path)
        if not p.exists():
            raise SystemExit(f"--{label}-spec-file not found: {p}")
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise SystemExit(f"--{label}-spec-file is not valid JSON ({p}): {e}")
    return {}


def build_process_metadata(
    *,
    process_id: str,
    package_name: str,
    request_class_name: str = "RequestModel",
    response_class_name: str = "ResponseModel",
    process_type: str = "api",
) -> dict[str, Any]:
    """Build the `process` object that sits at the top level of processDefine.json.

    Field names mirror the low-code engine (camelCase). `id` is stored as a
    string so 16-digit snowflakes round-trip safely in JSON tools.
    """
    return {
        "id": str(process_id),
        "packageName": package_name,
        "type": process_type,
        "requestClassName": request_class_name,
        "responseClassName": response_class_name,
    }


def _make_empty_process_define(process_meta: dict[str, Any]) -> dict:
    """Return a minimal processDefine.json: startEvent -> endEvent."""
    node_ids: set[str] = set()
    edge_ids: set[str] = set()
    start_id = gen_node_id("startEvent", node_ids)
    node_ids.add(start_id)
    end_id = gen_node_id("endEvent", node_ids)
    node_ids.add(end_id)
    flow_id = gen_edge_id(edge_ids)
    return {
        "process": process_meta,
        "nodes": [
            {
                "id": start_id,
                "type": "startEvent",
                "diagram": {"x": "592", "y": "-238", "width": "36", "height": "36"},
                "code": start_id,
            },
            {
                "id": end_id,
                "type": "endEvent",
                "diagram": {"x": "592", "y": "100", "width": "36", "height": "36"},
                "code": end_id,
            },
        ],
        "lines": [
            {
                "id": flow_id,
                "type": "sequenceFlow",
                "code": flow_id,
                "name": "",
                "diagram": [
                    {"x": "610", "y": "-202"},
                    {"x": "610", "y": "100"},
                ],
                "sourceRef": start_id,
                "targetRef": end_id,
            }
        ],
    }


def cmd_init_contract(args: argparse.Namespace) -> int:
    """Scaffold a complete new contract (api_<id>/ directory) in one command.

    Produces:
      - processDefine.json    (minimal startEvent -> endEvent)
      - req/req.json          (from --req-spec / --req-spec-file)
      - req/req_jdefine.json
      - req/RequestModel.java
      - resp/resp.json        (from --resp-spec / --resp-spec-file)
      - resp/resp_jdefine.json
      - resp/ResponseModel.java + <SubType>.java for each spec subtype
      - script/               (empty directory)

    After this, AI can call add-node / schema-add-field to enrich the contract.
    """
    api_dir = Path(args.contract_dir)
    if api_dir.exists() and any(api_dir.iterdir()) and not args.force:
        raise SystemExit(
            f"{api_dir} is not empty; pass --force to overwrite existing files"
        )

    title = args.title or ""

    pkg = args.package_name if args.package_name else api_dir.name
    if args.process_id is not None:
        proc_id_str = str(args.process_id).strip()
    else:
        proc_id_str = str(gen_script_id(set()))
    req_cls = args.request_class_name or "RequestModel"
    resp_cls = args.response_class_name or "ResponseModel"
    proc_meta = build_process_metadata(
        process_id=proc_id_str,
        package_name=pkg,
        request_class_name=req_cls,
        response_class_name=resp_cls,
        process_type=args.process_type,
    )

    # 1. Build req / resp schemas in memory from the specs.
    req_spec = _load_spec_arg(args.req_spec, args.req_spec_file, "req")
    resp_spec = _load_spec_arg(args.resp_spec, args.resp_spec_file, "resp")

    req_schema: dict = {"type": "object", "title": title, "properties": {}, "required": []}
    resp_schema: dict = {"type": "object", "title": title, "properties": {}, "required": []}

    if req_spec:
        _apply_spec_inplace(req_schema, req_spec, schema_label="req")
    if resp_spec:
        _apply_spec_inplace(resp_schema, resp_spec, schema_label="resp")

    # 2. Create directory structure.
    if is_dry_run():
        print(f"[dry-run] would create {api_dir}/ with req/, resp/, script/", file=sys.stderr)
    else:
        (api_dir / "req").mkdir(parents=True, exist_ok=True)
        (api_dir / "resp").mkdir(parents=True, exist_ok=True)
        (api_dir / "script").mkdir(parents=True, exist_ok=True)

    # 3. Write schemas (save_schema honors dry-run).
    _save_schema(api_dir / "req" / "req.json", req_schema)
    _save_schema(api_dir / "resp" / "resp.json", resp_schema)

    # 4. Write processDefine.json (minimal start -> end).
    pd_path = api_dir / "processDefine.json"
    pd = _make_empty_process_define(proc_meta)
    save_pd(pd_path, pd)

    # 5. Regenerate Java + _jdefine.json from the in-memory schemas. Going
    #    through the in-memory variant instead of _regenerate_java is essential
    #    for --dry-run: in dry-run mode, the earlier _save_schema calls emit
    #    diffs but don't write to disk, so a disk-re-read would fail.
    _regenerate_java_from_schema(
        api_dir, "req", req_schema, api_dir / "req" / "req_jdefine.json"
    )
    _regenerate_java_from_schema(
        api_dir, "resp", resp_schema, api_dir / "resp" / "resp_jdefine.json"
    )

    print(f"[*] scaffolded contract at {api_dir}" +
          (" (dry-run)" if is_dry_run() else ""))
    # Quick field summary for the caller's log.
    def _count(schema: dict) -> int:
        n = len(schema.get("properties") or {})
        for v in (schema.get("properties") or {}).values():
            if isinstance(v, dict):
                if v.get("type") == "object" and not v.get("existingJavaType"):
                    n += len(v.get("properties") or {})
                elif v.get("type") == "array":
                    items = v.get("items") or {}
                    if items.get("type") == "object" and not items.get("existingJavaType"):
                        n += len(items.get("properties") or {})
        return n
    print(f"    req fields = {len(req_schema.get('properties') or {})} "
          f"(incl. subtypes = {_count(req_schema)})")
    print(f"    resp fields = {len(resp_schema.get('properties') or {})} "
          f"(incl. subtypes = {_count(resp_schema)})")
    print(
        f"    process.id = {proc_meta['id']}  "
        f"packageName = {proc_meta['packageName']!r}  "
        f"req/resp = {proc_meta['requestClassName']}/{proc_meta['responseClassName']}"
    )
    return 0


# Keys accepted inside each object of an `apply-flow` JSON/YAML `nodes` array.
# They mirror argparse `dest` names for `add-node` (underscore_case in files).
_FLOW_STEP_ALLOWED_KEYS: frozenset[str] = frozenset({
    "type", "name", "id", "after", "before", "between",
    "mapper", "method", "param", "execute_script", "return_type", "entity_code",
    "object_id", "method_type", "show_vo", "selected_path", "script_id",
    "choice_def", "router_script", "app_name", "path", "dep_req_class",
    "dep_resp_class", "input_script", "assert_script", "integrate_app_id",
    "integrate_api_name", "repo", "connection", "exchange", "routing_key",
    "enable_after_commit", "msg_model_id", "msg_model_name", "msg_app_id",
    "process_id", "request_type", "response_type",
    "child_host_app_id", "child_process_name",
})
_FLOW_STEP_BOOL_KEYS: frozenset[str] = frozenset({
    "execute_script", "router_script", "input_script", "assert_script",
    "enable_after_commit",
})
_FLOW_STEP_REPEAT_KEYS: frozenset[str] = frozenset({"param", "show_vo", "selected_path"})
_FLOW_STEP_IGNORE_KEYS: frozenset[str] = frozenset({"comment", "note", "description"})


def _load_flow_file(path: Path) -> dict[str, Any]:
    """Load a describe-flow JSON or YAML document."""
    text = path.read_text(encoding="utf-8")
    suf = path.suffix.lower()
    if suf in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore[import-untyped]
        except ImportError:
            raise SystemExit(
                "YAML flow files require PyYAML: pip install pyyaml\n"
                "Alternatively, save the flow as `.json`."
            )
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise SystemExit("flow file top-level must be a JSON object")
    return data


def _flow_step_to_argv(step: dict[str, Any]) -> list[str]:
    """Tokens after `add-node` for argparse (excluding global flags and api_dir)."""
    if "type" not in step:
        raise SystemExit("each flow step requires a `type` field")
    out: list[str] = ["--type", str(step["type"])]
    for key in sorted(step.keys()):
        if key == "type" or key in _FLOW_STEP_IGNORE_KEYS:
            continue
        if key not in _FLOW_STEP_ALLOWED_KEYS:
            raise SystemExit(
                f"unknown key in flow step: {key!r}\n"
                f"  Allowed dest names: {', '.join(sorted(_FLOW_STEP_ALLOWED_KEYS))}"
            )
        val = step[key]
        if val is None:
            continue
        flag = "--" + key.replace("_", "-")
        if key in _FLOW_STEP_REPEAT_KEYS:
            for item in (val if isinstance(val, list) else [val]):
                out.extend([flag, str(item)])
            continue
        if key == "between":
            if not isinstance(val, (list, tuple)) or len(val) != 2:
                raise SystemExit(f"`between` must be [sourceRef, targetRef], got {val!r}")
            out.extend([flag, str(val[0]), str(val[1])])
            continue
        if key in _FLOW_STEP_BOOL_KEYS:
            if val:
                out.append(flag)
            continue
        if isinstance(val, (dict, list)):
            out.extend([flag, json.dumps(val, ensure_ascii=False)])
            continue
        out.extend([flag, str(val)])
    return out


def _argv_with_globals(api_dir: str | Path, tail: list[str], g: argparse.Namespace) -> list[str]:
    """Build a full argv slice for `parse_args` (no program name)."""
    out: list[str] = [str(api_dir)]
    if getattr(g, "dry_run", False):
        out.append("--dry-run")
    if getattr(g, "cookie", None):
        out.extend(["--cookie", g.cookie])
    if getattr(g, "app_id", None):
        out.extend(["--app-id", str(g.app_id)])
    if getattr(g, "offline", False):
        out.append("--offline")
    out.extend(tail)
    return out


def cmd_apply_flow(args: argparse.Namespace) -> int:
    """Insert multiple `add-node` steps from one JSON/YAML file (linear flow).

    Each object in `nodes` uses the same field names as `add-node` argparse dests
    (`mapper`, `execute_script`, `integrate_app_id`, ...). The first node is
    spliced on the direct startEvent→endEvent edge when present; later nodes are
    chained with `--after` the previously inserted id. Override any step with
    explicit `after` / `before` / `between`.
    """
    flow_path = Path(args.file)
    if not flow_path.is_file():
        raise SystemExit(f"--file not found: {flow_path}")
    spec = _load_flow_file(flow_path)
    nodes = spec.get("nodes")
    if not isinstance(nodes, list) or len(nodes) < 1:
        raise SystemExit("flow file must contain a non-empty `nodes` array")

    path, pd = load_pd(args.api_dir)
    starts = [n["id"] for n in pd.get("nodes", []) if n.get("type") == "startEvent"]
    ends = [n["id"] for n in pd.get("nodes", []) if n.get("type") == "endEvent"]
    if len(starts) != 1:
        raise SystemExit(
            f"apply-flow requires exactly one startEvent (found {len(starts)})"
        )
    if not ends:
        raise SystemExit("apply-flow requires at least one endEvent")
    start_id = starts[0]
    end_id = ends[0]

    parser = build_parser()
    tail_id: str | None = None

    for i, raw in enumerate(nodes):
        if not isinstance(raw, dict):
            raise SystemExit(f"nodes[{i}] must be an object, got {type(raw).__name__}")
        step = copy.copy(raw)
        has_pos = any(step.get(k) is not None for k in ("after", "before", "between"))
        if not has_pos:
            if i == 0:
                if not find_edge(pd, start_id, end_id):
                    raise SystemExit(
                        "apply-flow cannot auto-place the first node: no direct edge "
                        f"{start_id!r} -> {end_id!r}. "
                        "Either start from a minimal start→end scaffold, or set "
                        "`between: [fromId, toId]` / `after` on the first step."
                    )
                step["between"] = [start_id, end_id]
            else:
                if tail_id is None:
                    raise SystemExit("apply-flow internal error: missing tail_id")
                step["after"] = tail_id
        cli_tail = ["add-node", *_flow_step_to_argv(step)]
        inner = parser.parse_args(_argv_with_globals(args.api_dir, cli_tail, args))
        node_id, _, _, _ = add_node_inplace(pd, inner)
        save_pd(path, pd)
        tail_id = node_id
        print(f"[+] apply-flow [{i + 1}/{len(nodes)}] added {node_id} (type={step.get('type')})")

    print(f"[*] apply-flow finished: {len(nodes)} node(s) in {path.parent}")
    if not args.skip_validate:
        v = argparse.Namespace(
            api_dir=args.api_dir,
            skip_script_files=args.skip_script_files,
        )
        rc = cmd_validate(v)
        if rc != 0:
            print(
                "[*] validate reported issues — fix the graph or re-run with "
                "--skip-validate on apply-flow",
                file=sys.stderr,
            )
    return 0


def cmd_schema_list(args: argparse.Namespace) -> int:
    schema_path, jdefine_path, schema, jdefine = _load_schema(args.api_dir, args.in_)
    root_name = _schema_root_class_name(schema, args.in_)
    print(f"# {args.in_}.json — {root_name}  ({schema_path})")
    print(f"# jdefine classes: {jdefine}")
    print(f"# '*' marks required fields")
    print()
    props = schema.get("properties") or {}
    required = set(schema.get("required") or [])
    out: list[str] = []
    _render_schema_tree(props, required, 0, out)
    print("\n".join(out) if out else "(empty)")
    return 0


def _make_property_fragment(args: argparse.Namespace) -> dict:
    frag = _parse_type_spec(args.type)
    if args.description is not None:
        frag["description"] = args.description
    if args.disabled:
        frag["disabled"] = True
    return frag


def cmd_schema_add_field(args: argparse.Namespace) -> int:
    schema_path, jdefine_path, schema, jdefine = _load_schema(args.api_dir, args.in_)
    props = _find_class_props(schema, args.class_)
    if args.name in props:
        raise SystemExit(
            f"field {args.name!r} already exists in "
            f"{args.class_ or _schema_root_class_name(schema, args.in_)}. "
            "Use `schema-set-field` to modify it."
        )
    props[args.name] = _make_property_fragment(args)
    if args.required:
        req = _required_list_for(schema, args.class_)
        if args.name not in req:
            req.append(args.name)

    _save_schema(schema_path, schema)
    print(f"[+] added {args.name}: {args.type}" +
          (f" (class={args.class_})" if args.class_ else " (top-level)"))
    if not args.no_regen_java:
        _regenerate_java(args.api_dir, args.in_)
    return 0


def cmd_schema_remove_field(args: argparse.Namespace) -> int:
    schema_path, jdefine_path, schema, jdefine = _load_schema(args.api_dir, args.in_)
    props = _find_class_props(schema, args.class_)
    if args.name not in props:
        raise SystemExit(f"field {args.name!r} not found")
    del props[args.name]
    req = _required_list_for(schema, args.class_)
    if args.name in req:
        req.remove(args.name)
    _save_schema(schema_path, schema)
    print(f"[-] removed {args.name}" +
          (f" (class={args.class_})" if args.class_ else " (top-level)"))
    if not args.no_regen_java:
        _regenerate_java(args.api_dir, args.in_)
    return 0


def cmd_schema_set_field(args: argparse.Namespace) -> int:
    schema_path, jdefine_path, schema, jdefine = _load_schema(args.api_dir, args.in_)
    props = _find_class_props(schema, args.class_)
    if args.name not in props:
        raise SystemExit(f"field {args.name!r} not found")
    prop = props[args.name]
    if args.description is not None:
        prop["description"] = args.description
    if args.type:
        # Preserve description/disabled/existing fields when only the type changes.
        new_frag = _parse_type_spec(args.type)
        # Keep any user-edited description/disabled flag
        for carry in ("description", "disabled"):
            if carry in prop and carry not in new_frag:
                new_frag[carry] = prop[carry]
        props[args.name] = new_frag
    if args.required is not None:
        req = _required_list_for(schema, args.class_)
        if args.required:
            if args.name not in req:
                req.append(args.name)
        else:
            if args.name in req:
                req.remove(args.name)
    _save_schema(schema_path, schema)
    print(f"[*] updated {args.name}" +
          (f" (class={args.class_})" if args.class_ else " (top-level)"))
    if not args.no_regen_java:
        _regenerate_java(args.api_dir, args.in_)
    return 0


# --------------------------------------------------------------------------- #
# Java codegen (regenerate-java)
# --------------------------------------------------------------------------- #


def _collect_inline_classes(schema: dict, side_root_name: str) -> dict[str, tuple[dict, dict]]:
    """Traverse the schema and return every inline class that needs to be generated.

    Returns a dict mapping class-name -> (container_node, properties_dict), in
    **post-order** (leaf classes first, the root last). This matches the
    engine-emitted `_jdefine.json` ordering ("dependencies before dependents"),
    so regeneration produces byte-identical jdefine files.

    External classes (with `existingJavaType`) are skipped.
    """
    out: dict[str, tuple[dict, dict]] = {}

    def _walk(node: Any) -> None:
        if not isinstance(node, dict):
            return
        # Descend first — post-order => deepest classes emitted first.
        for v in (node.get("properties") or {}).values():
            _walk(v)
        items = node.get("items")
        if items is not None:
            _walk(items)
        # Emit this class if it's an inline (non-external) generated type.
        if (
            node.get("type") == "object"
            and not node.get("existingJavaType")
            and node.get("javaType")
            and node.get("properties")
            and node is not schema
            and node["javaType"] not in out
        ):
            out[node["javaType"]] = (node, node.get("properties") or {})

    _walk(schema)
    # Root class last.
    out[side_root_name] = (schema, schema.get("properties") or {})
    return out


def _java_field_type(prop: dict) -> str:
    """Return the Java type string to emit for a property's field declaration."""
    if prop.get("existingJavaType"):
        # External class — use the class short name (we'll import the FQN).
        return _short_java(prop["existingJavaType"])
    # Array: List<ItemType>
    if prop.get("type") == "array":
        item = prop.get("items") or {}
        if item.get("existingJavaType"):
            return f"List<{_short_java(item['existingJavaType'])}>"
        if item.get("javaType"):
            # Use the short (possibly generated-locally) class name
            return f"List<{_short_java(item['javaType'])}>"
        # Fallback on primitive item types.
        prim = _JAVA_TYPE_BY_PRIMITIVE.get(item.get("type", ""))
        if prim:
            return f"List<{_short_java(prim)}>"
        return "List<Object>"
    # Object (inline subtype)
    if prop.get("type") == "object" and prop.get("javaType"):
        return _short_java(prop["javaType"])
    # Primitive via javaType
    if prop.get("javaType"):
        return _short_java(prop["javaType"])
    # Primitive via type only
    prim = _JAVA_TYPE_BY_PRIMITIVE.get(prop.get("type", ""))
    return _short_java(prim) if prim else "Object"


def _needs_import(fqn: str | None) -> bool:
    """True if `fqn` needs an explicit `import` (i.e. not auto-imported)."""
    return bool(fqn) and "." in fqn and not fqn.startswith("java.lang.")


def _imports_for_props(props: dict) -> set[str]:
    """Collect fully-qualified imports needed by a class's fields."""
    imports: set[str] = set()
    has_list = False
    for prop in props.values():
        if not isinstance(prop, dict):
            continue
        if prop.get("type") == "array":
            has_list = True
            item = prop.get("items") or {}
            if item.get("existingJavaType"):
                if _needs_import(item["existingJavaType"]):
                    imports.add(item["existingJavaType"])
            elif item.get("javaType") and _needs_import(item["javaType"]):
                imports.add(item["javaType"])
            else:
                prim = _JAVA_TYPE_BY_PRIMITIVE.get(item.get("type", ""))
                if _needs_import(prim):
                    imports.add(prim)
        elif prop.get("existingJavaType"):
            if _needs_import(prop["existingJavaType"]):
                imports.add(prop["existingJavaType"])
        elif prop.get("type") == "object" and prop.get("javaType"):
            if _needs_import(prop["javaType"]):
                imports.add(prop["javaType"])
        else:
            jt = prop.get("javaType") or _JAVA_TYPE_BY_PRIMITIVE.get(prop.get("type", ""))
            if _needs_import(jt):
                imports.add(jt)
    if has_list:
        imports.add("java.util.List")
        imports.add("java.util.ArrayList")
    return imports


def _render_java_class(
    *,
    package: str,
    class_name: str,
    props: dict,
    required: set[str],
    schema_title: str | None,
) -> str:
    imports = _imports_for_props(props)
    imports.add("io.swagger.annotations.ApiModelProperty")
    imports.add("lombok.AllArgsConstructor")
    imports.add("lombok.Builder")
    imports.add("lombok.Data")
    imports.add("lombok.NoArgsConstructor")

    # Import ordering: java.* first, then others, sorted within each group.
    java_imports = sorted(i for i in imports if i.startswith("java."))
    other_imports = sorted(i for i in imports if not i.startswith("java."))

    lines: list[str] = []
    lines.append("")
    lines.append(f"package {package};")
    lines.append("")
    for imp in java_imports:
        lines.append(f"import {imp};")
    for imp in other_imports:
        lines.append(f"import {imp};")
    lines.append("")  # single blank line between imports and javadoc/class
    # Class-level javadoc (only for the root class, when there's a title).
    if schema_title:
        lines.append("")  # match observed 2-blank gap before root class javadoc
        lines.append("/**")
        lines.append(f" * {schema_title}")
        lines.append(" * <p>")
        lines.append(" * ")
        lines.append(" * ")
        lines.append(" */")
    lines.append("@Data")
    lines.append("@NoArgsConstructor")
    lines.append("@Builder")
    lines.append("@AllArgsConstructor")
    lines.append(f"public class {class_name} {{")
    lines.append("")

    for name, prop in props.items():
        if not isinstance(prop, dict):
            continue
        desc = prop.get("description")
        is_required = name in required
        if desc:
            lines.append("    /**")
            lines.append(f"     * {desc}")
            if is_required:
                lines.append("     * (Required)")
            lines.append("     * ")
            lines.append("     */")
            lines.append(f'    @ApiModelProperty("{desc}")')
        field_type = _java_field_type(prop)
        # Lists get an initializer matching the observed style.
        if prop.get("type") == "array":
            item_type = field_type[len("List<"):-1] if field_type.startswith("List<") else "Object"
            lines.append(f"    public {field_type} {name} = new ArrayList<{item_type}>();")
        else:
            lines.append(f"    public {field_type} {name};")
    lines.append("")  # blank line before closing brace to match original style
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def _regenerate_java(api_dir_str: str, side: str) -> None:
    """Load the schema from disk and regenerate Java + jdefine."""
    schema_path, jdefine_path, schema, _jdefine = _load_schema(api_dir_str, side)
    _regenerate_java_from_schema(
        schema_path.parent.parent, side, schema, jdefine_path
    )


def _regenerate_java_from_schema(
    api_dir: Path, side: str, schema: dict, jdefine_path: Path
) -> None:
    """Regenerate Java & jdefine for an already-loaded schema.

    Used by both `regenerate-java` (which loads from disk) and `init-contract`
    (which holds the schema in memory and hasn't persisted yet — crucial for
    --dry-run to work end to end).
    """
    api_leaf = api_dir.name
    package = f"com.yqn.framework.composer.api.{api_leaf}.{side}"
    side_dir = api_dir / side

    root_class = _schema_root_class_name(schema, side)
    classes = _collect_inline_classes(schema, root_class)
    # `classes` is already ordered post-order (leaves first, root last), which
    # is exactly what _jdefine.json expects.
    new_jdefine = list(classes.keys())

    for class_name, (container, props) in classes.items():
        required = set(container.get("required") or [])
        is_root = class_name == root_class
        schema_title = schema.get("title") if is_root else None
        source = _render_java_class(
            package=package,
            class_name=class_name,
            props=props,
            required=required,
            schema_title=schema_title,
        )
        out_path = side_dir / f"{class_name}.java"
        if is_dry_run():
            old = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
            _print_diff(out_path, old, source, label=f"{side}/{out_path.name}")
        else:
            out_path.write_text(source, encoding="utf-8")

    # Remove stale .java files for classes no longer in the schema.
    declared = set(classes.keys())
    for existing in side_dir.glob("*.java"):
        if existing.stem not in declared:
            if is_dry_run():
                print(f"[dry-run] would delete obsolete {existing.name}", file=sys.stderr)
            else:
                existing.unlink()

    _save_jdefine(jdefine_path, new_jdefine)
    print(f"[*] regenerated {len(classes)} java class(es) under {side_dir}")


def cmd_regenerate_java(args: argparse.Namespace) -> int:
    _regenerate_java(args.api_dir, args.in_)
    return 0


def cmd_describe_integrate(args: argparse.Namespace) -> int:
    """Fetch & pretty-print the integrate_api record for (appId, apiName).

    Read-only preview of what would land in a serviceTask's methodObj — useful
    for `list before write` exploration.
    """
    info = get_mapper_index(args).lookup_integrate_api(
        args.integrate_app_id, args.integrate_api_name
    )
    if info is None:
        raise SystemExit(
            f"integrate_api not found for appId={args.integrate_app_id}, "
            f"apiName={args.integrate_api_name!r}."
        )
    # Strip the huge JSON schemas unless requested.
    trimmed = {k: v for k, v in info.items() if not (isinstance(v, str) and k.endswith("Schema"))}
    print(json.dumps(trimmed, indent=2, ensure_ascii=False))
    if args.show_schemas:
        for key in ("headSchema", "reqSchema", "respSchema"):
            if info.get(key):
                print(f"\n--- {key} ---")
                try:
                    schema = json.loads(info[key])
                    print(json.dumps(schema, indent=2, ensure_ascii=False))
                except (TypeError, json.JSONDecodeError):
                    print(info[key])
    return 0


def cmd_describe_method(args: argparse.Namespace) -> int:
    """Look up a Mapper.method in the cached index and print its metadata."""
    idx = get_mapper_index(args)
    mapper = idx.find_mapper(args.mapper)
    if not mapper:
        raise SystemExit(
            f"Mapper not found: {args.mapper}. "
            f"Try `list-mappers --grep <keyword>`; run `refresh-index` if your cache is stale."
        )
    method = idx.find_method(args.mapper, args.method)
    if not method:
        methods = idx.list_available_methods(args.mapper)
        raise SystemExit(
            f"Method {args.method!r} not found in {args.mapper}.\n"
            f"Available methods ({len(methods)}): "
            + (", ".join(methods) if methods else "(none)")
        )
    merged = idx.lookup_model(args.mapper, args.method) or {}
    print(f"# {args.mapper}.{args.method}")
    print(f"  objectId:     {merged.get('objectId')}")
    print(f"  methodType:   {merged.get('methodType')}  (4=selectByPrimaryKey, 6=selectByExample list, 14=selectOneByExample)")
    print(f"  returnType:   {_short_type(merged.get('returnType'))}")
    print(f"  entityCode:   {merged.get('entityCode')}")
    print("  parameters:")
    for p in merged.get("parameters") or []:
        print(f"    {p.get('name')}: {_short_type(p.get('type', '?'))}")
    if args.raw:
        print()
        print("# raw method record")
        print(json.dumps(method, indent=2, ensure_ascii=False))
    return 0


def cmd_describe_child_process(args: argparse.Namespace) -> int:
    """Preview a child-process record by (hostAppId, name-or-code)."""
    info = get_mapper_index(args).find_child_process(
        args.child_host_app_id, args.child_process_name
    )
    if info is None:
        raise SystemExit(
            f"child process not found: hostAppId={args.child_host_app_id}, "
            f"name={args.child_process_name!r}. "
            f"Try `list-child-processes --child-host-app-id {args.child_host_app_id} "
            f"--grep <keyword>` to search."
        )
    # Drop bulky fields unless requested.
    drop = set() if args.raw else {"processDefine"}
    trimmed = {k: v for k, v in info.items() if k not in drop}
    print(json.dumps(trimmed, indent=2, ensure_ascii=False))
    return 0


def cmd_describe_msg_model(args: argparse.Namespace) -> int:
    info = get_mapper_index(args).find_msg_model(args.msg_app_id, args.msg_model_name)
    if info is None:
        raise SystemExit(
            f"msg model not found: hostAppId={args.msg_app_id}, "
            f"name={args.msg_model_name!r}. "
            f"Try `list-msg-models --msg-app-id {args.msg_app_id} --grep <keyword>` to search."
        )
    print(json.dumps(info, indent=2, ensure_ascii=False))
    return 0


def cmd_list_child_processes(args: argparse.Namespace) -> int:
    idx = get_mapper_index(args)
    items = idx.list_child_processes(
        args.child_host_app_id,
        keyword=args.grep or "",
        page=1,
        size=args.limit,
    )
    if not items:
        raise SystemExit(
            f"No child processes found for hostAppId={args.child_host_app_id} "
            f"(grep={args.grep!r}). Make sure YQN_COMPOSER_COOKIE is set and the "
            f"app id is correct."
        )
    # Print a compact table: processId | processName | code | category
    print(f"{'processId':<22} {'processName':<30} {'code':<40} category")
    print("-" * 110)
    for it in items:
        pid = str(it.get("id", "?"))
        name = _short(it.get("processName") or it.get("name") or "", 30)
        code = _short(it.get("code") or "", 40)
        cat = _short(it.get("categoryName") or "", 20)
        print(f"{pid:<22} {name:<30} {code:<40} {cat}")
    if len(items) == args.limit:
        print(f"... (reached limit={args.limit}; refine --grep or raise --limit)", file=sys.stderr)
    return 0


def cmd_find_api(args: argparse.Namespace) -> int:
    """Resolve a low-code gateway URL to its process.id via /api/apiList.

    With --url: prints the single best-matched API (process.id + path) and, when
    found, the line `process.id=<id>` to stdout so callers can pipe it on.
    Without --url (just --grep): prints a table of matching APIs.
    """
    idx = get_mapper_index(args)
    app_id = args.api_app_id

    if args.url:
        rec = idx.find_api_by_url(app_id, args.url)
        if not rec:
            raise SystemExit(
                f"No API matched url={args.url!r} in appId={app_id}. "
                f"Make sure the cookie is valid (run `login`), the appId is correct, "
                f"and try `find-api --api-app-id {app_id} --grep <keyword>` to browse."
            )
        pid = rec.get("id")
        name = rec.get("apiName") or rec.get("name") or rec.get("processName") or ""
        paths = MapperIndex._api_record_paths(rec)
        print(f"process.id={pid}")
        print(f"  name : {name}")
        if paths:
            print(f"  path : {paths[0]}")
        print(f"  code : {rec.get('code') or ''}")
        print(
            "\n[next] locate the flow dir, then read it:\n"
            f"  rg -l '\"id\"\\s*:\\s*\"?{pid}\"?' <repo_root> --glob 'processDefine.json'\n"
            "  \"$(command -v python3 || command -v python)\" <skill_root>/scripts/convert_process_to_ai_md.py <flow_dir>",
            file=sys.stderr,
        )
        return 0

    items = idx.list_apis(app_id, keyword=args.grep or "", page=1, size=args.limit)
    if not items:
        raise SystemExit(
            f"No APIs found for appId={app_id} (grep={args.grep!r}). "
            f"Make sure the cookie is valid (run `login`) and the appId is correct."
        )
    print(f"{'process.id':<22} {'name':<34} path")
    print("-" * 110)
    for it in items:
        pid = str(it.get("id", "?"))
        name = _short(it.get("apiName") or it.get("name") or it.get("processName") or "", 34)
        paths = MapperIndex._api_record_paths(it)
        print(f"{pid:<22} {name:<34} {paths[0] if paths else ''}")
    if len(items) == args.limit:
        print(f"... (reached limit={args.limit}; refine --grep or raise --limit)", file=sys.stderr)
    return 0


def cmd_list_msg_models(args: argparse.Namespace) -> int:
    idx = get_mapper_index(args)
    items = idx.list_msg_models(
        args.msg_app_id,
        keyword=args.grep or "",
        page=1,
        size=args.limit,
    )
    if not items:
        raise SystemExit(
            f"No msg models found for hostAppId={args.msg_app_id} "
            f"(grep={args.grep!r}). Make sure YQN_COMPOSER_COOKIE is set and the "
            f"app id is correct."
        )
    print(f"{'modelId':<12} {'modelName':<36} {'connection':<20} {'exchange':<28} routingKey")
    print("-" * 130)
    for it in items:
        model_id = str(it.get("modelId") or it.get("id") or "?")
        model_name = _short(it.get("modelName") or it.get("name") or it.get("description") or "", 36)
        connection = _short(it.get("connection") or it.get("mqConnection") or "", 20)
        exchange = _short(it.get("exchange") or it.get("exchangeName") or "", 28)
        routing_key = _short(it.get("routingKey") or "", 32)
        print(f"{model_id:<12} {model_name:<36} {connection:<20} {exchange:<28} {routing_key}")
    if len(items) == args.limit:
        print(f"... (reached limit={args.limit}; refine --grep or raise --limit)", file=sys.stderr)
    return 0


def cmd_list_methods(args: argparse.Namespace) -> int:
    idx = get_mapper_index(args)
    mapper = idx.find_mapper(args.mapper)
    if not mapper:
        raise SystemExit(
            f"Mapper not found in index: {args.mapper}\n"
            f"Run `list-mappers --grep <keyword>` to search, or `refresh-index` to reload."
        )
    oid = mapper.get("objectId")
    methods = idx._method_list(int(oid)) if oid is not None else []
    if not methods:
        raise SystemExit(
            f"No methods cached for {args.mapper} (objectId={oid}). "
            "Run `refresh-index` (with cookie) to populate."
        )
    print(f"{args.mapper}  (objectId={oid}, methods={len(methods)})")
    print("-" * 80)
    for m in methods:
        mn = m.get("methodName", "?")
        params = ", ".join(
            f"{p.get('name')}: {_short_type(p.get('type', '?'))}"
            for p in m.get("parameters") or []
        )
        rt = _short_type(m.get("returnType", "?") or "?")
        mt = m.get("customMethodType")
        ep = (m.get("executePlan") or {}).get("entityCode") or ""
        print(f"  {mn}({params}) -> {rt}  [methodType={mt}, entity={ep}]")
    return 0


# --------------------------------------------------------------------------- #
# argparse wiring
# --------------------------------------------------------------------------- #


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="process_edit",
        description="Edit processDefine.json through structured commands.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("api_dir", help="Directory containing processDefine.json (or path to it); "
                                    "for `refresh-index` / `list-mappers` / `list-methods` you may pass '.' ")
    # Global mapper-index options (read by get_mapper_index()).
    p.add_argument("--cookie", default=None,
                   help="Ops session cookie (overrides $YQN_COMPOSER_COOKIE). "
                        "Required for online Mapper/method lookup.")
    p.add_argument("--app-id", default=None,
                   help="Target business app id for Mapper metadata lookup; "
                        "usually the app.id from the target module's application.properties")
    p.add_argument("--offline", action="store_true",
                   help="Disable online Mapper/method lookup even if a cookie is configured")
    p.add_argument("--dry-run", action="store_true",
                   help="Preview changes (print diffs to stderr) without writing any file. "
                        "Applies to processDefine.json edits, rename-node Java patches, "
                        "and the login cookie file.")
    sub = p.add_subparsers(dest="cmd", required=True)

    # list
    sp = sub.add_parser("list", help="Print nodes, edges, and a mermaid preview.")
    sp.set_defaults(func=cmd_list)

    # add-node
    sp = sub.add_parser("add-node", help="Add a new node.")
    sp.add_argument("--type", required=True, help=f"Node type, e.g. model / assembleTask / serviceTask / parallelGatewayV2 / complexGateway / exclusiveGatewayV2 / startEvent / endEvent / ...")
    sp.add_argument("--name", default="", help="Human-readable node name")
    sp.add_argument("--id", default=None, help="Override auto-generated node id")
    # position (mutually exclusive, enforced in cmd)
    sp.add_argument("--after", default=None, metavar="NODE_ID",
                    help="Insert after NODE_ID: every existing NODE_ID->X becomes NEW->X, plus NODE_ID->NEW")
    sp.add_argument("--before", default=None, metavar="NODE_ID",
                    help="Insert before NODE_ID: every existing X->NODE_ID becomes X->NEW, plus NEW->NODE_ID")
    sp.add_argument("--between", nargs=2, default=None, metavar=("A", "B"),
                    help="Splice on existing edge A->B, replacing it with A->NEW->B")
    # model / generalDataQueryService
    sp.add_argument("--mapper", default=None, help="Fully qualified Mapper class, e.g. com.yqn.framework.composer.dao.XxxMapper")
    sp.add_argument("--method", default=None, help="Mapper method name")
    sp.add_argument("--param", action="append", default=None, metavar="NAME:TYPE",
                    help="Mapper method parameter; repeat for multiple params")
    sp.add_argument("--execute-script", action="store_true", help="Allocate an executeScriptId")
    sp.add_argument("--return-type", default=None, help="Override returnType (otherwise inferred)")
    sp.add_argument("--entity-code", default=None, help="Override executePlan.entityCode")
    sp.add_argument("--object-id", type=int, default=None, help="objectId from mapper registry")
    sp.add_argument("--method-type", type=int, default=None, help="methodType enum (4/6/14/...)")
    sp.add_argument("--show-vo", action="append", default=None, help="executePlan.showVOs entry; repeat")
    sp.add_argument("--selected-path", action="append", default=None, help="selectedPath entry; repeat")
    # assembleTask / simple-script nodes
    sp.add_argument("--script-id", type=int, default=None, help="Override scriptId (else auto)")
    # gateway
    sp.add_argument("--choice-def", default=None, help="choiceValueDef JSON string")
    sp.add_argument("--router-script", action="store_true",
                    help="Allocate a router scriptId (for parallelGatewayV2 / exclusiveGatewayV2)")
    # serviceTask
    sp.add_argument("--app-name", default=None)
    sp.add_argument("--path", default=None)
    sp.add_argument("--dep-req-class", default=None)
    sp.add_argument("--dep-resp-class", default=None)
    sp.add_argument("--input-script", action="store_true")
    sp.add_argument("--assert-script", action="store_true")
    sp.add_argument("--integrate-app-id", default=None, metavar="APPID",
                    help="Target service appId (e.g. 40081=yqn-wms). When both this and "
                         "--integrate-api-name are provided, the full methodObj "
                         "(appName/path/dependencyReqClassName/dependencyRespClassName/"
                         "groupId/artifactId/id) is auto-fetched from the ops "
                         "integrate_api endpoint (no cookie required).")
    sp.add_argument("--integrate-api-name", default=None, metavar="NAME",
                    help="Human-readable API name registered in ops (e.g. 仓库详情)")
    # es
    sp.add_argument("--repo", default=None,
                    help="ES repositoryClassPath, e.g. com.yqn.framework.composer.es.repository.XxxRepository")
    # msg
    sp.add_argument("--connection", default=None, help="MQ connection name (e.g. yqnc_wms)")
    sp.add_argument("--exchange", default=None, help="MQ exchange (e.g. 40081_wms_exchange)")
    sp.add_argument("--routing-key", default=None, help="MQ routing key (e.g. wms.asnOrder.create)")
    sp.add_argument("--enable-after-commit", action="store_true",
                    help="Send MQ message only after the DB transaction commits")
    sp.add_argument("--msg-model-id", type=int, default=None,
                    help="MQ modelId written onto the msg node")
    sp.add_argument("--msg-model-name", default=None,
                    help="MQ modelName; when paired with cookie, auto-resolves modelId via /mq/model/list")
    sp.add_argument("--msg-app-id", default=None, metavar="APPID",
                    help="AppId that hosts the MQ model registry (default: global --app-id)")
    # childProcess
    sp.add_argument("--process-id", type=int, default=None,
                    help="Sub-process id being invoked by a childProcess node")
    sp.add_argument("--request-type", default=None,
                    help="Fully qualified class of the sub-process RequestModel "
                         "(default: infer from api_<id> package convention)")
    sp.add_argument("--response-type", default=None,
                    help="Fully qualified class of the sub-process ResponseModel "
                         "(default: infer from api_<id> package convention)")
    sp.add_argument("--child-host-app-id", default=None, metavar="APPID",
                    help="AppId that hosts the target sub-process (e.g. 42070). "
                         "When combined with --child-process-name, looks up processId "
                         "via /api/42080/process/list (requires cookie).")
    sp.add_argument("--child-process-name", default=None, metavar="NAME",
                    help="Exact name of the sub-process to resolve online")
    sp.set_defaults(func=cmd_add_node)

    # remove-node
    sp = sub.add_parser("remove-node", help="Delete a node; reconnects pred -> succ by default.")
    sp.add_argument("--id", required=True)
    sp.add_argument("--no-reconnect", action="store_true",
                    help="Do NOT auto-connect predecessors to successors after removal")
    sp.set_defaults(func=cmd_remove_node)

    # connect
    sp = sub.add_parser("connect", help="Add an edge A -> B.")
    sp.add_argument("--from", dest="from_", required=True)
    sp.add_argument("--to", required=True)
    sp.add_argument("--label", default=None, help="Edge name/label")
    sp.add_argument("--choice-value", default=None,
                    help="choiceValue on the edge (e.g. 'true'/'false'/'next'/'end'/'try'/'catch'/'finally'). "
                         "Validated against the source node's choiceValueDef when applicable.")
    sp.add_argument("--allow-missing-choice", action="store_true",
                    help="Don't warn when a gateway edge is created without a choice value")
    sp.set_defaults(func=cmd_connect)

    # disconnect
    sp = sub.add_parser("disconnect", help="Delete the edge A -> B.")
    sp.add_argument("--from", dest="from_", required=True)
    sp.add_argument("--to", required=True)
    sp.set_defaults(func=cmd_disconnect)

    # beautify-layout
    sp = sub.add_parser("beautify-layout",
                        help="Normalize node coordinates and recompute edge polylines.")
    sp.add_argument("--lines-only", action="store_true",
                    help="Only recompute edge/label diagrams; keep node positions unchanged")
    sp.add_argument("--center-x", type=float, default=_CENTER_X,
                    help=f"Horizontal center line for auto-layout (default {_CENTER_X})")
    sp.add_argument("--start-y", type=float, default=None,
                    help="Top y-coordinate for the first layout row (default: current min y)")
    sp.add_argument("--y-step", type=float, default=_Y_STEP,
                    help=f"Vertical gap between topo rows (default {_Y_STEP})")
    sp.add_argument("--x-step", type=float, default=_X_STEP,
                    help=f"Horizontal gap between parallel nodes on the same row (default {_X_STEP})")
    sp.set_defaults(func=cmd_beautify_layout)

    # set
    sp = sub.add_parser("set", help="Modify fields of an existing node (key=value pairs).")
    sp.add_argument("--id", required=True)
    sp.add_argument("--set", action="append", required=True, metavar="KEY=VALUE",
                    help="Field assignment; repeatable. Prefix VALUE with '@' to parse as JSON.")
    sp.set_defaults(func=cmd_set)

    # set-msg
    sp = sub.add_parser("set-msg", help="Modify an existing msg node with field-level validation.")
    sp.add_argument("--id", required=True)
    sp.add_argument("--name", default=None)
    sp.add_argument("--connection", default=None, help="MQ connection name")
    sp.add_argument("--exchange", default=None, help="MQ exchange")
    sp.add_argument("--routing-key", default=None, help="MQ routing key")
    sp.add_argument("--script-id", type=int, default=None, help="Override scriptId")
    sp.add_argument("--enable-after-commit",
                    type=lambda v: v.lower() in ("1", "true", "yes"),
                    default=None, metavar="true|false",
                    help="Set enableAfterCommit true/false")
    sp.add_argument("--msg-model-id", type=int, default=None,
                    help="MQ modelId written onto the msg node")
    sp.add_argument("--msg-model-name", default=None,
                    help="MQ modelName; when paired with cookie, auto-resolves modelId")
    sp.add_argument("--msg-app-id", default=None, metavar="APPID",
                    help="AppId that hosts the MQ model registry (default: global --app-id)")
    sp.set_defaults(func=cmd_set_msg)

    # refresh-index
    sp = sub.add_parser("refresh-index",
                        help="Re-fetch the Mapper/method index from the ops API and persist to cache.")
    sp.set_defaults(func=cmd_refresh_index)

    # list-mappers
    sp = sub.add_parser("list-mappers",
                        help="Print all Mapper classes known to the ops registry (filterable).")
    sp.add_argument("--grep", default=None, help="Case-insensitive substring filter on class name")
    sp.add_argument("--limit", type=int, default=50, help="Max entries to show (default 50)")
    sp.set_defaults(func=cmd_list_mappers)

    # list-methods
    sp = sub.add_parser("list-methods",
                        help="Print all methods of a Mapper class (with parameters, return type, methodType).")
    sp.add_argument("--mapper", required=True, help="Fully qualified Mapper class name")
    sp.set_defaults(func=cmd_list_methods)

    # rename-node
    sp = sub.add_parser(
        "rename-node",
        help="Rename a node's id and propagate the change to lines + @YqnResource references.",
    )
    sp.add_argument("--old-id", required=True, help="Current node id (e.g. Model_3OS)")
    sp.add_argument("--new-id", required=True, help="New node id (must be unique)")
    sp.add_argument("--skip-java", action="store_true",
                    help="Only touch processDefine.json; don't patch Java @YqnResource references")
    sp.set_defaults(func=cmd_rename_node)

    # validate
    sp = sub.add_parser(
        "validate",
        help="Run static checks on the processDefine.json (orphans, dangling edges, "
             "gateway pairing, scriptId consistency, Script_xxx.java coverage, etc.)",
    )
    sp.add_argument("--skip-script-files", action="store_true",
                    help="Don't check for Script_<id>.java files on disk (useful during drafts)")
    sp.set_defaults(func=cmd_validate)

    # login
    sp = sub.add_parser(
        "login",
        help="Open passport.iyunquna.com in a headed browser for manual login "
             "(default) and cache the session cookie to "
             "~/.cache/yqn-composer/cookie.txt.",
    )
    sp.add_argument("--manual", action="store_true",
                    help="Force manual login (pop up the headed login page even "
                         "if credentials are present). This is the default when "
                         "no account/password are given.")
    sp.add_argument("--account", default=None,
                    help="(optional) auto-fill account; default $YQN_COMPOSER_USER. "
                         "Provide BOTH account+password to use automated login.")
    sp.add_argument("--password", default=None,
                    help="(optional) auto-fill password; default $YQN_COMPOSER_PASSWORD")
    sp.add_argument("--timeout", type=int, default=300,
                    help="Overall timeout in seconds (default 300; manual login "
                         "needs time to type credentials / 2FA)")
    sp.add_argument("--verbose", action="store_true",
                    help="Also print playwright's progress logs to stderr")
    sp.set_defaults(func=cmd_login)

    # --- schema subcommands (req.json / resp.json editing) ------------------

    def _add_schema_side_arg(sp_inner: argparse.ArgumentParser) -> None:
        sp_inner.add_argument("--in", dest="in_", choices=["req", "resp"], required=True,
                              help="Which schema to operate on")

    sp = sub.add_parser(
        "init-contract",
        help="Scaffold a new api_<id>/ directory from spec JSON(s) in ONE command: "
             "creates req.json/resp.json with all declared fields, minimal "
             "processDefine.json, empty script/ dir, and regenerated Java classes.",
    )
    sp.add_argument("--contract-dir", required=True, metavar="PATH",
                    help="Target directory for the new contract "
                         "(e.g. biz-wms-rest-provider/src/.../composer/api/api_9999999999999999)")
    sp.add_argument("--title", default="",
                    help="Human-readable title stored in both req.json and resp.json's `title`")
    sp.add_argument("--req-spec", default=None, metavar="JSON",
                    help='Inline request spec JSON: {"fields":[...], "subtypes":{...}} '
                         "(see SKILL.md for the spec format)")
    sp.add_argument("--req-spec-file", default=None, metavar="PATH",
                    help="Read the request spec from a file instead of the CLI")
    sp.add_argument("--resp-spec", default=None, metavar="JSON",
                    help="Inline response spec JSON (same shape as --req-spec)")
    sp.add_argument("--resp-spec-file", default=None, metavar="PATH",
                    help="Read the response spec from a file")
    sp.add_argument("--force", action="store_true",
                    help="Overwrite files even if --contract-dir is non-empty")
    sp.add_argument(
        "--process-id",
        default=None,
        metavar="ID",
        help="Snowflake id for this API/process (16 digits). Default: auto-generate via gen_script_id",
    )
    sp.add_argument(
        "--package-name",
        default=None,
        metavar="NAME",
        help="Value for process.packageName (short package segment). "
             "Default: basename of --contract-dir (e.g. api_2416814859471872)",
    )
    sp.add_argument(
        "--request-class-name",
        default=None,
        metavar="CLASS",
        help="process.requestClassName (default: RequestModel)",
    )
    sp.add_argument(
        "--response-class-name",
        default=None,
        metavar="CLASS",
        help="process.responseClassName (default: ResponseModel)",
    )
    sp.add_argument(
        "--process-type",
        default="api",
        metavar="TYPE",
        help="process.type (default: api)",
    )
    sp.set_defaults(func=cmd_init_contract)

    sp = sub.add_parser(
        "apply-flow",
        help="Batch-insert nodes from a JSON/YAML file (linear `nodes` list, same fields as add-node).",
    )
    sp.add_argument(
        "--file", required=True, metavar="PATH",
        help="Flow document: { \"nodes\": [ { \"type\": \"validTask\", \"name\": \"...\", ... }, ... ] }",
    )
    sp.add_argument(
        "--skip-validate", action="store_true",
        help="Do not run `validate` after all insertions",
    )
    sp.add_argument(
        "--skip-script-files", action="store_true",
        help="When running validate: ignore missing script/Script_*.java files",
    )
    sp.set_defaults(func=cmd_apply_flow)

    sp = sub.add_parser(
        "schema-list",
        help="Print the field tree of req.json / resp.json",
    )
    _add_schema_side_arg(sp)
    sp.set_defaults(func=cmd_schema_list)

    def _add_schema_common(sp_inner: argparse.ArgumentParser, *, with_type: bool) -> None:
        _add_schema_side_arg(sp_inner)
        sp_inner.add_argument("--class", dest="class_", default=None, metavar="CLASSNAME",
                              help="Target subtype to modify (e.g. ContainerInfoVO); "
                                   "omit to operate on the top-level Request/Response class")
        sp_inner.add_argument("--name", required=True, help="Field name")
        if with_type:
            sp_inner.add_argument(
                "--type", default=None,
                help="Field type shorthand: long/string/integer/boolean/number, "
                     "list<T>, or a fully-qualified class name (e.g. com.yqn.cpf.dto.IdAndDescDTO)",
            )
        sp_inner.add_argument("--no-regen-java", action="store_true",
                              help="Skip the automatic Java regeneration; useful when batching edits")

    sp = sub.add_parser(
        "schema-add-field",
        help="Add a new field to the Request/Response schema (or a subtype)",
    )
    _add_schema_common(sp, with_type=True)
    sp.add_argument("--description", default=None, help="Field description (shown in swagger + javadoc)")
    sp.add_argument("--required", action="store_true", help="Mark this field as required")
    sp.add_argument("--disabled", action="store_true",
                    help="Mark the field as `disabled:true` (rarely used; for fields UI shouldn't expose)")
    # Prevent argparse from complaining that --type is optional — make it required here.
    for action in sp._actions:
        if getattr(action, "dest", None) == "type":
            action.required = True
    sp.set_defaults(func=cmd_schema_add_field)

    sp = sub.add_parser(
        "schema-remove-field",
        help="Remove a field from the schema (and rebuild the Java files).",
    )
    _add_schema_common(sp, with_type=False)
    sp.set_defaults(func=cmd_schema_remove_field)

    sp = sub.add_parser(
        "schema-set-field",
        help="Modify an existing field's description/type/required",
    )
    _add_schema_common(sp, with_type=True)
    sp.add_argument("--description", default=None, help="New description (omit to leave unchanged)")
    sp.add_argument("--required", type=lambda v: v.lower() in ("1", "true", "yes"),
                    default=None, metavar="true|false",
                    help="Toggle the required flag")
    sp.set_defaults(func=cmd_schema_set_field)

    sp = sub.add_parser(
        "regenerate-java",
        help="Rebuild the Java POJOs from req.json / resp.json (normally triggered automatically)",
    )
    _add_schema_side_arg(sp)
    sp.set_defaults(func=cmd_regenerate_java)

    # describe-integrate (read-only preview of serviceTask.methodObj)
    sp = sub.add_parser(
        "describe-integrate",
        help="Fetch & print an integrate_api record — preview a serviceTask methodObj without writing.",
    )
    sp.add_argument("--integrate-app-id", required=True, metavar="APPID")
    sp.add_argument("--integrate-api-name", required=True, metavar="NAME")
    sp.add_argument("--show-schemas", action="store_true",
                    help="Also print the request/response JSON schemas (large)")
    sp.set_defaults(func=cmd_describe_integrate)

    # describe-method (read-only preview of model.mapper.method resolution)
    sp = sub.add_parser(
        "describe-method",
        help="Preview the (objectId/methodType/returnType/parameters/entityCode) "
             "that `add-node --type model` would produce for a Mapper+method.",
    )
    sp.add_argument("--mapper", required=True)
    sp.add_argument("--method", required=True)
    sp.add_argument("--raw", action="store_true", help="Also dump the raw method record")
    sp.set_defaults(func=cmd_describe_method)

    # describe-child-process (read-only preview of childProcess resolution)
    sp = sub.add_parser(
        "describe-child-process",
        help="Fetch & print a child-process record — preview a childProcess node without writing.",
    )
    sp.add_argument("--child-host-app-id", required=True, metavar="APPID")
    sp.add_argument("--child-process-name", required=True, metavar="NAME_OR_CODE")
    sp.add_argument("--raw", action="store_true",
                    help="Include the processDefine blob (by default it's stripped)")
    sp.set_defaults(func=cmd_describe_child_process)

    # describe-msg-model (read-only preview of msg model resolution)
    sp = sub.add_parser(
        "describe-msg-model",
        help="Fetch & print an MQ model record — preview msg.modelId/modelName without writing.",
    )
    sp.add_argument("--msg-app-id", required=True, metavar="APPID")
    sp.add_argument("--msg-model-name", required=True, metavar="NAME")
    sp.set_defaults(func=cmd_describe_msg_model)

    # list-child-processes
    sp = sub.add_parser("list-child-processes",
                        help="Search /process/list for sub-processes hosted in a given appId.")
    sp.add_argument("--child-host-app-id", required=True, metavar="APPID",
                    help="AppId where the sub-processes are hosted (e.g. 42070)")
    sp.add_argument("--grep", default="",
                    help="Server-side fuzzy keyword (empty = list first page of all)")
    sp.add_argument("--limit", type=int, default=20,
                    help="Max entries to fetch/show (default 20; maps to `size` in the API)")
    sp.set_defaults(func=cmd_list_child_processes)

    # find-api (resolve a gateway URL -> process.id via /api/apiList; needs cookie)
    sp = sub.add_parser("find-api",
                        help="Resolve a low-code gateway URL to its process.id via /api/apiList (needs cookie).")
    sp.add_argument("--api-app-id", required=True, metavar="APPID",
                    help="AppId that hosts the API (e.g. 42070); = the <appId> in /api/<appId>/api/call/...")
    sp.add_argument("--url", default="",
                    help="Gateway URL or its tail, e.g. '/api/call/cursor_detail_v1'. "
                         "Prints the single best-matched process.id.")
    sp.add_argument("--grep", default="",
                    help="Server-side fuzzy keyword to browse APIs (used when --url is omitted)")
    sp.add_argument("--limit", type=int, default=20,
                    help="Max entries to fetch/show (default 20; maps to `size` in the API)")
    sp.set_defaults(func=cmd_find_api)

    # list-msg-models
    sp = sub.add_parser("list-msg-models",
                        help="Search /mq/model/list for MQ message models hosted in a given appId.")
    sp.add_argument("--msg-app-id", required=True, metavar="APPID",
                    help="AppId where the MQ models are hosted (e.g. 42070)")
    sp.add_argument("--grep", default="",
                    help="Server-side fuzzy keyword (empty = list first page of all)")
    sp.add_argument("--limit", type=int, default=20,
                    help="Max entries to fetch/show (default 20; maps to `size` in the API)")
    sp.set_defaults(func=cmd_list_msg_models)

    return p


def main(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv[1:])
    _set_dry_run(getattr(args, "dry_run", False))
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
