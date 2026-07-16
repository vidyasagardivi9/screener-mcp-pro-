"""Shared helpers for parsing screener.in's recurring table layout."""

from __future__ import annotations

from bs4 import BeautifulSoup, Tag


def parse_data_table(section: Tag) -> tuple[list[str], list[list[str]]] | None:
    """Parse the standard screener.in financial table: header row of periods,
    then one row per line item. The first `<th>`/`<td>` of each row is the
    label (often suffixed with a trailing '+' for expandable sub-items,
    which we strip); the rest are period values."""
    table = section.find("table")
    if table is None:
        return None

    rows = table.find_all("tr")
    if not rows:
        return None

    header_cells = [c.get_text(" ", strip=True) for c in rows[0].find_all(["th", "td"])]
    periods = [h for h in header_cells[1:] if h]

    data_rows: list[list[str]] = []
    for row in rows[1:]:
        cells = [c.get_text(" ", strip=True) for c in row.find_all(["th", "td"])]
        if not cells:
            continue
        label = cells[0].rstrip("+").strip()
        values = cells[1:]
        data_rows.append([label, *values])

    return periods, data_rows


def rows_to_records(periods: list[str], rows: list[list[str]]) -> list[dict[str, str]]:
    """Convert (label, v1, v2, ...) rows into a list of {"metric": label, period: value} dicts."""
    records = []
    for row in rows:
        label, *values = row
        record = {"metric": label}
        for period, value in zip(periods, values):
            record[period] = value
        records.append(record)
    return records
