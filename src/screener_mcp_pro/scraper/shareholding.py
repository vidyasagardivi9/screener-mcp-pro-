"""Promoter/FII/DII/public/govt shareholding pattern parser."""

from __future__ import annotations

from bs4 import Tag

from ._table_utils import parse_data_table, rows_to_records


def parse_shareholding(soup: Tag) -> tuple[dict, list[str]]:
    warnings: list[str] = []
    section = soup.find("section", id="shareholding")
    if section is None:
        warnings.append("Could not locate the shareholding pattern section — page structure may have changed.")
        return {"periods": [], "rows": []}, warnings

    parsed = parse_data_table(section)
    if parsed is None:
        warnings.append("Could not parse the shareholding pattern table — page structure may have changed.")
        return {"periods": [], "rows": []}, warnings

    periods, rows = parsed
    return {"periods": periods, "rows": rows_to_records(periods, rows)}, warnings
