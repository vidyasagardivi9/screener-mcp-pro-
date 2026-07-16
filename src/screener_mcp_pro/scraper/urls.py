"""screener.in URL patterns used by this project.

Verified by fetching a live company page (TCS) on 2026-07-16. The company
detail page is a single HTML document containing most sections; the peer
comparison table is loaded client-side via a separate JSON/HTML-fragment
endpoint keyed by a per-company "warehouse id" embedded in the page as
``data-warehouse-id`` on ``#company-info``.
"""

from __future__ import annotations

BASE = "https://www.screener.in"

LOGIN_PAGE = f"{BASE}/login/"
LOGIN_SUBMIT = f"{BASE}/login/"


def company_page(symbol: str, *, consolidated: bool = True) -> str:
    suffix = "consolidated/" if consolidated else ""
    return f"{BASE}/company/{symbol.upper()}/{suffix}"


def peers_fragment(warehouse_id: str) -> str:
    return f"{BASE}/api/company/{warehouse_id}/peers/"
