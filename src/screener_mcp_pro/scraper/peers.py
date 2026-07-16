"""Peer comparison table.

Verified 2026-07-16: screener.in loads this client-side via a fragment
endpoint keyed by the company's "warehouse id" (distinct from its
announcement/company id), embedded in the page as
``#company-info[data-warehouse-id]``. This endpoint is under ``/api/company/``
which is not disallowed by robots.txt.
"""

from __future__ import annotations

from bs4 import BeautifulSoup

from .client import ScreenerHTTPClient
from .urls import peers_fragment


async def parse_peers(client: ScreenerHTTPClient, warehouse_id: str | None) -> tuple[dict, list[str]]:
    warnings: list[str] = []
    if not warehouse_id:
        warnings.append("Could not determine this company's warehouse id — peer comparison unavailable.")
        return {"columns": [], "rows": []}, warnings

    try:
        html = await client.get_text(peers_fragment(warehouse_id))
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"Could not fetch peer comparison data: {exc}")
        return {"columns": [], "rows": []}, warnings

    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table")
    if table is None:
        warnings.append("Peer comparison table was empty or in an unexpected format.")
        return {"columns": [], "rows": []}, warnings

    header_row = table.find("tr")
    columns = [th.get_text(" ", strip=True) for th in header_row.find_all("th")] if header_row else []

    rows = []
    for tr in table.find_all("tr")[1:]:
        cells = tr.find_all("td")
        if not cells:
            continue
        values = [c.get_text(" ", strip=True) for c in cells]
        link = tr.find("a")
        symbol = None
        if link and link.get("href", "").startswith("/company/"):
            symbol = link["href"].split("/company/")[1].split("/")[0]
        record = dict(zip(columns, values))
        if symbol:
            record["symbol"] = symbol
        rows.append(record)

    return {"columns": columns, "rows": rows}, warnings
