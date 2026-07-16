"""Shared markdown rendering for tool outputs."""

from __future__ import annotations

import json


def render_warnings(warnings: list[str]) -> str:
    if not warnings:
        return ""
    return "\n".join(f"> ⚠️ {w}" for w in warnings) + "\n\n"


def render_period_table(periods: list[str], rows: list[dict]) -> str:
    if not rows:
        return "_No data available._\n"
    lines = ["| Metric | " + " | ".join(periods) + " |", "|---|" + "---|" * len(periods)]
    for row in rows:
        cells = [row.get("metric", "")] + [row.get(p, "") for p in periods]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def render_dict(data: dict, title: str | None = None) -> str:
    lines = [f"**{title}**\n"] if title else []
    for key, value in data.items():
        lines.append(f"- **{key}**: {value}")
    return "\n".join(lines) + "\n"


def render_list_links(items: list[dict], empty_message: str = "_None found._") -> str:
    if not items:
        return empty_message + "\n"
    lines = []
    for item in items:
        title = item.get("title", "Untitled")
        url = item.get("url")
        detail = item.get("detail")
        line = f"- [{title}]({url})" if url else f"- {title}"
        if detail:
            line += f" — {detail}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def maybe_json(data: dict, response_format: str) -> str | None:
    if response_format == "json":
        return json.dumps(data, indent=2, ensure_ascii=False)
    return None
