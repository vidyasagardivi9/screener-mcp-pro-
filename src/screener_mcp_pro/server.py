"""screener-mcp-pro: an MCP server exposing Screener.in fundamentals and
Yahoo Finance technicals for Indian equities.

Not affiliated with screener.in. Scrapes only pages/endpoints not disallowed
by screener.in's robots.txt (see robots.py), uses a descriptive User-Agent,
paces requests, and never attempts to bypass CAPTCHAs or bot-detection.
Intended for personal/educational use consistent with your own screener.in
account's terms.
"""

from __future__ import annotations

from typing import Literal

from mcp.server.fastmcp import FastMCP

from .auth import ScreenerSession
from .config import load_settings
from .formatting import maybe_json, render_dict, render_list_links, render_period_table, render_warnings
from .scraper.client import ScreenerHTTPClient
from .scraper.documents import parse_documents
from .scraper.financials import parse_statement
from .scraper.overview import parse_overview
from .scraper.page import CompanyNotFoundError, fetch_company_page
from .scraper.peers import parse_peers
from .scraper.insights import parse_insights
from .scraper.shareholding import parse_shareholding
from .technicals.indicators import NoPriceDataError, get_technical_indicators
from .technicals.ticker_map import Exchange

ResponseFormat = Literal["markdown", "json"]

mcp = FastMCP("screener_mcp_pro")

_settings = load_settings()
_client = ScreenerHTTPClient(_settings)
_session = ScreenerSession(_client, _settings)


async def _get_page(symbol: str, consolidated: bool):
    await _session.ensure_login()
    try:
        return await fetch_company_page(_client, symbol, consolidated=consolidated)
    except CompanyNotFoundError as exc:
        raise ValueError(str(exc)) from exc


@mcp.tool(
    annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True}
)
async def screener_get_company_overview(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Key ratios (P/E, book value, ROE, ROCE, market cap, dividend yield),
    the company's About text, and its pros/cons checklist from screener.in."""
    page = await _get_page(symbol, consolidated)
    data, warnings = parse_overview(page.soup)
    data = {"symbol": page.symbol, "name": page.name, **data}

    if (json_out := maybe_json(data, response_format)) is not None:
        return json_out

    out = f"# {page.name} ({page.symbol})\n\n" + render_warnings(warnings)
    out += render_dict(data["ratios"], title="Key Ratios") + "\n"
    out += f"**About**: {data['about']}\n\n"
    out += "**Pros**\n" + "\n".join(f"- {p}" for p in data["pros"]) + "\n\n"
    out += "**Cons**\n" + "\n".join(f"- {c}" for c in data["cons"]) + "\n"
    return out


async def _statement_tool(symbol: str, consolidated: bool, statement: str, title: str, response_format: str) -> str:
    page = await _get_page(symbol, consolidated)
    data, warnings = parse_statement(page.soup, statement)
    payload = {"symbol": page.symbol, "name": page.name, **data}

    if (json_out := maybe_json(payload, response_format)) is not None:
        return json_out

    out = f"# {title}: {page.name} ({page.symbol})\n\n" + render_warnings(warnings)
    out += render_period_table(data["periods"], data["rows"])
    return out


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_quarterly_results(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Quarterly sales, expenses, operating profit, and net profit table."""
    return await _statement_tool(symbol, consolidated, "quarterly_results", "Quarterly Results", response_format)


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_profit_loss(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Multi-year Profit & Loss statement including compounded growth rows."""
    return await _statement_tool(symbol, consolidated, "profit_loss", "Profit & Loss", response_format)


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_balance_sheet(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Multi-year balance sheet: equity, reserves, borrowings, assets."""
    return await _statement_tool(symbol, consolidated, "balance_sheet", "Balance Sheet", response_format)


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_cash_flow(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Multi-year cash flow statement: operating/investing/financing activity, free cash flow."""
    return await _statement_tool(symbol, consolidated, "cash_flow", "Cash Flow", response_format)


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_shareholding_pattern(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Promoter / FII / DII / government / public shareholding percentage trend."""
    page = await _get_page(symbol, consolidated)
    data, warnings = parse_shareholding(page.soup)
    payload = {"symbol": page.symbol, "name": page.name, **data}

    if (json_out := maybe_json(payload, response_format)) is not None:
        return json_out

    out = f"# Shareholding Pattern: {page.name} ({page.symbol})\n\n" + render_warnings(warnings)
    out += render_period_table(data["periods"], data["rows"])
    return out


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_peer_comparison(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Peer comparison table: CMP, P/E, market cap, dividend yield, quarterly
    profit/sales and growth, ROCE for the company and its industry peers."""
    page = await _get_page(symbol, consolidated)
    data, warnings = await parse_peers(_client, page.warehouse_id)
    payload = {"symbol": page.symbol, "name": page.name, **data}

    if (json_out := maybe_json(payload, response_format)) is not None:
        return json_out

    out = f"# Peer Comparison: {page.name} ({page.symbol})\n\n" + render_warnings(warnings)
    if not data["rows"]:
        out += "_No peer data available._\n"
    else:
        columns = data["columns"]
        out += "| " + " | ".join(columns) + " |\n" + "|" + "---|" * len(columns) + "\n"
        for row in data["rows"]:
            out += "| " + " | ".join(row.get(c, "") for c in columns) + " |\n"
    return out


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_documents(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Links to recent announcements, annual reports, credit rating updates,
    and concall transcripts/presentations/recordings."""
    page = await _get_page(symbol, consolidated)
    data, warnings = parse_documents(page.soup)
    payload = {"symbol": page.symbol, "name": page.name, **data}

    if (json_out := maybe_json(payload, response_format)) is not None:
        return json_out

    out = f"# Documents: {page.name} ({page.symbol})\n\n" + render_warnings(warnings)
    out += "## Announcements\n" + render_list_links(data["announcements"]) + "\n"
    out += "## Annual Reports\n" + render_list_links(data["annual_reports"]) + "\n"
    out += "## Credit Ratings\n" + render_list_links(data["credit_ratings"]) + "\n"
    out += "## Concalls\n"
    if not data["concalls"]:
        out += "_None found._\n"
    else:
        for concall in data["concalls"]:
            links = ", ".join(f"[{label}]({url})" for label, url in concall["links"].items())
            out += f"- **{concall['period']}**: {links}\n"
    return out


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_company_insights(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Headcount, $100M+ client counts, revenue mix by geography/vertical,
    TCV, attrition, and similar operational metrics. NOTE: screener.in only
    sends the actual numbers to logged-in sessions -- without
    SCREENER_USERNAME/SCREENER_PASSWORD configured (or if login fails),
    this returns the available metric names only, with values locked."""
    page = await _get_page(symbol, consolidated)
    data, warnings = parse_insights(page.soup)
    payload = {"symbol": page.symbol, "name": page.name, **data}

    if (json_out := maybe_json(payload, response_format)) is not None:
        return json_out

    out = f"# Insights: {page.name} ({page.symbol})\n\n" + render_warnings(warnings)
    if not data.get("available"):
        out += "_Insights section not available for this company._\n"
        return out
    out += f"Periods: {', '.join(data['periods'])}\n\n"
    out += "Metrics tracked: " + ", ".join(data["metrics"]) + "\n\n"
    out += "🔒 Values are locked (login required).\n" if data["locked"] else "Values unlocked but not yet parsed.\n"
    return out


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": False})
async def screener_get_technical_indicators(
    symbol: str, exchange: Exchange = "NSE", period: str = "1y", response_format: ResponseFormat = "markdown"
) -> str:
    """SMA20/50/200, RSI14, ATR14, and price-vs-SMA flags from free Yahoo
    Finance daily price history. No login required."""
    try:
        data = await get_technical_indicators(symbol, exchange, period)
    except NoPriceDataError as exc:
        return f"Error: {exc}"

    if (json_out := maybe_json(data, response_format)) is not None:
        return json_out

    return (
        f"# Technical Indicators: {data['symbol']} ({data['yahoo_symbol']})\n\n"
        + render_dict({k: v for k, v in data.items() if k not in ("symbol", "yahoo_symbol", "exchange")})
    )


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True})
async def screener_get_full_company_snapshot(
    symbol: str, consolidated: bool = True, response_format: ResponseFormat = "markdown"
) -> str:
    """Everything in one call: overview, all financial statements,
    shareholding, peer comparison, documents, and insights for a company.
    Use this for a full analysis; use the individual tools when you only
    need one section."""
    page = await _get_page(symbol, consolidated)

    overview, w1 = parse_overview(page.soup)
    quarterly, w2 = parse_statement(page.soup, "quarterly_results")
    pnl, w3 = parse_statement(page.soup, "profit_loss")
    balance_sheet, w4 = parse_statement(page.soup, "balance_sheet")
    cash_flow, w5 = parse_statement(page.soup, "cash_flow")
    shareholding, w6 = parse_shareholding(page.soup)
    peers, w7 = await parse_peers(_client, page.warehouse_id)
    documents, w8 = parse_documents(page.soup)
    insights, w9 = parse_insights(page.soup)

    all_warnings = w1 + w2 + w3 + w4 + w5 + w6 + w7 + w8 + w9
    payload = {
        "symbol": page.symbol,
        "name": page.name,
        "overview": overview,
        "quarterly_results": quarterly,
        "profit_loss": pnl,
        "balance_sheet": balance_sheet,
        "cash_flow": cash_flow,
        "shareholding": shareholding,
        "peers": peers,
        "documents": documents,
        "insights": insights,
        "warnings": all_warnings,
    }

    if (json_out := maybe_json(payload, response_format)) is not None:
        return json_out

    out = f"# Full Snapshot: {page.name} ({page.symbol})\n\n" + render_warnings(all_warnings)
    out += "## Key Ratios\n" + render_dict(overview["ratios"]) + "\n"
    out += f"**About**: {overview['about']}\n\n"
    out += "**Pros**\n" + "\n".join(f"- {p}" for p in overview["pros"]) + "\n\n"
    out += "**Cons**\n" + "\n".join(f"- {c}" for c in overview["cons"]) + "\n\n"
    out += "## Quarterly Results\n" + render_period_table(quarterly["periods"], quarterly["rows"]) + "\n"
    out += "## Profit & Loss\n" + render_period_table(pnl["periods"], pnl["rows"]) + "\n"
    out += "## Balance Sheet\n" + render_period_table(balance_sheet["periods"], balance_sheet["rows"]) + "\n"
    out += "## Cash Flow\n" + render_period_table(cash_flow["periods"], cash_flow["rows"]) + "\n"
    out += "## Shareholding Pattern\n" + render_period_table(shareholding["periods"], shareholding["rows"]) + "\n"
    out += "## Peer Comparison\n"
    if peers["rows"]:
        columns = peers["columns"]
        out += "| " + " | ".join(columns) + " |\n" + "|" + "---|" * len(columns) + "\n"
        for row in peers["rows"]:
            out += "| " + " | ".join(row.get(c, "") for c in columns) + " |\n"
    else:
        out += "_No peer data available._\n"
    out += "\n## Documents\n"
    out += "**Annual Reports**: " + ", ".join(d["title"] for d in documents["annual_reports"]) + "\n\n"
    out += "**Credit Ratings**: " + ", ".join(d["title"] for d in documents["credit_ratings"]) + "\n\n"
    out += f"**Concalls**: {len(documents['concalls'])} available (use screener_get_documents for links)\n\n"
    out += "## Insights\n"
    if insights.get("available"):
        out += "Metrics tracked: " + ", ".join(insights["metrics"]) + "\n"
        out += "🔒 Locked — requires login.\n" if insights["locked"] else "Unlocked.\n"
    else:
        out += "_Not available._\n"

    return out


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False, "idempotentHint": False})
async def screener_login_status() -> str:
    """Diagnostic: whether Screener.in credentials are configured and
    whether login succeeded. Never exposes the credentials themselves."""
    await _session.ensure_login()
    lines = [
        f"- Credentials configured: {_session.has_credentials}",
        f"- Login attempted: {_session.login_attempted}",
        f"- Authenticated: {_session.authenticated}",
    ]
    if _session.last_error:
        lines.append(f"- Last error: {_session.last_error}")
    return "\n".join(lines)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
