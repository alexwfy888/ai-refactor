#!/usr/bin/env python
"""Convert processDefine.json to an AI-friendly markdown document.

Usage:
    python convert_process_to_ai_md.py <api_dir_or_processDefine.json>

The output is printed to stdout; redirect to a file if needed:
    python convert_process_to_ai_md.py api_2416814859471872/ > processDefine.ai.md
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


# Node types whose results can be injected via @YqnResource("NodeId")
RESULT_PRODUCING_TYPES = {
    "model",
    "assembleTask",
    "dslAssembleTask",
    "serviceTask",
    "es",
    "fileService",
    "generalDataQueryService",
    "childProcess",
}

GATEWAY_TYPES = {
    "parallelGatewayV2",
    "parallelGateway",
    "complexGateway",
    "exclusiveGatewayV2",
    "exclusiveGateway",
}

EVENT_TYPES = {"startEvent", "endEvent", "catchStarted", "catchEnded"}

# Nodes that are purely structural / have no user-authored script.
# They are silently skipped by extract_scripts() to avoid spurious entries
# from the generic fallback branch.
NO_SCRIPT_TYPES = {
    "startEvent",
    "endEvent",
    "catchStarted",
    "catchEnded",
    "complexGateway",
    "loop",
    "break",
    "continue",
    "transactionBegin",
    "transactionCommit",
    "textAnnotation",
}


# --------------------------------------------------------------------------- #
# I/O
# --------------------------------------------------------------------------- #


def resolve_inputs(arg: str) -> tuple[Path, Path | None, Path | None]:
    """Return (processDefine.json path, req dir, resp dir)."""
    p = Path(arg)
    if p.is_file():
        api_dir = p.parent
        pd = p
    elif p.is_dir():
        api_dir = p
        pd = api_dir / "processDefine.json"
        if not pd.exists():
            raise SystemExit(f"processDefine.json not found in {api_dir}")
    else:
        raise SystemExit(f"Not a file or directory: {arg}")
    req_dir = api_dir / "req" if (api_dir / "req").is_dir() else None
    resp_dir = api_dir / "resp" if (api_dir / "resp").is_dir() else None
    return pd, req_dir, resp_dir


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def find_repo_root(start: Path) -> Path | None:
    cur = start.resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def iter_process_define_files(repo_root: Path):
    patterns = (
        "**/composer/api/**/processDefine.json",
        "**/composer/process/**/processDefine.json",
        "**/composer/job/**/processDefine.json",
    )
    seen: set[Path] = set()
    for pattern in patterns:
        for path in repo_root.glob(pattern):
            resolved = path.resolve()
            banned_parts = {"target", "build", ".git", "out"}
            if any(part in banned_parts for part in resolved.parts):
                continue
            if resolved not in seen:
                seen.add(resolved)
                yield resolved


def build_process_index(repo_root: Path | None) -> dict[str, Path]:
    index: dict[str, Path] = {}
    if repo_root is None:
        return index
    for pd_path in iter_process_define_files(repo_root):
        try:
            data = load_json(pd_path)
        except Exception:
            continue
        process_id = data.get("process", {}).get("id")
        if process_id in (None, ""):
            continue
        index.setdefault(str(process_id), pd_path.parent)
    return index


def _cache_root() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "yqn-composer"


def build_mq_model_index() -> dict[str, dict[str, str]]:
    """Map MQ model display name -> {className, classPath} from cached msg_models metadata."""
    index: dict[str, dict[str, str]] = {}
    cache_root = _cache_root()
    if not cache_root.exists():
        return index

    for path in cache_root.glob("mapper_index_*.json"):
        try:
            data = load_json(path)
        except Exception:
            continue
        msg_models = data.get("msg_models") or {}
        if not isinstance(msg_models, dict):
            continue
        for _, queries in msg_models.items():
            if not isinstance(queries, dict):
                continue
            for _, items in queries.items():
                if not isinstance(items, list):
                    continue
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    model_name = (
                        item.get("modelName")
                        or item.get("description")
                        or item.get("name")
                        or ""
                    )
                    class_name = item.get("className") or ""
                    class_path = item.get("classPath") or ""
                    if not model_name:
                        continue
                    index.setdefault(
                        model_name,
                        {
                            "className": class_name,
                            "classPath": class_path,
                        },
                    )
    return index


# --------------------------------------------------------------------------- #
# Graph helpers
# --------------------------------------------------------------------------- #


def build_graph(nodes: list[dict], lines: list[dict]):
    nodes_by_id = {n["id"]: n for n in nodes}
    fwd: dict[str, list[str]] = defaultdict(list)
    rev: dict[str, list[str]] = defaultdict(list)
    for ln in lines:
        src = ln.get("sourceRef")
        tgt = ln.get("targetRef")
        if src and tgt:
            fwd[src].append(tgt)
            rev[tgt].append(src)
    return nodes_by_id, fwd, rev


def topo_sort(nodes_by_id: dict[str, dict], fwd: dict[str, list[str]]) -> list[str]:
    """Kahn's algorithm. Returns node IDs in topological order."""
    indeg: dict[str, int] = {nid: 0 for nid in nodes_by_id}
    for src, tgts in fwd.items():
        for t in tgts:
            if t in indeg:
                indeg[t] += 1
    queue = [n for n, d in indeg.items() if d == 0]
    order: list[str] = []
    while queue:
        # pop in a stable order (startEvent first if present)
        queue.sort(key=lambda n: (0 if nodes_by_id[n]["type"] == "startEvent" else 1, n))
        cur = queue.pop(0)
        order.append(cur)
        for t in fwd.get(cur, []):
            indeg[t] -= 1
            if indeg[t] == 0:
                queue.append(t)
    # Append any unreachable nodes at the end to avoid losing them
    for nid in nodes_by_id:
        if nid not in order:
            order.append(nid)
    return order


def ancestors_of(node_id: str, rev: dict[str, list[str]]) -> set[str]:
    """All transitive ancestors of node_id (does not include node_id)."""
    seen: set[str] = set()
    stack = list(rev.get(node_id, []))
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(rev.get(cur, []))
    return seen


# --------------------------------------------------------------------------- #
# Script extraction
# --------------------------------------------------------------------------- #


def _is_dsl_mode(node: dict) -> bool:
    """Return True if the node uses DSL parameter build mode (JSON script instead of Java)."""
    return (node.get("parameterBulidType") or "").lower() == "dsl"


def extract_scripts(node: dict) -> list[dict]:
    """Return list of Java-script descriptors embedded in the node.

    DSL scripts (dslBulidData.*) are intentionally skipped — users don't want
    them emitted as "scripts to implement". Only Java scripts are returned.

    Each descriptor is: { id, role, param_name }.
    """
    t = node.get("type")
    out: list[dict] = []

    # Purely structural nodes have no user scripts.
    if t in NO_SCRIPT_TYPES:
        return out

    if t in ("model", "generalDataQueryService"):
        role_prefix = t  # keeps distinct role name per node type
        for pname, sid in (node.get("inputScriptIds") or {}).items():
            if sid:
                out.append({"id": sid, "role": f"{role_prefix}.input", "param_name": pname})
        sid = node.get("executeScriptId")
        if sid:
            out.append({"id": sid, "role": f"{role_prefix}.execute", "param_name": None})

    elif t == "assembleTask":
        sid = node.get("scriptId")
        if sid:
            out.append({"id": sid, "role": "assembleTask.logic", "param_name": None})

    elif t == "dslAssembleTask":
        # Pure DSL node — no Java scripts to implement.
        pass

    elif t == "serviceTask":
        if not _is_dsl_mode(node):
            sid = node.get("inputScriptId")
            if sid:
                out.append({"id": sid, "role": "serviceTask.input", "param_name": None})
        sid = node.get("executeScriptId")
        if sid:
            out.append({"id": sid, "role": "serviceTask.execute", "param_name": None})
        sid = node.get("assertScriptId")
        if sid:
            out.append({"id": sid, "role": "serviceTask.assert", "param_name": None})

    elif t == "es":
        for pname, sid in (node.get("inputScriptIds") or {}).items():
            if sid:
                out.append({"id": sid, "role": "es.input", "param_name": pname})
        sid = node.get("executeScriptId")
        if sid:
            out.append({"id": sid, "role": "es.execute", "param_name": None})

    elif t == "childProcess":
        if not _is_dsl_mode(node):
            sid = node.get("inputScriptId")
            if sid:
                out.append({"id": sid, "role": "childProcess.input", "param_name": None})
        sid = node.get("executeScriptId")
        if sid:
            out.append({"id": sid, "role": "childProcess.execute", "param_name": None})

    elif t == "fileService":
        if not _is_dsl_mode(node):
            sid = node.get("inputScriptId")
            if sid:
                out.append({"id": sid, "role": "fileService.input", "param_name": None})

    elif t == "msg":
        sid = node.get("scriptId")
        if sid:
            out.append({"id": sid, "role": "msg.payload", "param_name": None})

    elif t == "validTask":
        sid = node.get("scriptId")
        if sid:
            out.append({"id": sid, "role": "validTask.check", "param_name": None})

    elif t in ("lock", "unlock"):
        if not _is_dsl_mode(node):
            sid = node.get("inputScriptId")
            if sid:
                out.append({"id": sid, "role": f"{t}.keys", "param_name": None})

    elif t in (
        "parallelGatewayV2",
        "exclusiveGatewayV2",
        "parallelGateway",
        "exclusiveGateway",
    ):
        sid = node.get("scriptId")
        if sid:
            out.append({"id": sid, "role": f"{t}.router", "param_name": None})

    else:
        # Generic safety-net for unknown/new node types
        sid = node.get("scriptId")
        if sid:
            out.append({"id": sid, "role": f"{t}.script", "param_name": None})
        sid = node.get("executeScriptId")
        if sid:
            out.append({"id": sid, "role": f"{t}.execute", "param_name": None})
        if not _is_dsl_mode(node):
            sid = node.get("inputScriptId")
            if sid:
                out.append({"id": sid, "role": f"{t}.input", "param_name": None})
        for pname, sid in (node.get("inputScriptIds") or {}).items():
            if sid:
                out.append({"id": sid, "role": f"{t}.input", "param_name": pname})

    return out


# --------------------------------------------------------------------------- #
# Return type inference
# --------------------------------------------------------------------------- #


def _param_classpath(node: dict, param_name: str | None) -> str | None:
    if not param_name:
        return None
    for pbt in node.get("parameterBulidTypes", []) or []:
        if pbt.get("name") == param_name and pbt.get("classpath"):
            return pbt["classpath"]
    for p in node.get("parameters", []) or []:
        if p.get("name") == param_name and p.get("type"):
            return p["type"]
    return None


def infer_return_type(
    script: dict,
    node: dict,
    *,
    mq_model_index: dict[str, dict[str, str]] | None = None,
) -> str:
    role = script["role"]
    pname = script.get("param_name")

    if role.endswith(".execute") or role.endswith(".assert"):
        return "java.lang.Boolean"

    if role in ("model.input", "es.input", "generalDataQueryService.input"):
        cp = _param_classpath(node, pname)
        return cp or "?"

    if role == "serviceTask.input":
        mobj = node.get("methodObj") or {}
        return mobj.get("dependencyReqClassName") or "?"

    if role == "childProcess.input":
        # Child process input script must return the subprocess's requestType
        return node.get("requestType") or "?"

    if role == "fileService.input":
        # File services typically expect a List of file IDs/keys
        return "java.util.List"

    if role == "msg.payload":
        model_name = node.get("modelName") or ""
        if model_name and mq_model_index and model_name in mq_model_index:
            return mq_model_index[model_name].get("classPath") or "java.lang.Object"
        return "java.lang.Object"

    if role == "validTask.check":
        # ValidTask scripts usually throw on failure; nominal return is Object
        return "java.lang.Object"

    if role in ("lock.keys", "unlock.keys"):
        # Lock/unlock scripts return an object with a `lockKeys` field (List<String>)
        return "java.lang.Object"

    if role.endswith(".logic"):
        # AssembleTask.run() typically returns Object (or null after populating responseModel)
        return "java.lang.Object"

    if role.endswith(".router"):
        cvd = node.get("choiceValueDef", "") or ""
        values: list[str] = []
        try:
            parsed = json.loads(cvd) if cvd else []
            values = [str(v.get("value")) for v in parsed if v.get("value") is not None]
        except Exception:
            values = []
        is_parallel = role.startswith("parallelGatewayV2")
        if values:
            if all(v in ("true", "false") for v in values):
                base = "java.lang.Boolean"
            elif all(re.fullmatch(r"-?\d+", v) for v in values):
                base = "java.lang.Integer"
            else:
                base = "java.lang.String"
            return f"java.util.List<{base}>" if is_parallel else base
        return "java.util.List<java.lang.String>" if is_parallel else "java.lang.Object"

    # generic input fallback
    if role.endswith(".input"):
        return _param_classpath(node, pname) or "?"

    return "java.lang.Object"


def infer_node_output_type(node: dict) -> str | None:
    """Return type of this node's result (what downstream @YqnResource sees).

    None for non-result-producing node types.
    """
    t = node.get("type")
    if t not in RESULT_PRODUCING_TYPES:
        return None
    if t in ("model", "generalDataQueryService"):
        rt = node.get("returnType")
        if rt:
            return rt
        entity = (node.get("executePlan") or {}).get("entityCode")
        method = node.get("methodName", "")
        if entity and method.startswith("select") and "Example" in method:
            return f"java.util.List<{entity}>"
        if entity:
            return entity
        return "?"
    if t == "serviceTask":
        return (node.get("methodObj") or {}).get("dependencyRespClassName") or "?"
    if t == "childProcess":
        return node.get("responseType") or "?"
    if t == "es":
        # Can't reliably infer; leave blank
        return "?"
    if t == "fileService":
        return "?"
    if t in ("assembleTask", "dslAssembleTask"):
        return "java.lang.Object"
    return "?"


# --------------------------------------------------------------------------- #
# Schema summary (req.json / resp.json)
# --------------------------------------------------------------------------- #


def summarize_schema(schema: dict | None, max_depth: int = 2) -> str:
    if not schema or not isinstance(schema, dict):
        return "_无_"
    return _render_schema_props(schema, depth=0, max_depth=max_depth) or "_无_"


def _render_schema_props(schema: dict, depth: int, max_depth: int) -> str:
    if schema.get("type") != "object":
        return ""
    props = schema.get("properties", {}) or {}
    required = set(schema.get("required", []) or [])
    lines: list[str] = []
    indent = "  " * depth
    for name, desc in props.items():
        if not isinstance(desc, dict):
            continue
        t = desc.get("javaType") or desc.get("type") or "?"
        description = desc.get("description", "")
        req_marker = " **(必填)**" if name in required else ""
        bits = [f"{indent}- `{name}`: `{t}`{req_marker}"]
        if description:
            bits.append(f" — {description}")
        lines.append("".join(bits))
        # Recurse for nested objects (one level deep by default)
        if depth + 1 < max_depth:
            if desc.get("type") == "object" and desc.get("properties"):
                lines.append(_render_schema_props(desc, depth + 1, max_depth))
            elif desc.get("type") == "array":
                item = desc.get("items") or {}
                if item.get("type") == "object" and item.get("properties"):
                    lines.append(f"{indent}  - _元素字段_:")
                    lines.append(_render_schema_props(item, depth + 2, max_depth))
    return "\n".join(l for l in lines if l)


# --------------------------------------------------------------------------- #
# Mermaid diagram
# --------------------------------------------------------------------------- #


_MERMAID_ESCAPE = re.compile(r'["\\`]')


def _mm_label(node: dict) -> str:
    nid = node["id"]
    name = node.get("name") or ""
    t = node.get("type", "")
    label = f"{nid}<br/>{name}" if name else nid
    label = _MERMAID_ESCAPE.sub("", label)
    if t in EVENT_TYPES:
        return f'(({label}))'
    if t in GATEWAY_TYPES:
        return f'{{{label}}}'
    return f'["{label}"]'


def generate_mermaid(nodes_by_id: dict, lines: list[dict]) -> str:
    out = ["```mermaid", "flowchart TD"]
    seen_nodes: set[str] = set()
    for ln in lines:
        s = ln.get("sourceRef")
        t = ln.get("targetRef")
        if not (s and t) or s not in nodes_by_id or t not in nodes_by_id:
            continue
        if s not in seen_nodes:
            out.append(f"    {s}{_mm_label(nodes_by_id[s])}")
            seen_nodes.add(s)
        if t not in seen_nodes:
            out.append(f"    {t}{_mm_label(nodes_by_id[t])}")
            seen_nodes.add(t)
        edge_label = ln.get("name") or ln.get("choiceValue") or ""
        edge_label = _MERMAID_ESCAPE.sub("", str(edge_label))
        if edge_label:
            out.append(f"    {s} -->|{edge_label}| {t}")
        else:
            out.append(f"    {s} --> {t}")
    out.append("```")
    return "\n".join(out)


def _child_process_nodes(nodes: list[dict]) -> list[dict]:
    return [n for n in nodes if n.get("type") == "childProcess"]


def _compact_topology_summary(pd: dict) -> list[str]:
    nodes = pd.get("nodes", []) or []
    lines = pd.get("lines", []) or []
    nodes_by_id, fwd, _ = build_graph(nodes, lines)
    topo = topo_sort(nodes_by_id, fwd)
    items: list[str] = []
    for nid in topo:
        node = nodes_by_id[nid]
        if node.get("type") not in RESULT_PRODUCING_TYPES:
            continue
        items.append(f"- `{nid}` ({node.get('type')}) {node.get('name', '')}")
    return items


def render_child_process_tree(
    *,
    node: dict,
    process_index: dict[str, Path],
    repo_root: Path | None,
    seen_process_ids: set[str],
    depth: int = 0,
) -> list[str]:
    process_id = node.get("processId")
    process_key = str(process_id) if process_id not in (None, "") else ""
    heading = "#" * min(6, depth + 3)
    title = node.get("name") or node.get("id") or "childProcess"

    out: list[str] = [f"{heading} 子流程 `{title}`", ""]
    out.append(f"- **节点 ID**：`{node.get('id', '?')}`")
    out.append(f"- **processId**：`{process_key or '?'}`")
    out.append(f"- **requestType**：`{node.get('requestType') or '?'}`")
    out.append(f"- **responseType**：`{node.get('responseType') or '?'}`")

    if not process_key:
        out.append("- **状态**：未声明 `processId`，无法继续解析")
        out.append("")
        return out

    flow_dir = process_index.get(process_key)
    if flow_dir is None:
        out.append("- **状态**：未在当前仓库中找到对应流程目录")
        out.append("")
        return out

    out.append(f"- **流程目录**：`{flow_dir}`")

    if process_key in seen_process_ids:
        out.append("- **状态**：检测到递归引用，停止继续展开")
        out.append("")
        return out

    child_pd_path = flow_dir / "processDefine.json"
    try:
        child_pd = load_json(child_pd_path)
    except Exception as exc:
        out.append(f"- **状态**：读取子流程失败：`{exc}`")
        out.append("")
        return out

    child_req = flow_dir / "req" / "req.json"
    child_resp = flow_dir / "resp" / "resp.json"
    req_schema = load_json(child_req) if child_req.exists() else None
    resp_schema = load_json(child_resp) if child_resp.exists() else None
    child_nodes = child_pd.get("nodes", []) or []
    child_lines = child_pd.get("lines", []) or []
    child_nodes_by_id, child_fwd, _ = build_graph(child_nodes, child_lines)
    child_topo = topo_sort(child_nodes_by_id, child_fwd)
    child_scripts = [s for n in child_nodes for s in extract_scripts(n)]
    process_meta = child_pd.get("process", {}) or {}

    out.append(f"- **子流程类型**：`{process_meta.get('type') or flow_dir.parent.name}`")
    out.append(f"- **子流程节点数**：{len(child_nodes)}")
    out.append(f"- **子流程连线数**：{len(child_lines)}")
    out.append(f"- **子流程脚本数**：{len(child_scripts)}")
    out.append("")
    out.append("**子流程拓扑**：")
    out.append("")
    out.append(generate_mermaid(child_nodes_by_id, child_lines))
    out.append("")
    out.append("**按拓扑顺序的业务节点**：")
    out.append("")
    topo_lines = _compact_topology_summary(child_pd)
    out.extend(topo_lines or ["- _无_"])
    out.append("")

    if req_schema or resp_schema:
        out.append("**子流程请求/响应摘要**：")
        out.append("")
        out.append("- `RequestModel`")
        req_text = summarize_schema(req_schema)
        out.extend(f"  {line}" if line else "" for line in req_text.splitlines())
        out.append("- `ResponseModel`")
        resp_text = summarize_schema(resp_schema)
        out.extend(f"  {line}" if line else "" for line in resp_text.splitlines())
        out.append("")

    nested = _child_process_nodes(child_nodes)
    if nested:
        out.append("**子流程内部继续调用的 childProcess 节点**：")
        out.append("")
        for child in nested:
            out.append(
                f"- `{child.get('id', '?')}` {child.get('name', '')} "
                f"(processId=`{child.get('processId', '?')}`)"
            )
        out.append("")
        next_seen = set(seen_process_ids)
        next_seen.add(process_key)
        for child in nested:
            out.extend(
                render_child_process_tree(
                    node=child,
                    process_index=process_index,
                    repo_root=repo_root,
                    seen_process_ids=next_seen,
                    depth=depth + 1,
                )
            )

    return out


# --------------------------------------------------------------------------- #
# Business hint generation
# --------------------------------------------------------------------------- #


def _short_type(java_type: str) -> str:
    """Strip package prefix from a java type string (preserve generics)."""
    if not java_type or java_type == "?":
        return java_type
    def strip(m: re.Match) -> str:
        return m.group(0).rsplit(".", 1)[-1]
    return re.sub(r"[a-zA-Z_][\w.]*", strip, java_type)


def gen_hint(
    script: dict,
    node: dict,
    *,
    mq_model_index: dict[str, dict[str, str]] | None = None,
) -> str:
    role = script["role"]
    name = node.get("name") or node["id"]

    if role in ("model.input", "generalDataQueryService.input"):
        pname = script.get("param_name")
        cp = _param_classpath(node, pname) or "?"
        short = _short_type(cp)
        method = node.get("methodName", "")
        if "Example" in short:
            return f"构建 `{short}` 查询条件，供 `{method}` 使用（节点：{name}）"
        if short in ("Long", "Integer", "String"):
            return f"返回 `{short}` 作为 `{method}` 的 `{pname}` 参数（节点：{name}）"
        return f"构造 `{short}` 作为 `{method}` 的 `{pname}` 参数（节点：{name}）"

    if role in ("model.execute", "generalDataQueryService.execute"):
        return f"返回 `Boolean` 控制 `{name}` 是否执行（false 则跳过，常用于前置数据为空时跳过）"

    if role == "serviceTask.input":
        req_cls = (node.get("methodObj") or {}).get("dependencyReqClassName", "?")
        svc = (node.get("methodObj") or {}).get("name") or name
        return f"构建 `{_short_type(req_cls)}` 请求参数，调用 `{svc}`"

    if role == "serviceTask.execute":
        return f"返回 `Boolean` 控制是否调用 `{name}`（false 跳过此服务调用）"

    if role == "serviceTask.assert":
        return f"对 `{name}` 的响应进行断言校验，返回 `Boolean`"

    if role == "es.input":
        pname = script.get("param_name")
        cp = _param_classpath(node, pname) or ""
        if pname == "queryBuilder":
            return f"构建 ES `QueryBuilder`，用于 `{name}` 查询（{_short_type(cp)}）"
        if pname == "pageParam":
            return f"构建分页/排序 `PageParam`，用于 `{name}` 查询"
        return f"构造 `{_short_type(cp)}` 作为 `{name}` 的 `{pname}` 参数"

    if role == "childProcess.input":
        rt = node.get("requestType") or "?"
        return f"构建子流程 `{name}` 的请求参数 `{_short_type(rt)}`"

    if role == "childProcess.execute":
        return f"返回 `Boolean` 控制是否调用子流程 `{name}`（false 跳过）"

    if role == "fileService.input":
        return f"构建 `{name}` 的文件服务入参（通常是 `List<文件ID/Key>`）"

    if role == "msg.payload":
        topic = node.get("topic") or node.get("queue") or ""
        tag = f"（topic：`{topic}`）" if topic else ""
        model_name = node.get("modelName") or ""
        if model_name and mq_model_index and model_name in mq_model_index:
            class_path = mq_model_index[model_name].get("classPath") or "?"
            return f"构造 MQ 消息体，由 `{name}` 发送{tag}；返回类型用 `{_short_type(class_path)}`，不要写 `Object`"
        return f"构造 MQ 消息体，由 `{name}` 发送{tag}；若节点已配置 `modelName`，先解析真实 `classPath`，不要直接写 `Object`"

    if role == "validTask.check":
        return f"对数据进行校验：`{name}`（不通过时应抛业务异常）"

    if role in ("lock.keys", "unlock.keys"):
        op = "加锁" if role.startswith("lock") else "解锁"
        return f"构造{op}所需的 key 列表（节点：{name}），返回对象需含 `lockKeys` 字段"

    if role.endswith(".router"):
        cvd = node.get("choiceValueDef", "") or ""
        return f"根据业务条件返回分支值（可选值定义：`{cvd}`），决定走哪条路径"

    if role.endswith(".logic"):
        return f"业务脚本：{name}（具体逻辑需人工填入 `run()` 方法体）"

    return f"节点 {name} 的脚本，角色：{role}"


# --------------------------------------------------------------------------- #
# Main rendering
# --------------------------------------------------------------------------- #


def render(
    pd: dict,
    api_dir: Path,
    req_schema: dict | None,
    resp_schema: dict | None,
    *,
    process_index: dict[str, Path] | None = None,
    repo_root: Path | None = None,
) -> str:
    nodes: list[dict] = pd.get("nodes", []) or []
    lines: list[dict] = pd.get("lines", []) or []
    process = pd.get("process", {}) or {}
    mq_model_index = build_mq_model_index()

    nodes_by_id, fwd, rev = build_graph(nodes, lines)
    topo = topo_sort(nodes_by_id, fwd)
    topo_pos = {n: i for i, n in enumerate(topo)}

    api_name = api_dir.name
    api_id = process.get("id", api_name)

    out: list[str] = []

    # -- Section 1: overview -------------------------------------------------
    out.append(f"# {api_name} — 流程实现指南")
    out.append("")
    out.append("## 1. 接口概览")
    out.append("")
    out.append("| 项 | 值 |")
    out.append("|---|---|")
    out.append(f"| API ID | `{api_id}` |")
    out.append(f"| 节点总数 | {len(nodes)} |")
    all_scripts = [s for n in nodes for s in extract_scripts(n)]
    out.append(f"| 脚本清单数 | {len(all_scripts)} |")
    out.append(f"| 连线数 | {len(lines)} |")
    out.append("")

    # -- Section 2: topology -------------------------------------------------
    out.append("## 2. 执行拓扑")
    out.append("")
    out.append(generate_mermaid(nodes_by_id, lines))
    out.append("")
    out.append("**按拓扑顺序的业务节点（仅 result-producing）**：")
    out.append("")
    for nid in topo:
        node = nodes_by_id[nid]
        if node["type"] not in RESULT_PRODUCING_TYPES:
            continue
        name = node.get("name", "")
        out.append(f"- `{nid}` ({node['type']}) {name}")
    out.append("")

    # -- Section 3: node reference table ------------------------------------
    model_nodes = [n for n in nodes if n["type"] in ("model", "generalDataQueryService")]
    if model_nodes:
        out.append("## 3. Model / 通用查询 节点元数据")
        out.append("")
        out.append("| 节点 | 名称 | Mapper | 方法 | 参数 | 返回类型 |")
        out.append("|---|---|---|---|---|---|")
        for n in model_nodes:
            params = ", ".join(
                f"{p.get('name')}: {_short_type(p.get('type', '?'))}"
                for p in (n.get("parameters") or [])
            )
            out.append(
                f"| `{n['id']}` | {n.get('name','')} | `{_short_type(n.get('classFullName',''))}` "
                f"| `{n.get('methodName','')}` | {params or '—'} "
                f"| `{_short_type(n.get('returnType','?'))}` |"
            )
        out.append("")

    svc_nodes = [n for n in nodes if n["type"] == "serviceTask"]
    if svc_nodes:
        out.append("## 3b. ServiceTask 节点元数据")
        out.append("")
        out.append("| 节点 | 名称 | 应用 | 路径 | 请求类型 | 响应类型 |")
        out.append("|---|---|---|---|---|---|")
        for n in svc_nodes:
            mo = n.get("methodObj") or {}
            out.append(
                f"| `{n['id']}` | {n.get('name','')} | {mo.get('appName','')} "
                f"| `{mo.get('path','')}` | `{_short_type(mo.get('dependencyReqClassName','?'))}` "
                f"| `{_short_type(mo.get('dependencyRespClassName','?'))}` |"
            )
        out.append("")

    es_nodes = [n for n in nodes if n["type"] == "es"]
    if es_nodes:
        out.append("## 3c. ES 节点元数据")
        out.append("")
        out.append("| 节点 | 名称 | Repository | 方法 |")
        out.append("|---|---|---|---|")
        for n in es_nodes:
            out.append(
                f"| `{n['id']}` | {n.get('name','')} "
                f"| `{_short_type(n.get('repositoryClassPath',''))}` | `{n.get('methodName','')}` |"
            )
        out.append("")

    child_nodes = [n for n in nodes if n["type"] == "childProcess"]
    if child_nodes:
        out.append("## 3d. ChildProcess 节点元数据")
        out.append("")
        out.append("| 节点 | 名称 | processId | 请求类型 | 响应类型 |")
        out.append("|---|---|---|---|---|")
        for n in child_nodes:
            out.append(
                f"| `{n['id']}` | {n.get('name','')} | `{n.get('processId','?')}` "
                f"| `{_short_type(n.get('requestType','?'))}` | `{_short_type(n.get('responseType','?'))}` |"
            )
        out.append("")

    msg_nodes = [n for n in nodes if n["type"] == "msg"]
    if msg_nodes:
        out.append("## 3e. Msg 节点元数据")
        out.append("")
        out.append("| 节点 | 名称 | modelName | 返回类型 | connection | exchange | routingKey |")
        out.append("|---|---|---|---|---|---|---|")
        for n in msg_nodes:
            model_name = n.get("modelName") or ""
            model_info = mq_model_index.get(model_name, {})
            return_type = model_info.get("classPath") or "java.lang.Object"
            out.append(
                f"| `{n['id']}` | {n.get('name','')} | {model_name or '—'} "
                f"| `{_short_type(return_type)}` | `{n.get('connection','')}` "
                f"| `{n.get('exchange','')}` | `{n.get('routingKey','')}` |"
            )
        out.append("")

    # -- Section 4: script implementation plan ------------------------------
    out.append("## 4. 脚本清单（按执行顺序）")
    out.append("")
    out.append("每个脚本对应一个 `Script_<id>.java` 文件，类名 = 文件名。")
    out.append("> 通用注入（`Context` / `RequestModel` / `@Autowired` 等）见第 5 节，此处不再重复；")
    out.append("> 每条脚本只列出它**独有**的可注入业务节点与业务提示。")
    out.append("")

    # Sort scripts by the topological position of their owning node
    enriched: list[tuple[int, dict, dict]] = []  # (topo_idx, script, node)
    for n in nodes:
        for s in extract_scripts(n):
            enriched.append((topo_pos.get(n["id"], 9999), s, n))
    enriched.sort(key=lambda x: x[0])

    for _, script, node in enriched:
        sid = script["id"]
        role = script["role"]
        pname = script.get("param_name")
        ret = infer_return_type(script, node, mq_model_index=mq_model_index)
        anc_ids = ancestors_of(node["id"], rev)
        # keep only business nodes and preserve topo order
        anc_business = [
            a for a in topo
            if a in anc_ids and nodes_by_id[a]["type"] in RESULT_PRODUCING_TYPES
        ]
        hint = gen_hint(script, node, mq_model_index=mq_model_index)

        header_bits = [f"Script_{sid}", role]
        if pname:
            header_bits.append(f"param=`{pname}`")
        header_bits.append(f"节点 `{node['id']}`")
        out.append(f"### {'  —  '.join(header_bits)}")
        out.append("")
        out.append(f"- **所在节点**：`{node['id']}` ({node.get('type')}) {node.get('name','')}")
        out.append(f"- **返回类型**：`{ret}`")
        if anc_business:
            out.append(f"- **可注入的业务节点** ({len(anc_business)})：")
            for a in anc_business:
                an = nodes_by_id[a]
                otype = infer_node_output_type(an) or "?"
                out.append(f"    - `@YqnResource(\"{a}\")` → `{_short_type(otype)}`  _{an.get('name','')}_")
        else:
            out.append("- **可注入的业务节点**：（无上游业务节点）")
        if role.endswith(".logic") or role == "assembleTask.logic":
            out.append("- **额外可注入**：`@YqnResource private ResponseModel responseModel;`")
        out.append(f"- **业务提示**：{hint}")
        # extra: executePlan hints for model
        if node.get("type") in ("model", "generalDataQueryService"):
            ep = node.get("executePlan") or {}
            show_vos = ep.get("showVOs") or []
            target_tables = ep.get("targetTables") or []
            if show_vos:
                out.append(f"- **关联 VO（showVOs）**：{', '.join(show_vos)}")
            if target_tables:
                tt_desc = ", ".join(
                    f"{tt.get('entityCode','?')}({tt.get('sourceJoinField','?')}={tt.get('targetJoinField','?')})"
                    for tt in target_tables
                )
                out.append(f"- **级联查询（targetTables）**：{tt_desc}")
            sel_paths = node.get("selectedPath") or []
            if sel_paths:
                out.append(f"- **selectedPath**：{', '.join(sel_paths)}")
        out.append("")

    # -- Section 5: coding convention ---------------------------------------
    out.append("## 5. 编码约定（统一）")
    out.append("")
    out.append(f"- **包名**：`com.yqn.framework.composer.api.{api_name}.script`")
    out.append("- **实现接口**：`com.yqn.framework.composer.language.annotation.IScript`")
    out.append("- **通用注入**：")
    out.append("    ```java")
    out.append("    @YqnResource private Context context;")
    out.append("    @YqnResource private RequestModel requestModel;     // 自动匹配当前 api 的入参类")
    out.append("    @YqnResource private ResponseModel responseModel;   // 仅业务组装脚本需要")
    out.append("    ```")
    out.append("- **前置节点注入**：`@YqnResource(\"NodeId\") private <ReturnType> fieldName;`")
    out.append("- **Spring Bean 注入**：`@Autowired` / `@Resource`")
    out.append("- **方法签名**：`public <返回类型> run()` —— 必须与本文档第 4 节中声明的 **返回类型** 严格一致")
    out.append("")

    # -- Section 6: req/resp schema summary ---------------------------------
    out.append("## 6. 请求/响应模型摘要")
    out.append("")
    out.append("### RequestModel")
    out.append("")
    out.append(summarize_schema(req_schema))
    out.append("")
    out.append("### ResponseModel")
    out.append("")
    out.append(summarize_schema(resp_schema))
    out.append("")

    if child_nodes:
        out.append("## 7. 子流程递归摘要")
        out.append("")
        if not process_index:
            out.append("_未找到仓库流程索引，无法继续递归解析 childProcess。_")
            out.append("")
        else:
            for child in child_nodes:
                out.extend(
                    render_child_process_tree(
                        node=child,
                        process_index=process_index,
                        repo_root=repo_root,
                        seen_process_ids={str(api_id)},
                        depth=0,
                    )
                )

    return "\n".join(out)


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    pd_path, req_dir, resp_dir = resolve_inputs(argv[1])
    repo_root = find_repo_root(pd_path.parent)
    process_index = build_process_index(repo_root)
    pd = load_json(pd_path)
    req_schema = load_json(req_dir / "req.json") if req_dir and (req_dir / "req.json").exists() else None
    resp_schema = load_json(resp_dir / "resp.json") if resp_dir and (resp_dir / "resp.json").exists() else None
    md = render(
        pd,
        pd_path.parent,
        req_schema,
        resp_schema,
        process_index=process_index,
        repo_root=repo_root,
    )
    sys.stdout.write(md)
    if not md.endswith("\n"):
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
