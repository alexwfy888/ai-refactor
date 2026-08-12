#!/usr/bin/env python
"""读取 YQN 低代码前端页面流 (page.json + 同目录 flow_*.json)，输出人类可读报告。

用法:
    python read_page_flow.py <page.json 或 page 目录>
    python read_page_flow.py <path> --flow flow_xxx      # 只看某条流
    python read_page_flow.py <path> --section flows       # 只看某部分
                                  (sections: summary|components|layout|context|events|flows)
    python read_page_flow.py <path> --no-layout           # 跳过布局树(通常最长)

仅用标准库, 不依赖任何第三方包。核心价值: 把不可读的 8 位 hex 组件 ID
自动还原成「标签」#id, 并把 flow 节点渲染成缩进的步骤树。
"""
import argparse
import json
import os
import re
import sys

# 匹配 $.component.<id> 与 $.logic.component.<id>（id 为 8 位 hex），保留 logic. 前缀
COMP_RE = re.compile(r"\$\.(logic\.)?component\.([0-9a-f]{8})")

NODE_TYPE_CN = {
    "callApi": "调用接口",
    "callLogic": "调用内置逻辑",
    "assignment": "赋值→上下文",
    "if": "条件判断 if",
    "switch": "多分支 switch",
    "concurrency": "并发执行",
    "popMsg": "提示消息",
    "popModal": "弹出弹窗",
    "popNotice": "通知",
    "popExceptionMsg": "异常提示",
    "popWiki": "Wiki 提示",
    "pub": "发布订阅事件",
    "subPage": "打开子页面",
    "subFlows": "调用子流程",
    "goto": "跳转节点",
    "setValue": "设置组件值",
    "validate": "表单校验",
    "reset": "重置",
    "response": "返回响应",
    "stop": "终止流程",
    "wait": "等待",
    "redirect": "页面跳转",
    "download": "下载",
    "preview": "预览",
    "copyToClipboard": "复制到剪贴板",
    "close": "关闭",
    "loadData": "加载数据",
}

EVENT_CN = {
    "click": "点击",
    "loadData": "加载数据(初始化)",
    "change": "值变化",
    "blur": "失焦",
    "focus": "聚焦",
    "submit": "提交",
    "confirm": "确认",
    "cancel": "取消",
    "search": "搜索",
    "select": "选中",
    "rowClick": "行点击",
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_paths(target):
    """返回 (page_json_path, page_dir)。target 可为 page.json 或目录。"""
    if os.path.isdir(target):
        pj = os.path.join(target, "page.json")
        return pj, target
    return target, os.path.dirname(os.path.abspath(target))


def trunc(s, n=48):
    s = str(s).replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def comp_caption(cid, comps):
    """单个组件的简短描述: 类型「标签」。"""
    c = comps.get(cid)
    if not c:
        return f"#{cid}(未知)"
    t = c.get("componentType", "?")
    label = c.get("label")
    val = c.get("value")
    if not label and isinstance(val, str) and not val.startswith("$.") and val.strip():
        label = val
    if not label:
        label = c.get("placeholder")
    if label:
        return f"{t}「{trunc(label, 20)}」"
    return t


def humanize(expr, comps):
    """把表达式里的 $.component.<id> 替换成「标签」#id, 其余原样保留。"""
    if not isinstance(expr, str):
        return expr

    def repl(m):
        prefix = "$.logic." if m.group(1) else ""
        cid = m.group(2)
        c = comps.get(cid)
        if not c:
            return f"{prefix}组件#{cid}(未在本页定义)"
        cap = comp_caption(cid, comps)
        return f"{prefix}{cap}#{cid}"

    return COMP_RE.sub(repl, expr)


# ───────────────────────── 各 section 渲染 ─────────────────────────

def section_summary(page, out):
    out.append("## 页面概览")
    pg = page.get("page") or {}
    name = pg.get("name") if isinstance(pg, dict) else None
    out.append(f"- 名称: {name or '(未命名)'}")
    out.append(f"- id: `{page.get('id', '')}`")
    out.append(f"- 是否表单页(isForm): {page.get('isForm', False)} | scene: {page.get('scene', '')}")
    if isinstance(pg, dict) and pg:
        if pg.get("path"):
            out.append(f"- 路由: {pg.get('path')}")
        meta = []
        for k in ("category", "pageCategory", "type", "layout"):
            if pg.get(k):
                meta.append(f"{k}={pg.get(k)}")
        if meta:
            out.append("- 类型: " + ", ".join(meta))
        props = pg.get("pageProps") or []
        if isinstance(props, list) and props:
            keys = ", ".join(p.get("key", "?") for p in props if isinstance(p, dict))
            out.append(f"- 页面入参(pageProps): {keys}")
        ch = pg.get("childrenPageIds") or []
        pr = pg.get("parentPageIds") or []
        if ch or pr:
            out.append(f"- 关联页面: 子页 {len(ch)} 个, 父页 {len(pr)} 个")
    pubs = page.get("publications") or []
    if pubs:
        out.append(f"- 对外发布(publications): {len(pubs)} 项")
        for p in pubs:
            if isinstance(p, dict):
                out.append(f"  - {trunc(p.get('label') or p.get('key') or p, 50)}")
    out.append("")


def section_components(page, comps, out):
    out.append("## 组件清单 (有业务含义的)")
    rows = []
    for cid, c in sorted(comps.items()):
        t = c.get("componentType", "?")
        # 纯布局组件折叠统计
        if t in ("Row", "Col", "FormItem"):
            continue
        cap = comp_caption(cid, comps)
        val = c.get("value")
        valtxt = ""
        if isinstance(val, str) and val.startswith("$."):
            valtxt = " ← " + humanize(val, comps)
        ev = ""
        if c.get("events"):
            ev = " ⚡事件:" + ",".join(c["events"].keys())
        rows.append(f"- `#{cid}` {cap}{valtxt}{ev}")
    out.extend(rows)
    # 布局组件统计
    layout_cnt = {}
    for c in comps.values():
        t = c.get("componentType")
        if t in ("Row", "Col", "FormItem"):
            layout_cnt[t] = layout_cnt.get(t, 0) + 1
    if layout_cnt:
        stat = ", ".join(f"{k}×{v}" for k, v in layout_cnt.items())
        out.append(f"- (布局组件已折叠: {stat})")
    out.append("")


def walk_layout(nodes, comps, out, depth=0):
    indent = "  " * depth
    for node in nodes:
        if not isinstance(node, dict):
            continue
        uuid = node.get("uuid")
        slot = node.get("slotTarget")
        children = node.get("children")
        if uuid:
            line = f"{indent}- {comp_caption(uuid, comps)} `#{uuid}`"
            c = comps.get(uuid, {})
            val = c.get("value")
            if isinstance(val, str) and val.startswith("$."):
                line += "  ←" + humanize(val, comps)
            if c.get("events"):
                line += "  ⚡" + ",".join(c["events"].keys())
            out.append(line)
            if children:
                walk_layout(children, comps, out, depth + 1)
        elif slot:
            out.append(f"{indent}- [槽位 {slot}]")
            if children:
                walk_layout(children, comps, out, depth + 1)
        elif children:
            walk_layout(children, comps, out, depth)


def section_layout(page, comps, out):
    out.append("## 布局结构 (UI 树)")
    layout = page.get("layout") or []
    walk_layout(layout, comps, out, 0)
    out.append("")


def section_context(page, comps, out):
    out.append("## 上下文 / 状态 (context)")
    ctx = page.get("context") or []
    if not ctx:
        out.append("(无)")
        out.append("")
        return
    for item in ctx:
        if not isinstance(item, dict):
            continue
        key = item.get("key", "?")
        cat = item.get("category", "")
        ck = item.get("componentKey", "")
        val = humanize(item.get("value", ""), comps)
        out.append(f"- **{key}** ({cat} {ck}) = {val}")
        frm = item.get("from") or {}
        if isinstance(frm, dict) and frm:
            api = frm.get("apiUrl") or frm.get("url")
            fid = frm.get("flowId")
            bits = []
            if api:
                bits.append(f"接口 {api}")
            if fid:
                bits.append(f"flow {fid}")
            if frm.get("componentId"):
                bits.append("绑定 " + comp_caption(frm["componentId"], comps) + f"#{frm['componentId']}")
            if bits:
                out.append("  - 来源: " + " | ".join(bits))
    out.append("")


def find_slot(children, name):
    for c in children or []:
        if isinstance(c, dict) and c.get("slotTarget") == name:
            return c.get("children") or []
    return None


def collect_tables(nodes, comps, acc):
    for n in nodes or []:
        if not isinstance(n, dict):
            continue
        uuid = n.get("uuid")
        if uuid and comps.get(uuid, {}).get("componentType") == "Table":
            acc.append(n)
        collect_tables(n.get("children"), comps, acc)


def collect_buttons(node, comps, acc):
    if not isinstance(node, dict):
        return
    uuid = node.get("uuid")
    if uuid:
        c = comps.get(uuid, {})
        if c.get("componentType") == "Button":
            acc.append(c.get("value") or c.get("label") or "操作")
    for ch in node.get("children") or []:
        collect_buttons(ch, comps, acc)


def section_tables(page, comps, out):
    tables = []
    collect_tables(page.get("layout") or [], comps, tables)
    if not tables:
        return
    out.append("## 表格列 (Table)")
    for t in tables:
        tid = t.get("uuid")
        tcomp = comps.get(tid, {})
        line = f"- {comp_caption(tid, comps)} `#{tid}`"
        ds = tcomp.get("dataSource")
        if isinstance(ds, str):
            line += f"  数据源: {humanize(ds, comps)}"
        out.append(line)
        cols = find_slot(t.get("children"), "TableColumns") or []
        for col in cols:
            if not isinstance(col, dict):
                continue
            cid = col.get("uuid")
            ccomp = comps.get(cid, {})
            title = ccomp.get("label", "") or ""
            th = find_slot(col.get("children"), "Th") or []
            if th and th[0].get("uuid"):
                thc = comps.get(th[0]["uuid"], {})
                v = thc.get("value")
                if isinstance(v, str) and not v.startswith("$.") and v.strip():
                    title = v
                elif thc.get("label"):
                    title = thc["label"]
            td = find_slot(col.get("children"), "Td") or []
            field = ""
            for tdn in td:
                u = tdn.get("uuid")
                v = comps.get(u, {}).get("value") if u else None
                if isinstance(v, str):
                    m = re.search(r"\$\.current\.item\.(\w+)", v)
                    if m and not field:
                        field = m.group(1)
            btns = []
            for tdn in td:
                collect_buttons(tdn, comps, btns)
            seg = f"    · {title or '(无标题)'}"
            if field:
                seg += f" ← item.{field}"
            if btns:
                seg += "  [操作: " + ", ".join(dict.fromkeys(btns)) + "]"
            out.append(seg)
    out.append("")


def collect_by_type(nodes, comps, typ, acc):
    for n in nodes or []:
        if not isinstance(n, dict):
            continue
        u = n.get("uuid")
        if u and comps.get(u, {}).get("componentType") == typ:
            acc.append(n)
        collect_by_type(n.get("children"), comps, typ, acc)


def literal_text(uuid, comps):
    c = comps.get(uuid, {})
    v = c.get("value")
    if isinstance(v, str) and not v.startswith("$.") and v.strip():
        return v
    return c.get("label") or ""


def first_bound_field(nodes, comps):
    for n in nodes or []:
        if not isinstance(n, dict):
            continue
        u = n.get("uuid")
        if u:
            v = comps.get(u, {}).get("value")
            if isinstance(v, str) and v.startswith("$."):
                m = re.search(r"dataSource\.(\w+)", v)
                return m.group(1) if m else humanize(v, comps)
        r = first_bound_field(n.get("children"), comps)
        if r:
            return r
    return ""


def section_details(page, comps, out):
    details = []
    collect_by_type(page.get("layout") or [], comps, "Detail", details)
    if not details:
        return
    out.append("## 详情字段 (Detail)")
    for det in details:
        did = det.get("uuid")
        dc = comps.get(did, {})
        line = f"- {comp_caption(did, comps)} `#{did}`"
        ds = dc.get("dataSource")
        if isinstance(ds, str):
            line += f"  数据源: {humanize(ds, comps)}"
        out.append(line)
        items = find_slot(det.get("children"), "DetailItems") or []
        for it in items:
            if not isinstance(it, dict):
                continue
            lbl = ""
            lblslot = find_slot(it.get("children"), "DetailItemLabel") or []
            if lblslot and lblslot[0].get("uuid"):
                lbl = literal_text(lblslot[0]["uuid"], comps)
            ctrl = find_slot(it.get("children"), "DetailItemControl") or []
            field = first_bound_field(ctrl, comps)
            seg = f"    · {lbl or '(无标签)'}"
            if field:
                seg += f" ← {field}"
            out.append(seg)
    out.append("")


def section_subscriptions(page, flow_index, out):
    subs = page.get("subscriptions") or []
    if not subs:
        return
    out.append("## 订阅 (跨页事件入口)")
    for s in subs:
        if not isinstance(s, dict):
            continue
        label = s.get("label") or s.get("key", "")
        src = s.get("subPageName") or s.get("subPageId", "")
        fid = s.get("flowId")
        mark = "✓" if fid in flow_index else "✗未找到文件(可能在它处)"
        out.append(f"- 收到「{label}」(来自 {src}) → `{fid}` {mark}")
    out.append("")


def section_events(page, comps, flow_index, out):
    out.append("## 事件入口 (组件 → 事件 → 流程)")
    found = False
    for cid, c in sorted(comps.items()):
        events = c.get("events")
        if not events:
            continue
        found = True
        out.append(f"- {comp_caption(cid, comps)} `#{cid}`")
        for ev, handlers in events.items():
            evcn = EVENT_CN.get(ev, ev)
            for h in handlers or []:
                fid = h.get("flowId") if isinstance(h, dict) else None
                mark = "✓" if fid in flow_index else "✗未找到文件"
                out.append(f"  - 【{evcn}】→ `{fid}` {mark}")
    if not found:
        out.append("(无组件绑定事件)")
    out.append("")


# ───────────────────────── flow 渲染 ─────────────────────────

def render_flow_node(node, comps, out, depth):
    indent = "  " * depth
    if not isinstance(node, dict):
        return
    data = node.get("data") or {}
    ntype = data.get("type") or node.get("shape") or "?"
    nid = node.get("id", "")
    params = data.get("params")
    cn = NODE_TYPE_CN.get(ntype, ntype)
    head = f"{indent}- [{cn}] `{nid}`"

    if ntype == "if":
        expr = humanize((params or {}).get("expression", ""), comps)
        out.append(f"{head}  条件: {expr}")
        sub = (params or {}).get("subFlow") or {}
        yes = sub.get("yes") or []
        no = sub.get("no") or []
        if yes:
            out.append(f"{indent}  · 成立(yes):")
            for n in yes:
                render_flow_node(n, comps, out, depth + 2)
        if no:
            out.append(f"{indent}  · 不成立(no):")
            for n in no:
                render_flow_node(n, comps, out, depth + 2)
        return

    if ntype == "switch" and isinstance(params, list):
        out.append(head)
        for i, branch in enumerate(params):
            if not isinstance(branch, dict):
                continue
            if branch.get("isDefault"):
                label = "default(默认)"
            else:
                label = humanize(branch.get("expression") or f"分支{i}", comps)
            out.append(f"{indent}  · case: {label}")
            for n in branch.get("subFlow") or []:
                render_flow_node(n, comps, out, depth + 2)
        return

    if ntype == "concurrency" and isinstance(params, list):
        out.append(head)
        for i, branch in enumerate(params):
            out.append(f"{indent}  · 并发分支 {i + 1}:")
            for n in (branch or {}).get("subFlow") or []:
                render_flow_node(n, comps, out, depth + 2)
        return

    p = params or {}
    if ntype == "callApi":
        url = p.get("url") or (p.get("dataSource") or {}).get("url") or ""
        out.append(f"{head}  → {url}")
        for dp in p.get("dataParams") or []:
            name = dp.get("mainField") or dp.get("name")
            val = humanize(dp.get("value", ""), comps)
            if not name and (val is None or str(val).strip() == ""):
                continue
            desc = dp.get("desc", "")
            out.append(f"{indent}    · {name}({desc}) = {val}")
    elif ntype == "callLogic":
        if p.get("isBatch") and p.get("batchParams"):
            out.append(f"{head}  (批量)")
            for b in p.get("batchParams") or []:
                out.append(f"{indent}    → {humanize(b.get('logic',''), comps)}")
                for dp in b.get("dataParams") or []:
                    out.append(f"{indent}      · {dp.get('name') or dp.get('key')} = {humanize(dp.get('value',''), comps)}")
        else:
            out.append(f"{head}  → {humanize(p.get('logic', ''), comps)}")
            for dp in p.get("dataParams") or []:
                out.append(f"{indent}    · {dp.get('name') or dp.get('key')} = {humanize(dp.get('value',''), comps)}")
    elif ntype == "assignment":
        out.append(head)
        for dp in p.get("dataParams") or []:
            out.append(f"{indent}    · {dp.get('key') or dp.get('name')}({dp.get('desc','')}) = {humanize(dp.get('value',''), comps)}")
    elif ntype in ("popMsg", "popNotice", "popExceptionMsg", "popWiki"):
        out.append(f"{head}  「{trunc(p.get('content',''),40)}」 ({p.get('type','')})")
    elif ntype == "popModal":
        out.append(f"{head}  标题:{trunc(p.get('title') or p.get('content',''),30)} pageId={p.get('pageId','')}")
    elif ntype == "pub":
        desc = p.get("description") or p.get("label") or p.get("key", "")
        out.append(f"{head}  发布: {desc} pageId={p.get('pageId','')}")
        for dp in p.get("dataParams") or []:
            if dp.get("key") or dp.get("name"):
                out.append(f"{indent}    · {dp.get('key') or dp.get('name')} = {humanize(dp.get('value',''), comps)}")
    elif ntype == "subFlows":
        fid = p.get("flowId")
        if isinstance(fid, dict):
            fid = fid.get("flowId")
        out.append(f"{head}  ↳ 调用子流程 `{fid}`")
        for dp in p.get("dataParams") or []:
            if dp.get("key") or dp.get("name"):
                out.append(f"{indent}    · {dp.get('key') or dp.get('name')} = {humanize(dp.get('value',''), comps)}")
    elif ntype == "subPage":
        out.append(f"{head}  pageId={p.get('pageId','')} url={p.get('url','')} target={p.get('target','')}")
        for dp in p.get("dataParams") or []:
            if dp.get("key") or dp.get("name"):
                out.append(f"{indent}    · {dp.get('key') or dp.get('name')} = {humanize(dp.get('value',''), comps)}")
    elif ntype == "goto":
        out.append(f"{head}  ↻ 跳回节点 `{p.get('targetNodeId','')}` (循环, 间隔 {p.get('duration',0)}ms)")
    elif ntype == "wait":
        out.append(f"{head}  等待 {p.get('waitingTime',0)}ms")
    elif ntype == "redirect":
        out.append(f"{head}  → {p.get('url') or p.get('path','')} target={p.get('target','')}")
    elif ntype in ("download", "preview"):
        out.append(f"{head}  {p.get('fileName','')} {humanize(p.get('url',''), comps)}")
    elif ntype == "copyToClipboard":
        out.append(f"{head}  内容={trunc(humanize(p.get('content',''), comps),40)}")
    elif ntype in ("setValue",):
        tgt = p.get("componentId") or p.get("target")
        cap = comp_caption(tgt, comps) if tgt else ""
        out.append(f"{head}  {cap}#{tgt} = {humanize(p.get('value',''), comps)}")
    elif ntype in ("stop", "reset"):
        out.append(head)
    else:
        extra = ""
        if isinstance(p, dict) and p:
            keybits = []
            for k in ("content", "url", "logic", "pageId", "flowId", "targetNodeId",
                      "label", "key", "value", "expression", "waitingTime", "path"):
                if k in p:
                    keybits.append(f"{k}={trunc(humanize(p[k], comps),40)}")
            extra = "  " + " ".join(keybits) if keybits else ""
        out.append(f"{head}{extra}")


def topo_order_cells(cells):
    """图格式(X6/AntV)flow: 按 edge(source→target) 拓扑排序还原执行顺序, 过滤 start/end/edge。"""
    from collections import deque

    node_by_id = {c["id"]: c for c in cells
                  if isinstance(c, dict) and c.get("shape") != "edge" and c.get("id")}
    adj, indeg, ids = {}, {}, set(node_by_id)
    for c in cells:
        if isinstance(c, dict) and c.get("shape") == "edge":
            s = (c.get("source") or {}).get("cell")
            t = (c.get("target") or {}).get("cell")
            if not s or not t:
                continue
            adj.setdefault(s, []).append(t)
            indeg[t] = indeg.get(t, 0) + 1
            ids.add(s)
            ids.add(t)
    for i in ids:
        indeg.setdefault(i, 0)
    q = deque(sorted(i for i in ids if indeg[i] == 0))
    order, seen = [], set()
    while q:
        n = q.popleft()
        if n in seen:
            continue
        seen.add(n)
        order.append(n)
        for m in adj.get(n, []):
            indeg[m] -= 1
            if indeg[m] == 0:
                q.append(m)
    for i in ids:  # 环或断链兜底
        if i not in seen:
            order.append(i)
    result = []
    for i in order:
        c = node_by_id.get(i)
        if not c:
            continue
        t = (c.get("data") or {}).get("type")
        if t in (None, "start", "end"):
            continue
        result.append(c)
    return result


def get_flow_nodes_ordered(flow):
    """统一取出 flow 的执行节点列表, 兼容 template 与图(cells/real)两种格式。"""
    if isinstance(flow, list):
        return flow
    if not isinstance(flow, dict):
        return []
    if flow.get("template"):
        return flow["template"]
    cells = (flow.get("schema") or {}).get("cells") if isinstance(flow.get("schema"), dict) else None
    if cells is None:
        cells = flow.get("cells")
    if cells:
        return topo_order_cells(cells)
    return []


def render_flow(fid, flow, comps, out, heading="###"):
    out.append(f"{heading} 流程 `{fid}`")
    nodes = get_flow_nodes_ordered(flow)
    if not nodes:
        out.append("(空流程)")
        out.append("")
        return
    for node in nodes:
        render_flow_node(node, comps, out, 0)
    out.append("")


def section_flows(page_dir, comps, flow_index, out, only=None):
    out.append("## 流程详情 (flow)")
    if not flow_index:
        out.append("(同目录未发现 flow_*.json)")
        out.append("")
        return
    for fid in sorted(flow_index):
        if only and fid != only:
            continue
        try:
            flow = load_json(flow_index[fid])
        except Exception as e:  # noqa: BLE001
            out.append(f"### 流程 `{fid}` 读取失败: {e}")
            continue
        render_flow(fid, flow, comps, out)


def iter_flow_nodes(flow):
    """递归产出 flow 内所有节点(含 if/switch/concurrency 分支内的), 兼容 template 与图格式。"""
    tmpl = get_flow_nodes_ordered(flow)

    def rec(nodes):
        for n in nodes or []:
            if not isinstance(n, dict):
                continue
            yield n
            data = n.get("data") or {}
            t = data.get("type")
            params = data.get("params")
            if t == "if" and isinstance(params, dict):
                sub = params.get("subFlow") or {}
                yield from rec(sub.get("yes"))
                yield from rec(sub.get("no"))
            elif t in ("switch", "concurrency") and isinstance(params, list):
                for b in params:
                    yield from rec((b or {}).get("subFlow"))

    yield from rec(tmpl)


def collect_subpage_refs(page, flow_index):
    """收集本页引用的其它页面 id → 引用原因。来源: subscriptions + 各 flow 的 subPage 节点。"""
    refs = {}
    for s in page.get("subscriptions") or []:
        if isinstance(s, dict) and s.get("subPageId"):
            refs.setdefault(s["subPageId"], f"订阅「{s.get('label', '')}」")
    for fp in flow_index.values():
        try:
            flow = load_json(fp)
        except Exception:  # noqa: BLE001
            continue
        for n in iter_flow_nodes(flow):
            data = n.get("data") or {}
            if data.get("type") == "subPage":
                pid = (data.get("params") or {}).get("pageId")
                if pid:
                    refs.setdefault(pid, "由 flow 打开")
    return refs


def render_page_condensed(page, comps, flow_index, out):
    """精简渲染一个(子)页面: 路由 + 入口事件 + 流程详情。"""
    pg = page.get("page") or {}
    bits = []
    if pg.get("path"):
        bits.append("路由 " + pg["path"])
    if pg.get("type"):
        bits.append(str(pg["type"]))
    if bits:
        out.append("  " + ", ".join(bits))
    evs = []
    for cid, c in comps.items():
        for ev, hs in (c.get("events") or {}).items():
            for h in hs or []:
                fid = h.get("flowId") if isinstance(h, dict) else None
                evs.append((comp_caption(cid, comps), EVENT_CN.get(ev, ev), fid))
    if evs:
        out.append("  入口:")
        for cap, ev, fid in evs:
            out.append(f"    - {cap}【{ev}】→ `{fid}`")
    if flow_index:
        for fid in sorted(flow_index):
            try:
                flow = load_json(flow_index[fid])
            except Exception as e:  # noqa: BLE001
                out.append(f"  ##### 流程 `{fid}` 读取失败: {e}")
                continue
            render_flow(fid, flow, comps, out, heading="#####")


def section_expand(root_page, page_dir, root_flow_index, depth, out):
    """按层展开本页引用的子页面(同级 page_<id>/ 目录), 带环检测。"""
    base_dir = os.path.dirname(os.path.abspath(page_dir))
    visited = set()
    rid = root_page.get("id")
    if rid:
        visited.add(rid)
    current = collect_subpage_refs(root_page, root_flow_index)
    current = {k: v for k, v in current.items() if k not in visited}
    if not current:
        return
    out.append(f"## 子页面展开 (深度 {depth})")
    level = 1
    while current and level <= depth:
        out.append(f"\n— 第 {level} 层 —")
        next_level = {}
        for pid, reason in current.items():
            if pid in visited:
                continue
            visited.add(pid)
            tdir = os.path.join(base_dir, pid)
            pj = os.path.join(tdir, "page.json")
            if not os.path.exists(pj):
                out.append(f"#### ↳ `{pid}` ({reason}) — 未找到页面目录")
                continue
            try:
                tpage = load_json(pj)
            except Exception as e:  # noqa: BLE001
                out.append(f"#### ↳ `{pid}` ({reason}) — 读取失败: {e}")
                continue
            tcomps = tpage.get("components") or {}
            tfidx = build_flow_index(tdir)
            name = (tpage.get("page") or {}).get("name") or pid
            out.append(f"#### ↳ {name} `{pid}`  ({reason})")
            render_page_condensed(tpage, tcomps, tfidx, out)
            for k, v in collect_subpage_refs(tpage, tfidx).items():
                if k not in visited and k not in next_level:
                    next_level[k] = f"经 {name} {v}"
        current = next_level
        level += 1
    if current:
        out.append(f"\n(还有 {len(current)} 个更深层子页面未展开, 可增大 --depth)")
    out.append("")


def build_flow_index(page_dir):
    idx = {}
    for fn in os.listdir(page_dir):
        if fn.startswith("flow_") and fn.endswith(".json"):
            idx[fn[:-5]] = os.path.join(page_dir, fn)
    return idx


def main():
    ap = argparse.ArgumentParser(description="YQN 前端页面流可读化报告")
    ap.add_argument("target", help="page.json 路径或 page 目录")
    ap.add_argument("--flow", help="只渲染指定 flowId")
    ap.add_argument("--section", help="只输出某部分: summary|components|tables|details|layout|context|events|subscriptions|flows")
    ap.add_argument("--no-layout", action="store_true", help="跳过布局树")
    ap.add_argument("--depth", type=int, default=0,
                    help="跨子页递归展开层数: subPage/订阅引用的同级页面(默认0不展开)")
    args = ap.parse_args()

    pj, page_dir = resolve_paths(args.target)
    if not os.path.exists(pj):
        print(f"找不到 page.json: {pj}", file=sys.stderr)
        sys.exit(1)

    page = load_json(pj)
    comps = page.get("components") or {}
    flow_index = build_flow_index(page_dir)

    out = []
    sec = args.section
    if args.flow and not sec:
        sec = "flows"
    if not sec or sec == "summary":
        section_summary(page, out)
    if not sec or sec == "components":
        section_components(page, comps, out)
    if not sec or sec == "tables":
        section_tables(page, comps, out)
    if not sec or sec == "details":
        section_details(page, comps, out)
    if (not sec and not args.no_layout) or sec == "layout":
        section_layout(page, comps, out)
    if not sec or sec == "context":
        section_context(page, comps, out)
    if not sec or sec == "events":
        section_events(page, comps, flow_index, out)
    if not sec or sec == "subscriptions":
        section_subscriptions(page, flow_index, out)
    if not sec or sec == "flows" or args.flow:
        section_flows(page_dir, comps, flow_index, out, only=args.flow)
    if (not sec or sec == "expand") and args.depth > 0:
        section_expand(page, page_dir, flow_index, args.depth, out)

    print("\n".join(out))


if __name__ == "__main__":
    main()
