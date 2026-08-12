#!/usr/bin/env python
"""Diff visible/interactive parity snapshots without requiring DOM-tree parity."""

from __future__ import annotations

import argparse
import json
import math
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

DEFAULT_STYLE_KEYS = [
    "display",
    "position",
    "box-sizing",
    "flex-direction",
    "flex-wrap",
    "justify-content",
    "align-items",
    "gap",
    "row-gap",
    "column-gap",
    "grid-template-columns",
    "grid-template-rows",
    "width",
    "height",
    "min-width",
    "min-height",
    "max-width",
    "max-height",
    "margin-top",
    "margin-right",
    "margin-bottom",
    "margin-left",
    "padding-top",
    "padding-right",
    "padding-bottom",
    "padding-left",
    "border-top-width",
    "border-right-width",
    "border-bottom-width",
    "border-left-width",
    "border-top-style",
    "border-right-style",
    "border-bottom-style",
    "border-left-style",
    "border-top-color",
    "border-right-color",
    "border-bottom-color",
    "border-left-color",
    "border-style",
    "border-color",
    "border-radius",
    "outline-width",
    "outline-style",
    "outline-color",
    "outline-offset",
    "font-family",
    "font-size",
    "font-weight",
    "line-height",
    "letter-spacing",
    "text-align",
    "white-space",
    "color",
    "background-color",
    "background-image",
    "background-size",
    "background-position",
    "background-repeat",
    "background-clip",
    "background-origin",
    "background-blend-mode",
    "mask-image",
    "-webkit-mask-image",
    "box-shadow",
    "text-shadow",
    "opacity",
    "filter",
    "backdrop-filter",
    "-webkit-backdrop-filter",
    "mix-blend-mode",
    "object-fit",
    "object-position",
    "fill",
    "stroke",
    "stroke-width",
    "overflow",
    "overflow-x",
    "overflow-y",
    "overscroll-behavior",
    "scroll-behavior",
    "scrollbar-color",
    "scrollbar-width",
    "scrollbar-gutter",
    "z-index",
    "transform",
    "visibility",
    "cursor",
]

VISIBLE_ATTR_KEYS = [
    "role",
    "aria-label",
    "aria-expanded",
    "aria-selected",
    "aria-disabled",
    "title",
    "type",
    "placeholder",
    "value",
    "disabled",
    "readonly",
    "checked",
    "selected",
    "alt",
]

CONTROL_TAGS = {"button", "input", "select", "textarea", "a", "option", "label", "summary"}
MEDIA_TAGS = {"img", "svg", "canvas", "video", "audio"}
LAYOUT_KEYS = ("x", "y", "width", "height")
DATA_TEXT_PATTERN = re.compile(
    r"(^[\d\s,.:/%¥￥$€£+()\-]+$)"
    r"|(\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b)"
    r"|(\b[A-Z]{1,8}[-_]?\d{3,}\b)"
    r"|(\b\d{6,}\b)"
    r"|(@)"
    r"|(https?://)"
)


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def compact(value: Any, limit: int = 160) -> str:
    text = " ".join(str(value or "").split())
    if len(text) > limit:
        return text[: limit - 1] + "..."
    return text


def normalize_text(value: Any) -> str:
    return compact(value, 1000).lower()


def stable_url(value: Any) -> str:
    text = compact(value, 2000)
    if not text:
        return ""
    return text.split("?", 1)[0].split("#", 1)[0]


def numeric_px(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if text.endswith("px"):
        text = text[:-2]
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def values_equal(proto: Any, local: Any, tolerance: float) -> bool:
    if proto == local:
        return True
    proto_num = numeric_px(proto)
    local_num = numeric_px(local)
    if proto_num is not None and local_num is not None:
        return abs(proto_num - local_num) <= tolerance
    return normalize_text(proto) == normalize_text(local)


def walk(node: Dict[str, Any], nodes: List[Dict[str, Any]]) -> None:
    nodes.append(node)
    for child in node.get("children", []) or []:
        walk(child, nodes)


def bbox(node: Dict[str, Any]) -> Dict[str, float]:
    raw = node.get("bbox") or {}
    return {key: float(raw.get(key) or 0) for key in LAYOUT_KEYS}


def area(node: Dict[str, Any]) -> float:
    box = bbox(node)
    return max(0.0, box["width"]) * max(0.0, box["height"])


def style(node: Dict[str, Any], key: str) -> str:
    return str((node.get("styles") or {}).get(key, ""))


def attr(node: Dict[str, Any], key: str) -> str:
    return str((node.get("attrs") or {}).get(key, ""))


def semantic_text(node: Dict[str, Any]) -> str:
    attrs = node.get("attrs") or {}
    raw_parts = [
        node.get("leafText") or "",
        node.get("text") or "",
        attrs.get("aria-label") or "",
        attrs.get("placeholder") or "",
        attrs.get("title") or "",
        attrs.get("alt") or "",
        attrs.get("value") or "",
    ]
    parts = []
    seen = set()
    for part in raw_parts:
        text = compact(part)
        key = normalize_text(text)
        if text and key not in seen:
            seen.add(key)
            parts.append(text)
    return compact(" ".join(str(part) for part in parts if part), 240)


def is_hidden(node: Dict[str, Any]) -> bool:
    return (
        style(node, "display") == "none"
        or style(node, "visibility") == "hidden"
        or style(node, "opacity") == "0"
        or area(node) <= 1
    )


def has_visual_box(node: Dict[str, Any]) -> bool:
    styles = node.get("styles") or {}
    border_widths = [numeric_px(styles.get(name)) or 0 for name in [
        "border-top-width", "border-right-width", "border-bottom-width", "border-left-width"
    ]]
    outline_width = numeric_px(styles.get("outline-width")) or 0
    background = styles.get("background-color", "")
    background_image = styles.get("background-image", "")
    shadow = styles.get("box-shadow", "")
    return any(width > 0 for width in border_widths) or outline_width > 0 or (
        background and background not in {"rgba(0, 0, 0, 0)", "transparent"}
    ) or (background_image and background_image != "none") or (shadow and shadow != "none")


def asset_info(node: Dict[str, Any]) -> Dict[str, Any]:
    return node.get("asset") or {}


def asset_kind(node: Dict[str, Any]) -> str:
    return str(asset_info(node).get("kind") or "")


def is_asset_node(node: Dict[str, Any]) -> bool:
    return bool(asset_kind(node))


def likely_backend_asset(node: Dict[str, Any]) -> bool:
    info = asset_info(node)
    raw = " ".join(str(info.get(key) or "") for key in ["src", "currentSrc", "srcset", "backgroundImage", "maskImage"])
    text = raw.lower()
    dynamic_tokens = ["/api/", "/download", "/upload", "/file/", "/files/", "/attachment", "/attachments", "/oss/", "blob:"]
    return any(token in text for token in dynamic_tokens)


def node_kind(node: Dict[str, Any]) -> str:
    tag = str(node.get("tag") or "")
    role = attr(node, "role")
    if node.get("path") == "/":
        return "root"
    if role:
        return f"role:{role}"
    if is_asset_node(node):
        return f"asset:{asset_kind(node)}"
    if tag in CONTROL_TAGS or tag in MEDIA_TAGS:
        return tag
    if semantic_text(node):
        return "text"
    if node.get("portal"):
        return "portal"
    scroll = node.get("scroll") or {}
    if scroll.get("hasHorizontalOverflow") or scroll.get("hasVerticalOverflow") or scroll.get("hasHorizontalScrollbar") or scroll.get("hasVerticalScrollbar"):
        return "scroll"
    if has_visual_box(node):
        return "box"
    return "other"


def likely_backend_data_text(proto: Dict[str, Any], local: Dict[str, Any]) -> bool:
    # High-confidence data values only. Static UI copy, labels, placeholders, and assets are not ignored.
    if is_asset_node(proto) or is_asset_node(local):
        return False
    if node_kind(proto) in CONTROL_TAGS or node_kind(local) in CONTROL_TAGS:
        return False
    if attr(proto, "placeholder") or attr(local, "placeholder") or attr(proto, "aria-label") or attr(local, "aria-label"):
        return False
    left = compact(semantic_text(proto), 240)
    right = compact(semantic_text(local), 240)
    if not left or not right:
        return False
    return bool(DATA_TEXT_PATTERN.search(left) or DATA_TEXT_PATTERN.search(right))


def likely_backend_data_node(node: Dict[str, Any]) -> bool:
    if is_asset_node(node):
        return False
    kind = node_kind(node)
    if kind in CONTROL_TAGS or kind.startswith("role:"):
        return False
    text = compact(semantic_text(node), 240)
    return bool(text and DATA_TEXT_PATTERN.search(text))


def is_visual_node(node: Dict[str, Any]) -> bool:
    if node.get("path") == "/":
        return True
    if is_hidden(node):
        return False
    kind = node_kind(node)
    if kind != "other":
        return True
    # Leaf nodes with measurable area can be visually meaningful even without text.
    return not node.get("children") and area(node) >= 16


def visual_nodes(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    nodes: List[Dict[str, Any]] = []
    walk(snapshot["root"], nodes)
    result = [node for node in nodes if is_visual_node(node)]
    # Avoid comparing every anonymous wrapper; keep only visible boxes, text, controls, media, portals, and root.
    return result


def text_similarity(left: str, right: str) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return SequenceMatcher(a=normalize_text(left), b=normalize_text(right)).ratio()


def center_distance(left: Dict[str, Any], right: Dict[str, Any]) -> float:
    lb = bbox(left)
    rb = bbox(right)
    lx = lb["x"] + lb["width"] / 2
    ly = lb["y"] + lb["height"] / 2
    rx = rb["x"] + rb["width"] / 2
    ry = rb["y"] + rb["height"] / 2
    return math.hypot(lx - rx, ly - ry)


def size_delta(left: Dict[str, Any], right: Dict[str, Any]) -> float:
    lb = bbox(left)
    rb = bbox(right)
    return abs(lb["width"] - rb["width"]) + abs(lb["height"] - rb["height"])


def match_score(proto: Dict[str, Any], local: Dict[str, Any]) -> float:
    proto_kind = node_kind(proto)
    local_kind = node_kind(local)
    if proto_kind == "root" or local_kind == "root":
        return 10000.0 if proto_kind == local_kind else -10000.0

    proto_text = semantic_text(proto)
    local_text = semantic_text(local)
    score = 0.0
    if proto_kind == local_kind:
        score += 30
    elif proto_kind.split(":", 1)[0] == local_kind.split(":", 1)[0]:
        score += 15

    if proto_text or local_text:
        score += 70 * text_similarity(proto_text, local_text)
    else:
        score += 10

    distance = center_distance(proto, local)
    score += max(0.0, 35 - distance / 8)
    score += max(0.0, 20 - size_delta(proto, local) / 6)

    if attr(proto, "placeholder") and attr(proto, "placeholder") == attr(local, "placeholder"):
        score += 20
    if attr(proto, "aria-label") and attr(proto, "aria-label") == attr(local, "aria-label"):
        score += 20
    return score


def match_nodes(proto_nodes: List[Dict[str, Any]], local_nodes: List[Dict[str, Any]]) -> Tuple[List[Tuple[Dict[str, Any], Dict[str, Any], float]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    candidates: List[Tuple[float, int, int]] = []
    for proto_index, proto_node in enumerate(proto_nodes):
        for local_index, local_node in enumerate(local_nodes):
            score = match_score(proto_node, local_node)
            threshold = 28 if (semantic_text(proto_node) or semantic_text(local_node)) else 35
            if score >= threshold:
                candidates.append((score, proto_index, local_index))

    candidates.sort(reverse=True, key=lambda item: item[0])
    matched_proto = set()
    matched_local = set()
    matches: List[Tuple[Dict[str, Any], Dict[str, Any], float]] = []
    for score, proto_index, local_index in candidates:
        if proto_index in matched_proto or local_index in matched_local:
            continue
        matched_proto.add(proto_index)
        matched_local.add(local_index)
        matches.append((proto_nodes[proto_index], local_nodes[local_index], score))

    missing = [node for index, node in enumerate(proto_nodes) if index not in matched_proto]
    extra = [node for index, node in enumerate(local_nodes) if index not in matched_local]
    return matches, missing, extra


def describe_node(node: Dict[str, Any]) -> Dict[str, Any]:
    described = {
        "path": node.get("path"),
        "kind": node_kind(node),
        "tag": node.get("tag"),
        "text": compact(semantic_text(node)),
        "bbox": node.get("bbox"),
        "attrs": {key: attr(node, key) for key in VISIBLE_ATTR_KEYS if attr(node, key)},
    }
    if is_asset_node(node):
        info = asset_info(node)
        described["asset"] = {
            key: compact(info.get(key))
            for key in [
                "kind", "src", "currentSrc", "srcset", "href", "backgroundImage", "maskImage",
                "svgSignature", "iconFontFamily", "beforeContent", "afterContent",
                "naturalWidth", "naturalHeight", "alphaAverage", "alphaTransparentRatio",
                "alphaSemiTransparentRatio", "pixelSampleHash", "alphaSampleError",
            ]
            if info.get(key) not in ("", None)
        }
    return described


def compare_attrs(proto: Dict[str, Any], local: Dict[str, Any]) -> List[Dict[str, Any]]:
    differences = []
    for key in VISIBLE_ATTR_KEYS:
        proto_value = attr(proto, key)
        local_value = attr(local, key)
        if proto_value != local_value:
            differences.append({"attr": key, "prototype": proto_value, "local": local_value})
    return differences


def compare_layout(proto: Dict[str, Any], local: Dict[str, Any], tolerance: float) -> List[Dict[str, Any]]:
    differences = []
    proto_box = bbox(proto)
    local_box = bbox(local)
    for key in LAYOUT_KEYS:
        if abs(proto_box[key] - local_box[key]) > tolerance:
            differences.append({"field": key, "prototype": proto_box[key], "local": local_box[key]})
    return differences


def compare_styles(proto: Dict[str, Any], local: Dict[str, Any], style_keys: Iterable[str], tolerance: float) -> List[Dict[str, Any]]:
    differences = []
    proto_styles = proto.get("styles", {}) or {}
    local_styles = local.get("styles", {}) or {}
    for key in style_keys:
        proto_value = proto_styles.get(key, "")
        local_value = local_styles.get(key, "")
        if not values_equal(proto_value, local_value, tolerance):
            differences.append({"property": key, "prototype": compact(proto_value), "local": compact(local_value)})
    return differences


def compare_assets(proto: Dict[str, Any], local: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    if not (is_asset_node(proto) or is_asset_node(local)):
        return [], []

    proto_info = asset_info(proto)
    local_info = asset_info(local)
    ignored: List[Dict[str, Any]] = []
    differences: List[Dict[str, Any]] = []

    if likely_backend_asset(proto) and likely_backend_asset(local):
        ignored.append({
            "reason": "backend-data-asset-url",
            "prototype": describe_node(proto),
            "local": describe_node(local),
        })
        return [], ignored

    keys = [
        "kind",
        "src",
        "currentSrc",
        "srcset",
        "href",
        "backgroundImage",
        "maskImage",
        "svgSignature",
        "iconFontFamily",
        "beforeContent",
        "afterContent",
        "naturalWidth",
        "naturalHeight",
        "alphaAverage",
        "alphaTransparentRatio",
        "alphaSemiTransparentRatio",
        "pixelSampleHash",
        "alphaSampleError",
    ]
    for key in keys:
        proto_value = proto_info.get(key, "")
        local_value = local_info.get(key, "")
        if key in {"src", "currentSrc", "backgroundImage", "maskImage", "href"}:
            proto_value = stable_url(proto_value)
            local_value = stable_url(local_value)
        if key in {"alphaAverage", "alphaTransparentRatio", "alphaSemiTransparentRatio"}:
            try:
                if abs(float(proto_value) - float(local_value)) <= 0.01:
                    continue
            except (TypeError, ValueError):
                pass
        if proto_value != local_value:
            differences.append({"field": key, "prototype": compact(proto_value), "local": compact(local_value)})
    return differences, ignored


def scroll_relevant(node: Dict[str, Any]) -> bool:
    scroll = node.get("scroll") or {}
    styles = node.get("styles") or {}
    return bool(
        scroll.get("hasHorizontalOverflow")
        or scroll.get("hasVerticalOverflow")
        or scroll.get("hasHorizontalScrollbar")
        or scroll.get("hasVerticalScrollbar")
        or styles.get("overflow") not in {"", "visible", "clip"}
        or styles.get("overflow-x") not in {"", "visible", "clip"}
        or styles.get("overflow-y") not in {"", "visible", "clip"}
    )


def compare_scroll(proto: Dict[str, Any], local: Dict[str, Any], tolerance: float, style_tolerance: float) -> List[Dict[str, Any]]:
    if not (scroll_relevant(proto) or scroll_relevant(local)):
        return []

    differences = []
    proto_scroll = proto.get("scroll") or {}
    local_scroll = local.get("scroll") or {}
    bool_keys = [
        "hasHorizontalOverflow",
        "hasVerticalOverflow",
        "hasHorizontalScrollbar",
        "hasVerticalScrollbar",
    ]
    numeric_keys = [
        "scrollWidth",
        "scrollHeight",
        "clientWidth",
        "clientHeight",
        "offsetWidth",
        "offsetHeight",
        "horizontalScrollbarSize",
        "verticalScrollbarSize",
    ]

    for key in bool_keys:
        if bool(proto_scroll.get(key)) != bool(local_scroll.get(key)):
            differences.append({"field": key, "prototype": proto_scroll.get(key), "local": local_scroll.get(key)})

    for key in numeric_keys:
        proto_value = proto_scroll.get(key)
        local_value = local_scroll.get(key)
        try:
            if abs(float(proto_value) - float(local_value)) > tolerance:
                differences.append({"field": key, "prototype": proto_value, "local": local_value})
        except (TypeError, ValueError):
            if proto_value != local_value:
                differences.append({"field": key, "prototype": proto_value, "local": local_value})

    pseudo_keys = ["scrollbar", "scrollbarThumb", "scrollbarTrack"]
    style_keys = ["display", "width", "height", "background-color", "opacity", "border-radius", "border-color", "border-width", "box-shadow", "text-shadow", "filter"]
    proto_pseudo = proto.get("pseudoStyles") or {}
    local_pseudo = local.get("pseudoStyles") or {}
    for pseudo_key in pseudo_keys:
        proto_styles = proto_pseudo.get(pseudo_key) or {}
        local_styles = local_pseudo.get(pseudo_key) or {}
        for style_key in style_keys:
            proto_value = proto_styles.get(style_key, "")
            local_value = local_styles.get(style_key, "")
            if not values_equal(proto_value, local_value, style_tolerance):
                differences.append({
                    "field": f"{pseudo_key}.{style_key}",
                    "prototype": compact(proto_value),
                    "local": compact(local_value),
                })

    return differences


def compare_snapshots(
    prototype: Dict[str, Any],
    local: Dict[str, Any],
    style_keys: Iterable[str],
    layout_tolerance: float,
    style_tolerance: float,
) -> Dict[str, Any]:
    proto_nodes = visual_nodes(prototype)
    local_nodes = visual_nodes(local)
    matches, missing, extra = match_nodes(proto_nodes, local_nodes)
    ignored_data_items = []
    filtered_missing = []
    for node in missing:
        if likely_backend_data_node(node) or likely_backend_asset(node):
            ignored_data_items.append({"side": "prototype", "reason": "backend-data-item", "node": describe_node(node)})
        else:
            filtered_missing.append(node)
    filtered_extra = []
    for node in extra:
        if likely_backend_data_node(node) or likely_backend_asset(node):
            ignored_data_items.append({"side": "local", "reason": "backend-data-item", "node": describe_node(node)})
        else:
            filtered_extra.append(node)
    missing = filtered_missing
    extra = filtered_extra

    diff: Dict[str, Any] = {
        "summary": {
            "prototypeVisualItems": len(proto_nodes),
            "localVisualItems": len(local_nodes),
            "missingVisualItems": len(missing),
            "extraVisualItems": len(extra),
            "elementTypeMismatches": 0,
            "visibleAttributeMismatches": 0,
            "textMismatches": 0,
            "assetMismatches": 0,
            "layoutMismatches": 0,
            "styleMismatches": 0,
            "scrollMismatches": 0,
            "ignoredBackendDataDifferences": len(ignored_data_items),
        },
        "matchingMode": "visible-elements-not-dom-tree",
        "missingVisualItems": [describe_node(node) for node in missing],
        "extraVisualItems": [describe_node(node) for node in extra],
        "elementTypeMismatches": [],
        "visibleAttributeMismatches": [],
        "textMismatches": [],
        "assetMismatches": [],
        "layoutMismatches": [],
        "styleMismatches": [],
        "scrollMismatches": [],
        "ignoredBackendDataDifferences": ignored_data_items,
    }

    for proto_node, local_node, score in matches:
        proto_kind = node_kind(proto_node)
        local_kind = node_kind(local_node)
        if proto_kind != local_kind and (proto_kind in CONTROL_TAGS or local_kind in CONTROL_TAGS or proto_kind.startswith("role:") or local_kind.startswith("role:")):
            diff["elementTypeMismatches"].append({
                "prototype": describe_node(proto_node),
                "local": describe_node(local_node),
                "score": round(score, 2),
            })

        attr_diffs = compare_attrs(proto_node, local_node)
        if attr_diffs:
            diff["visibleAttributeMismatches"].append({
                "prototype": describe_node(proto_node),
                "local": describe_node(local_node),
                "differences": attr_diffs,
            })

        proto_text = compact(semantic_text(proto_node))
        local_text = compact(semantic_text(local_node))
        if proto_text != local_text:
            if likely_backend_data_text(proto_node, local_node):
                diff["ignoredBackendDataDifferences"].append({
                    "reason": "backend-data-text",
                    "prototype": describe_node(proto_node),
                    "local": describe_node(local_node),
                    "prototypeText": proto_text,
                    "localText": local_text,
                })
            else:
                diff["textMismatches"].append({
                    "prototype": describe_node(proto_node),
                    "local": describe_node(local_node),
                    "prototypeText": proto_text,
                    "localText": local_text,
                })

        asset_diffs, ignored_asset_diffs = compare_assets(proto_node, local_node)
        if ignored_asset_diffs:
            diff["ignoredBackendDataDifferences"].extend(ignored_asset_diffs)
        if asset_diffs:
            diff["assetMismatches"].append({
                "prototype": describe_node(proto_node),
                "local": describe_node(local_node),
                "differences": asset_diffs,
            })

        layout_diffs = compare_layout(proto_node, local_node, layout_tolerance)
        if layout_diffs:
            diff["layoutMismatches"].append({
                "prototype": describe_node(proto_node),
                "local": describe_node(local_node),
                "differences": layout_diffs,
            })

        style_diffs = compare_styles(proto_node, local_node, style_keys, style_tolerance)
        if style_diffs:
            diff["styleMismatches"].append({
                "prototype": describe_node(proto_node),
                "local": describe_node(local_node),
                "differences": style_diffs,
            })

        scroll_diffs = compare_scroll(proto_node, local_node, layout_tolerance, style_tolerance)
        if scroll_diffs:
            diff["scrollMismatches"].append({
                "prototype": describe_node(proto_node),
                "local": describe_node(local_node),
                "differences": scroll_diffs,
            })

    for key in [
        "elementTypeMismatches",
        "visibleAttributeMismatches",
        "textMismatches",
        "assetMismatches",
        "layoutMismatches",
        "styleMismatches",
        "scrollMismatches",
    ]:
        diff["summary"][key] = len(diff[key])
    diff["summary"]["ignoredBackendDataDifferences"] = len(diff["ignoredBackendDataDifferences"])
    return diff


def render_section(title: str, rows: List[Dict[str, Any]], max_rows: int) -> List[str]:
    lines = [f"## {title}", ""]
    if not rows:
        return lines + ["None.", ""]
    for row in rows[:max_rows]:
        lines.append(f"- `{compact(json.dumps(row, ensure_ascii=False), 320)}`")
    if len(rows) > max_rows:
        lines.append(f"- ... {len(rows) - max_rows} more")
    lines.append("")
    return lines


def render_markdown(diff: Dict[str, Any], prototype_path: Path, local_path: Path, max_rows: int) -> str:
    summary = diff["summary"]
    lines = [
        "# HTML Prototype Visible Parity Diff",
        "",
        f"- Prototype snapshot: `{prototype_path}`",
        f"- Local snapshot: `{local_path}`",
        "- Matching mode: visible elements, interactive attributes, layout boxes, and computed styles; not full DOM tree/path parity.",
        f"- Prototype visual items: {summary['prototypeVisualItems']}",
        f"- Local visual items: {summary['localVisualItems']}",
        f"- Missing visual items: {summary['missingVisualItems']}",
        f"- Extra visual items: {summary['extraVisualItems']}",
        f"- Element type mismatches: {summary['elementTypeMismatches']}",
        f"- Visible attribute mismatches: {summary['visibleAttributeMismatches']}",
        f"- Text mismatches: {summary['textMismatches']}",
        f"- Static image/icon mismatches: {summary['assetMismatches']}",
        f"- Layout mismatches: {summary['layoutMismatches']}",
        f"- Style/color/shadow mismatches: {summary['styleMismatches']}",
        f"- Scrollbar/scroll mismatches: {summary['scrollMismatches']}",
        f"- Ignored backend data differences: {summary['ignoredBackendDataDifferences']}",
        "",
    ]
    for title, key in [
        ("Missing Visual Items", "missingVisualItems"),
        ("Extra Visual Items", "extraVisualItems"),
        ("Element Type Mismatches", "elementTypeMismatches"),
        ("Visible Attribute Mismatches", "visibleAttributeMismatches"),
        ("Text Mismatches", "textMismatches"),
        ("Static Image And Icon Mismatches", "assetMismatches"),
        ("Layout Mismatches", "layoutMismatches"),
        ("Style Color And Shadow Mismatches", "styleMismatches"),
        ("Scrollbar And Scroll Mismatches", "scrollMismatches"),
        ("Ignored Backend Data Differences", "ignoredBackendDataDifferences"),
    ]:
        lines.extend(render_section(title, diff[key], max_rows))
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prototype", required=True, type=Path, help="Prototype snapshot JSON")
    parser.add_argument("--local", required=True, type=Path, help="Local frontend snapshot JSON")
    parser.add_argument("--out-md", type=Path, help="Markdown diff output")
    parser.add_argument("--out-json", type=Path, help="JSON diff output")
    parser.add_argument("--style-keys", help="Comma-separated computed style keys to compare")
    parser.add_argument("--layout-tolerance", type=float, default=2.0, help="Allowed bbox delta in px")
    parser.add_argument("--style-tolerance", type=float, default=0.5, help="Allowed numeric style delta in px")
    parser.add_argument("--max-per-section", type=int, default=80, help="Markdown rows per section")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    style_keys = [key.strip() for key in args.style_keys.split(",") if key.strip()] if args.style_keys else DEFAULT_STYLE_KEYS
    prototype = load_json(args.prototype)
    local = load_json(args.local)
    diff = compare_snapshots(prototype, local, style_keys, args.layout_tolerance, args.style_tolerance)

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(diff, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    markdown = render_markdown(diff, args.prototype, args.local, args.max_per_section)
    if args.out_md:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(markdown, encoding="utf-8")
    else:
        print(markdown)

    has_diff = any(
        diff["summary"][key]
        for key in diff["summary"]
        if key not in {"prototypeVisualItems", "localVisualItems", "ignoredBackendDataDifferences"}
    )
    raise SystemExit(1 if has_diff else 0)


if __name__ == "__main__":
    main()
