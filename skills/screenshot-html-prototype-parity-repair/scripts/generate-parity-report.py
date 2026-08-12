#!/usr/bin/env python
"""Generate a final Markdown report for screenshot-to-prototype parity repair."""

from __future__ import annotations

import argparse
import glob
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List

COUNT_KEYS = [
    "missingVisualItems",
    "extraVisualItems",
    "elementTypeMismatches",
    "visibleAttributeMismatches",
    "textMismatches",
    "assetMismatches",
    "layoutMismatches",
    "styleMismatches",
    "scrollMismatches",
]

COUNT_LABELS = {
    "missingVisualItems": "缺失可见元素",
    "extraVisualItems": "多余可见元素",
    "elementTypeMismatches": "元素类型差异",
    "visibleAttributeMismatches": "可感知属性差异",
    "textMismatches": "静态文案差异",
    "assetMismatches": "静态图片/icon 差异",
    "layoutMismatches": "布局差异",
    "styleMismatches": "样式/颜色/阴影差异",
    "scrollMismatches": "滚动/滚动条差异",
    "ignoredBackendDataDifferences": "已忽略业务数据差异",
}


def load_diff(path: Path) -> Dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or "summary" not in data:
        return None
    return data


def count_total(summary: Dict[str, Any], keys: Iterable[str] = COUNT_KEYS) -> int:
    total = 0
    for key in keys:
        value = summary.get(key, 0)
        if isinstance(value, int):
            total += value
    return total


def safe_rel(path: Path, base: Path) -> str:
    try:
        return str(path.resolve().relative_to(base.resolve()))
    except ValueError:
        return str(path)


def bullet_list(values: List[str], empty: str) -> List[str]:
    if not values:
        return [f"- {empty}"]
    return [f"- `{value}`" for value in values]


def render_summary_table(items: List[Dict[str, Any]], cwd: Path) -> List[str]:
    lines = [
        "| 轮次 | 检测文件 | UI 差异数 | 已忽略业务数据差异 | 主要差异分布 |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for index, item in enumerate(items, start=1):
        summary = item["summary"]
        parts = []
        for key in COUNT_KEYS:
            value = summary.get(key, 0)
            if value:
                parts.append(f"{COUNT_LABELS[key]} {value}")
        distribution = "；".join(parts) if parts else "无 UI 差异"
        ignored = summary.get("ignoredBackendDataDifferences", 0) or 0
        lines.append(
            f"| {index} | `{safe_rel(item['path'], cwd)}` | {count_total(summary)} | {ignored} | {distribution} |"
        )
    return lines


def latest_item(items: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    if not items:
        return None
    return items[-1]


def parse_key_values(values: List[str]) -> List[str]:
    result = []
    for value in values:
        if "=" in value:
            key, raw = value.split("=", 1)
            result.append(f"- {key.strip()}：`{raw.strip()}`")
        else:
            result.append(f"- `{value}`")
    return result


def render_report(args: argparse.Namespace, items: List[Dict[str, Any]]) -> str:
    cwd = Path.cwd()
    final = latest_item(items)
    final_summary = final["summary"] if final else {}
    final_ui_total = count_total(final_summary) if final else 0
    final_ignored = final_summary.get("ignoredBackendDataDifferences", 0) if final else 0
    status = "主内容区可见效果与交互状态已对齐" if final and final_ui_total == 0 else "仍存在待处理 UI 差异"
    if not final:
        status = "未提供结构化检测 JSON，请以截图证据和备注中的人工判读结论为准"

    lines = [
        f"# {args.title}",
        "",
        f"- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 最终结论：{status}",
        f"- 结构化检测轮次：{len(items)}",
        f"- 最终 UI 差异数：{final_ui_total}",
        f"- 最终已忽略业务数据差异：{final_ignored}",
        "",
    ]

    if args.input:
        lines.extend(["## 输入信息", ""])
        lines.extend(parse_key_values(args.input))
        lines.append("")

    lines.extend(["## 检测记录", ""])
    if items:
        lines.extend(render_summary_table(items, cwd))
    else:
        lines.append("未提供结构化检测 JSON；请查看“备注”和“证据产物”中的截图对比记录。")
    lines.append("")

    lines.extend(["## 最终差异分类", ""])
    if final:
        for key in COUNT_KEYS:
            lines.append(f"- {COUNT_LABELS[key]}：{final_summary.get(key, 0) or 0}")
        lines.append(f"- {COUNT_LABELS['ignoredBackendDataDifferences']}：{final_ignored}")
    else:
        lines.append("- 无最终 diff 数据。")
    lines.append("")

    lines.extend(["## 修改文件", ""])
    lines.extend(bullet_list(args.changed_file, "未记录修改文件；如果有源码修复，必须补充文件路径。"))
    lines.append("")

    lines.extend(["## 证据产物", ""])
    artifact_values = list(args.artifact)
    if final:
        artifact_values.append(safe_rel(final["path"], cwd))
    lines.extend(bullet_list(artifact_values, "未记录截图或 diff 产物。"))
    lines.append("")

    lines.extend(["## 验证命令", ""])
    lines.extend(bullet_list(args.verify_command, "未记录验证命令。"))
    lines.append("")

    if args.note:
        lines.extend(["## 备注", ""])
        for note in args.note:
            lines.append(f"- {note}")
        lines.append("")

    if final and final_ui_total > 0:
        lines.extend(["## 剩余 UI 差异处理要求", ""])
        lines.append("最终 diff 中仍存在 UI 差异，继续自动修复并重新生成本报告。")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diff-glob", action="append", default=[], help="Optional glob for structured check JSON files. Repeatable.")
    parser.add_argument("--out", required=True, type=Path, help="Markdown report output path")
    parser.add_argument("--title", default="HTML 原型差异修复报告", help="Report title")
    parser.add_argument("--input", action="append", default=[], help="Input metadata as key=value. Repeatable.")
    parser.add_argument("--changed-file", action="append", default=[], help="Changed source file path. Repeatable.")
    parser.add_argument("--artifact", action="append", default=[], help="Screenshot/snapshot/manual-check artifact path. Repeatable.")
    parser.add_argument("--verify-command", action="append", default=[], help="Validation command. Repeatable.")
    parser.add_argument("--note", action="append", default=[], help="Additional report note. Repeatable.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    seen = set()
    items: List[Dict[str, Any]] = []
    for pattern in args.diff_glob:
        for raw_path in glob.glob(pattern, recursive=True):
            path = Path(raw_path)
            if path in seen:
                continue
            seen.add(path)
            data = load_diff(path)
            if data is None:
                continue
            items.append({"path": path, "summary": data.get("summary", {})})

    items.sort(key=lambda item: str(item["path"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render_report(args, items), encoding="utf-8")
    print(f"Report written: {args.out}")


if __name__ == "__main__":
    main()
