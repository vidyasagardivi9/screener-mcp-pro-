"""Fetch a company's screener.in page once and share the parsed soup."""

from __future__ import annotations

from dataclasses import dataclass

from bs4 import BeautifulSoup

from .client import ScreenerHTTPClient
from .urls import company_page


class CompanyNotFoundError(Exception):
    pass


@dataclass
class CompanyPage:
    symbol: str
    consolidated: bool
    soup: BeautifulSoup
    name: str | None
    company_id: str | None
    warehouse_id: str | None


async def fetch_company_page(
    client: ScreenerHTTPClient, symbol: str, *, consolidated: bool = True
) -> CompanyPage:
    url = company_page(symbol, consolidated=consolidated)
    try:
        html = await client.get_text(url)
    except Exception as exc:  # noqa: BLE001 - normalized below
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status == 404:
            raise CompanyNotFoundError(
                f"No company found for symbol '{symbol}' on screener.in. "
                "Verify the NSE/BSE trading symbol."
            ) from exc
        raise

    soup = BeautifulSoup(html, "lxml")

    h1 = soup.find("h1")
    name = h1.get_text(strip=True) if h1 else None

    info_div = soup.find(id="company-info")
    company_id = info_div.get("data-company-id") if info_div else None
    warehouse_id = info_div.get("data-warehouse-id") if info_div else None

    return CompanyPage(
        symbol=symbol.upper(),
        consolidated=consolidated,
        soup=soup,
        name=name,
        company_id=company_id,
        warehouse_id=warehouse_id,
    )
