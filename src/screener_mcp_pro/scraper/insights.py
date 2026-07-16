"""'Insights' section: headcount, $100M+ clients, revenue geography/vertical
mix, TCV, attrition, etc. -- verified 2026-07-16 as genuinely login-gated:
when anonymous, screener.in never sends the real numbers to the browser at
all (only a blurred placeholder overlay), so there is nothing to "unlock" by
scraping cleverly. If a logged-in session is available, real values should
appear as normal table cells instead of the blur overlay.
"""

from __future__ import annotations

from bs4 import Tag


def parse_insights(soup: Tag) -> tuple[dict, list[str]]:
    warnings: list[str] = []
    section = soup.find("section", id="insights")
    if section is None:
        return {"available": False, "metrics": [], "periods": [], "locked": True}, warnings

    yearly = section.find("div", id="yearly-insights")
    if yearly is None:
        warnings.append("Could not locate the yearly insights table — page structure may have changed.")
        return {"available": False, "metrics": [], "periods": [], "locked": True}, warnings

    table = yearly.find("table")
    if table is None:
        warnings.append("Could not locate the insights table — page structure may have changed.")
        return {"available": False, "metrics": [], "periods": [], "locked": True}, warnings

    header = table.find("thead")
    periods = [th.get_text(" ", strip=True) for th in header.find_all("th") if th.get_text(strip=True)] if header else []

    locked = table.find("table", class_="blur") is not None

    metrics = []
    tbody = table.find("tbody")
    if tbody:
        for tr in tbody.find_all("tr", recursive=False):
            label_td = tr.find("td", class_="text")
            if label_td is None:
                continue
            metrics.append(label_td.get_text(" ", strip=True))

    result = {
        "available": True,
        "locked": locked,
        "periods": periods,
        "metrics": metrics,
        "values": None if locked else "not yet implemented for authenticated sessions",
    }
    if locked:
        warnings.append(
            "Insights values are locked behind a screener.in login. Metric names are listed, "
            "but numeric values require SCREENER_USERNAME/SCREENER_PASSWORD to be configured "
            "and a successful login."
        )
    return result, warnings
