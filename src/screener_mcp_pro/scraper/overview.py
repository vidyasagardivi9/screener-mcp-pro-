"""Ratios, About text, and pros/cons from a company's screener.in page."""

from __future__ import annotations

from bs4 import Tag


def parse_overview(soup: Tag) -> tuple[dict, list[str]]:
    warnings: list[str] = []
    result: dict = {"ratios": {}, "about": None, "pros": [], "cons": []}

    ratios_list = soup.find("ul", id="top-ratios")
    if ratios_list is None:
        warnings.append("Could not locate the top ratios section — page structure may have changed.")
    else:
        for li in ratios_list.find_all("li"):
            name_span = li.find("span", class_="name")
            value_span = li.find("span", class_="value")
            if name_span is None or value_span is None:
                continue
            label = name_span.get_text(" ", strip=True)
            value = value_span.get_text(" ", strip=True)
            if label:
                result["ratios"][label] = value

    about_div = soup.find("div", class_="company-profile")
    if about_div is None:
        warnings.append("Could not locate the About section — page structure may have changed.")
    else:
        about_p = about_div.find("p")
        result["about"] = about_p.get_text(" ", strip=True) if about_p else about_div.get_text(" ", strip=True)

    analysis = soup.find("section", id="analysis")
    if analysis is None:
        warnings.append("Could not locate the pros/cons analysis section — page structure may have changed.")
    else:
        pros_div = analysis.find("div", class_="pros")
        cons_div = analysis.find("div", class_="cons")
        if pros_div:
            result["pros"] = [li.get_text(" ", strip=True) for li in pros_div.find_all("li")]
        if cons_div:
            result["cons"] = [li.get_text(" ", strip=True) for li in cons_div.find_all("li")]

    return result, warnings
