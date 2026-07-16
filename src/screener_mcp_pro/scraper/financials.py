"""Quarterly results, P&L, balance sheet, and cash flow parsers."""

from __future__ import annotations

from bs4 import Tag

from ._table_utils import parse_data_table, rows_to_records

_SECTIONS = {
    "quarterly_results": "quarters",
    "profit_loss": "profit-loss",
    "balance_sheet": "balance-sheet",
    "cash_flow": "cash-flow",
}

_LABELS = {
    "quarterly_results": "Quarterly Results",
    "profit_loss": "Profit & Loss",
    "balance_sheet": "Balance Sheet",
    "cash_flow": "Cash Flow",
}


def parse_statement(soup: Tag, statement: str) -> tuple[dict, list[str]]:
    if statement not in _SECTIONS:
        raise ValueError(f"Unknown statement '{statement}'")

    section_id = _SECTIONS[statement]
    label = _LABELS[statement]
    warnings: list[str] = []

    section = soup.find("section", id=section_id)
    if section is None:
        warnings.append(f"Could not locate the '{label}' section — page structure may have changed.")
        return {"periods": [], "rows": []}, warnings

    parsed = parse_data_table(section)
    if parsed is None:
        warnings.append(f"Could not parse the '{label}' table — page structure may have changed.")
        return {"periods": [], "rows": []}, warnings

    periods, rows = parsed
    return {"periods": periods, "rows": rows_to_records(periods, rows)}, warnings
