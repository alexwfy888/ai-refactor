#!/usr/bin/env python
"""Build a readable evidence map for a YQN schema-driven frontend page."""

import argparse
import json
import os
import re
import sys
from io import StringIO
from pathlib import Path
from urllib.parse import urlparse


UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)
API_RE = re.compile(r"(/api/[A-Za-z0-9_./?=&:%{}${},-]+)")
TEXT_EXTS = {
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".json",
    ".less",
    ".css",
    ".md",
}
SKIP_DIRS = {".git", "node_modules", "dist", "build", ".next", "coverage", ".cache"}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def dump_text(value):
    try:
        return json.dumps(value, ensure_ascii=False)
    except TypeError:
        return str(value)


def route_from_url(url):
    if not url:
        return ""
    parsed = urlparse(url)
    path = parsed.path if parsed.scheme or parsed.netloc else url.split("?", 1)[0].split("#", 1)[0]
    if not path.startswith("/"):
        path = "/" + path
    return path.rstrip("/") or "/"


def norm_route(value):
    if not value:
        return ""
    value = route_from_url(str(value))
    return value.rstrip("/") or "/"


def iter_json_files(root):
    if not root or not os.path.isdir(root):
        return
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name.endswith(".json"):
                yield os.path.join(base, name)


def truncate(text, limit=160):
    text = str(text).replace("\n", "\\n").replace("\r", "")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def find_page_configs(schema_root, route, page_id=None):
    page_dir = os.path.join(schema_root, "page-configs")
    matches = []
    for path in iter_json_files(page_dir) or []:
        try:
            data = load_json(path)
        except Exception:
            continue
        router = norm_route(data.get("pageRouter"))
        score = 0
        if page_id and data.get("pageId") == page_id:
            score = 100
        elif route and router == route:
            score = 90
        elif route and router and (router.endswith(route) or route.endswith(router)):
            score = 70
        elif route and router and route.split("/")[-1] and route.split("/")[-1] in router:
            score = 45
        if score:
            matches.append((score, path, data))
    matches.sort(key=lambda item: (-item[0], item[1]))
    return matches


def walk(obj, path="$"):
    yield path, obj
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from walk(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            yield from walk(value, f"{path}[{idx}]")


def short_field(value):
    if isinstance(value, list):
        return ",".join(map(str, value))
    return "" if value is None else str(value)


def collect_content_blocks(schema_data):
    schema = schema_data.get("schema") if isinstance(schema_data, dict) else None
    content = (schema or {}).get("content") or {}
    if isinstance(content, dict):
        return content
    return {}


def infer_block_type(block):
    if not isinstance(block, dict):
        return type(block).__name__
    if "filterConfig" in block and "columns" in block:
        return "table/list"
    if "columns" in block:
        return "table"
    if "filterConfig" in block:
        return "filter"
    if any(k in block for k in ("fields", "formItems", "items")):
        return "form/detail"
    return short_field(block.get("componentType") or block.get("type") or "custom")


def collect_filters(blocks):
    rows = []
    for block_key, block in blocks.items():
        for item in block.get("filterConfig") or [] if isinstance(block, dict) else []:
            if isinstance(item, dict):
                rows.append((block_key, item))
    return rows


def collect_columns(blocks):
    rows = []
    for block_key, block in blocks.items():
        for item in block.get("columns") or [] if isinstance(block, dict) else []:
            if isinstance(item, dict):
                rows.append((block_key, item))
    return rows


def collect_action_like(schema_data):
    rows = []
    action_keys = {"actions", "buttons", "operations", "operation", "rowActions", "toolbar", "toolbars"}
    event_keys = {"onClick", "click", "onChange", "onSubmit", "submit", "event", "events"}
    for path, value in walk(schema_data):
        if not isinstance(value, dict):
            continue
        leaf = path.rsplit(".", 1)[-1].split("[", 1)[0]
        has_event = any(k in value for k in event_keys)
        has_action_key = leaf in action_keys
        has_button_label = value.get("label") and any(k in value for k in ("type", "name", "url", "api", "eventType"))
        if has_event or has_action_key or has_button_label:
            label = value.get("label") or value.get("title") or value.get("name") or value.get("key") or leaf
            rows.append((path, label, value))
    return rows


def collect_api_like(data):
    rows = []
    api_keys = {"url", "api", "apiUrl", "requestUrl", "path", "action", "apiPath"}
    for path, value in walk(data):
        if isinstance(value, str):
            if "/api/" in value:
                rows.append((path, value))
            elif path.rsplit(".", 1)[-1] in api_keys and value.startswith("/"):
                rows.append((path, value))
        elif isinstance(value, dict):
            for key in api_keys:
                if key in value and isinstance(value[key], str) and ("/api/" in value[key] or value[key].startswith("/")):
                    rows.append((f"{path}.{key}", value[key]))
    seen = set()
    unique = []
    for path, value in rows:
        key = (path, value)
        if key not in seen:
            seen.add(key)
            unique.append((path, value))
    return unique


def load_linkages(schema_root, page_id):
    result = []
    for folder in ("linkages",):
        root = os.path.join(schema_root, folder)
        for path in iter_json_files(root) or []:
            try:
                data = load_json(path)
            except Exception:
                continue
            if data.get("pageId") == page_id:
                result.append((path, data))
    return result


def find_snippet(schema_root, snippet_type, snippet_id):
    if not snippet_id:
        return None, None
    path = os.path.join(schema_root, "snippets", snippet_type, f"{snippet_id}.json")
    if os.path.exists(path):
        try:
            return path, load_json(path)
        except Exception:
            return path, None
    return None, None


def rg_like(root, needles, limit=40):
    if not root or not os.path.isdir(root):
        return []
    needles = [n for n in needles if n]
    if not needles:
        return []
    matches = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = os.path.join(base, name)
            if Path(path).suffix not in TEXT_EXTS:
                continue
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    for lineno, line in enumerate(f, 1):
                        if any(n in line for n in needles):
                            matches.append((path, lineno, line.strip()))
                            if len(matches) >= limit:
                                return matches
            except Exception:
                continue
    return matches


def parser_hints(parser_root, component_types):
    hints = []
    if not parser_root or not os.path.isdir(parser_root):
        return hints
    render_dir = os.path.join(parser_root, "render-component", "render")
    for comp in sorted({c for c in component_types if c}):
        low = comp.replace("-", "").replace("_", "").lower()
        for file_name in os.listdir(render_dir) if os.path.isdir(render_dir) else []:
            stem = os.path.splitext(file_name)[0].replace("-", "").replace("_", "").lower()
            if low == stem or low in stem or stem in low:
                hints.append(os.path.join(render_dir, file_name))
    for rel in (
        "render-component/render/filter.js",
        "util/linkages/index.ts",
        "base-component/event-func.js",
        "base-component/hooks/use-linkages-events.ts",
    ):
        path = os.path.join(parser_root, rel)
        if os.path.exists(path):
            hints.append(path)
    seen = set()
    result = []
    for item in hints:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result[:20]


def write_line(stream, text=""):
    stream.write(f"{text}\n")


def write_table(stream, rows, headers):
    write_line(stream, "| " + " | ".join(headers) + " |")
    write_line(stream, "| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        write_line(stream, "| " + " | ".join(truncate(cell, 96).replace("|", "\\|") for cell in row) + " |")


def build_not_found_report(route):
    stream = StringIO()
    write_line(stream, "# YQN Frontend Logic Evidence Map")
    write_line(stream)
    write_line(stream, f"- route: `{route or '(not provided)'}`")
    write_line(stream, "- page-config match: not found")
    return stream.getvalue()


def build_report(args, route, matches, schema_root):
    stream = StringIO()
    limit = 80 if args.verbose else 25

    score, page_config_path, page_config = matches[0]
    page_id = page_config.get("pageId")
    schema_path = os.path.join(schema_root, "schema-configs", f"{page_id}.json")
    schema_data = load_json(schema_path) if os.path.exists(schema_path) else {}
    blocks = collect_content_blocks(schema_data)
    filters = collect_filters(blocks)
    columns = collect_columns(blocks)
    actions = collect_action_like(schema_data)
    apis = collect_api_like(schema_data)
    linkages = load_linkages(schema_root, page_id)

    component_types = []
    component_keys = []
    for _, item in filters:
        component_types.append(item.get("componentType"))
        component_keys.append(item.get("componentKey"))
    for _, value in walk(schema_data):
        if isinstance(value, dict):
            if value.get("componentType"):
                component_types.append(value.get("componentType"))
            if value.get("componentKey"):
                component_keys.append(value.get("componentKey"))

    needles = [
        route,
        page_id,
        page_config.get("pageRouter"),
        page_config.get("authCode"),
        page_config.get("pageName"),
    ]
    needles.extend([k for k in component_keys if k])
    needles.extend([m.group(1) for _, value in apis for m in API_RE.finditer(str(value))])
    skeleton_matches = rg_like(os.path.join(args.skeleton, "src") if args.skeleton else None, needles, limit=limit)

    write_line(stream, "# YQN Frontend Logic Evidence Map")
    write_line(stream)
    write_line(stream, "## Page Match")
    write_line(stream, f"- route: `{route or '(not provided)'}`")
    write_line(stream, f"- pageId: `{page_id}`")
    write_line(stream, f"- pageRouter: `{page_config.get('pageRouter')}`")
    write_line(stream, f"- pageName: {page_config.get('pageName') or page_config.get('pageTitle') or ''}")
    write_line(stream, f"- authCode: `{page_config.get('authCode')}`")
    write_line(stream, f"- pageLayout/pageType: `{page_config.get('pageLayout')}` / `{page_config.get('pageType')}`")
    write_line(stream, f"- page-config: `{page_config_path}`")
    write_line(stream, f"- schema-config: `{schema_path if os.path.exists(schema_path) else 'not found'}`")
    if len(matches) > 1:
        write_line(stream, "- other candidates:")
        for cand_score, cand_path, cand in matches[1:6]:
            write_line(stream, f"  - score={cand_score} `{cand.get('pageRouter')}` {cand.get('pageName')} ({cand_path})")
    write_line(stream)

    page_meta = (schema_data.get("schema") or {}).get("page") if isinstance(schema_data, dict) else {}
    write_line(stream, "## Schema Page")
    write_line(stream, f"- title: {page_meta.get('title') if isinstance(page_meta, dict) else ''}")
    breadcrumb = page_meta.get("breadcrumb") if isinstance(page_meta, dict) else None
    if breadcrumb:
        write_line(stream, f"- breadcrumb: {truncate(dump_text(breadcrumb), 300)}")
    write_line(stream)

    write_line(stream, "## Content Blocks")
    block_rows = []
    for key, block in blocks.items():
        block_rows.append(
            (
                key,
                infer_block_type(block),
                block.get("uuid") if isinstance(block, dict) else "",
                ",".join(str(k) for k in list(block.keys())[:12]) if isinstance(block, dict) else "",
            )
        )
    write_table(stream, block_rows[:limit], ["block", "type", "uuid", "keys"])
    write_line(stream)

    if filters:
        write_line(stream, "## Filters")
        rows = []
        for block, item in filters[:limit]:
            rows.append(
                (
                    block,
                    item.get("label", ""),
                    item.get("name", ""),
                    item.get("componentType", ""),
                    item.get("componentKey", ""),
                    item.get("initialValue", ""),
                    dump_text(item.get("getter") or item.get("xProps") or "")[:120],
                )
            )
        write_table(stream, rows, ["block", "label", "name", "componentType", "componentKey", "initial", "getter/xProps"])
        write_line(stream)

    if columns:
        write_line(stream, "## Columns")
        rows = []
        for block, item in columns[:limit]:
            rows.append(
                (
                    block,
                    item.get("label", ""),
                    short_field(item.get("name", "")),
                    item.get("type", ""),
                    item.get("width", ""),
                    dump_text({k: item.get(k) for k in ("sorter", "overview", "render", "componentKey") if k in item}),
                )
            )
        write_table(stream, rows, ["block", "label", "name", "type", "width", "extra"])
        if len(columns) > limit:
            write_line(stream, f"- truncated columns: {len(columns) - limit}")
        write_line(stream)

    if actions:
        write_line(stream, "## Action-like Schema Nodes")
        rows = []
        for path, label, value in actions[:limit]:
            rows.append(
                (
                    path,
                    label,
                    dump_text(
                        {
                            k: value.get(k)
                            for k in value.keys()
                            if k in ("type", "name", "url", "api", "eventType", "componentKey", "label")
                        }
                    ),
                )
            )
        write_table(stream, rows, ["path", "label/name", "evidence"])
        write_line(stream)

    if apis:
        write_line(stream, "## API-like Values In Schema")
        write_table(stream, apis[:limit], ["path", "value"])
        write_line(stream)

    if linkages:
        write_line(stream, "## Linkages")
        rows = []
        for path, item in linkages[:limit]:
            logic = item.get("logic")
            snippet_path, snippet = find_snippet(schema_root, "linkage", logic)
            code = (snippet or {}).get("originalCode", "") if snippet else ""
            rows.append(
                (
                    item.get("eventType", ""),
                    item.get("sourceLabel") or ",".join(item.get("sourceLabels") or []),
                    item.get("targetLabel") or ",".join(item.get("targetLabels") or []),
                    item.get("type", ""),
                    item.get("url", ""),
                    logic or "",
                    truncate(code, 180 if args.verbose else 80),
                )
            )
            if args.verbose and snippet_path:
                write_line(stream, f"### linkage snippet `{logic}`")
                write_line(stream, f"- file: `{snippet_path}`")
                write_line(stream, "```js")
                write_line(stream, truncate(code, 1200))
                write_line(stream, "```")
                write_line(stream)
        write_table(stream, rows, ["event", "source", "target", "type", "url", "logic", "snippet"])
        write_line(stream)

    schema_text = dump_text(schema_data)
    snippet_ids = sorted(set(UUID_RE.findall(schema_text)))
    if snippet_ids:
        write_line(stream, "## Referenced Snippet IDs")
        for sid in snippet_ids[:limit]:
            found = []
            for stype in ("linkage", "trans", "visualVariable"):
                spath, _ = find_snippet(schema_root, stype, sid)
                if spath:
                    found.append(f"{stype}: `{spath}`")
            if found:
                write_line(stream, f"- `{sid}` -> " + "; ".join(found))
        write_line(stream)

    if skeleton_matches:
        write_line(stream, "## Skeleton Source Matches")
        rows = []
        for path, lineno, line in skeleton_matches:
            rows.append((f"{path}:{lineno}", line))
        write_table(stream, rows, ["file:line", "line"])
        write_line(stream)

    hints = parser_hints(args.parser, component_types)
    if hints:
        write_line(stream, "## Parser Files Worth Reading")
        for path in hints:
            write_line(stream, f"- `{path}`")
        write_line(stream)

    write_line(stream, "## Next Reading Order")
    write_line(stream, "1. Read the matched page-config and schema-config files above.")
    write_line(stream, "2. Explain visible filters, columns, forms, actions, linkages, snippets, and API-like values.")
    write_line(stream, "3. Open skeleton source matches only when schema points to custom components, componentKey, API constants, or route overrides.")
    write_line(stream, "4. Open parser files only when component/linkage semantics are unclear.")
    write_line(stream, "5. If a live URL is available, verify DOM, Network, dialogs/drawers, and refresh behavior.")
    return stream.getvalue()


def write_output(path, text):
    output_path = os.path.abspath(path)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(text)
    return output_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Target URL or route")
    parser.add_argument("--page-id", help="Known pageId")
    parser.add_argument("--schema", required=True, help="schema-repo project root")
    parser.add_argument("--skeleton", help="React skeleton source root")
    parser.add_argument("--parser", help="ycm parser source root")
    parser.add_argument("--output", help="Write markdown evidence map to a file")
    parser.add_argument("--verbose", action="store_true", help="Print more rows and snippets")
    args = parser.parse_args()

    schema_root = os.path.abspath(args.schema)
    route = norm_route(args.url)

    if not os.path.isdir(schema_root):
        print(f"schema root not found: {schema_root}", file=sys.stderr)
        return 2

    matches = find_page_configs(schema_root, route, args.page_id)
    if not matches:
        report_text = build_not_found_report(route)
        exit_code = 1
    else:
        report_text = build_report(args, route, matches, schema_root)
        exit_code = 0

    if args.output:
        output_path = write_output(args.output, report_text)
        print(f"saved markdown report to: {output_path}", file=sys.stderr)

    print(report_text, end="")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
