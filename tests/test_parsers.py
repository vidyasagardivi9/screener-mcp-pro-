from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from screener_mcp_pro.scraper.documents import parse_documents
from screener_mcp_pro.scraper.financials import parse_statement
from screener_mcp_pro.scraper.insights import parse_insights
from screener_mcp_pro.scraper.overview import parse_overview
from screener_mcp_pro.scraper.peers import parse_peers
from screener_mcp_pro.scraper.shareholding import parse_shareholding

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def tcs_soup() -> BeautifulSoup:
    html = (FIXTURES / "tcs_company_page.html").read_text(encoding="utf-8")
    return BeautifulSoup(html, "lxml")


def test_parse_overview(tcs_soup):
    data, warnings = parse_overview(tcs_soup)
    assert warnings == []
    assert data["ratios"]["Stock P/E"]
    assert "Book Value" in data["ratios"]
    assert data["about"] and "Tata" in data["about"]
    assert len(data["pros"]) >= 1
    assert len(data["cons"]) >= 1


@pytest.mark.parametrize(
    "statement",
    ["quarterly_results", "profit_loss", "balance_sheet", "cash_flow"],
)
def test_parse_statement(tcs_soup, statement):
    data, warnings = parse_statement(tcs_soup, statement)
    assert warnings == []
    assert len(data["periods"]) > 0
    assert len(data["rows"]) > 0
    assert all("metric" in row for row in data["rows"])


def test_parse_shareholding(tcs_soup):
    data, warnings = parse_shareholding(tcs_soup)
    assert warnings == []
    labels = {row["metric"] for row in data["rows"]}
    assert "Promoters" in labels


def test_parse_documents(tcs_soup):
    data, warnings = parse_documents(tcs_soup)
    assert warnings == []
    assert len(data["annual_reports"]) > 0
    assert len(data["credit_ratings"]) > 0
    assert len(data["concalls"]) > 0
    assert all(item["url"] for item in data["annual_reports"])


def test_parse_insights_detects_lock(tcs_soup):
    data, warnings = parse_insights(tcs_soup)
    assert data["available"] is True
    assert data["locked"] is True
    assert "Total Headcount" in " ".join(data["metrics"])
    assert warnings  # locked state should surface a warning


def test_parse_statement_unknown_key_raises(tcs_soup):
    with pytest.raises(ValueError):
        parse_statement(tcs_soup, "not_a_real_statement")


class _FakeClient:
    def __init__(self, html: str):
        self._html = html

    async def get_text(self, url: str, *, use_cache: bool = True) -> str:
        return self._html


@pytest.mark.asyncio
async def test_parse_peers_from_fragment():
    html = (FIXTURES / "tcs_peers_fragment.html").read_text(encoding="utf-8")
    client = _FakeClient(html)
    data, warnings = await parse_peers(client, warehouse_id="6599230")
    assert warnings == []
    assert data["rows"][0]["symbol"] == "TCS"
    assert any(row["symbol"] == "INFY" for row in data["rows"])


@pytest.mark.asyncio
async def test_parse_peers_without_warehouse_id_warns():
    client = _FakeClient("")
    data, warnings = await parse_peers(client, warehouse_id=None)
    assert data["rows"] == []
    assert warnings
