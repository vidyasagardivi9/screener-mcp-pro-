"""Announcements, annual reports, credit ratings, and concall links."""

from __future__ import annotations

from bs4 import Tag


def _parse_simple_links(container: Tag) -> list[dict]:
    items = []
    for li in container.select("ul.list-links > li"):
        link = li.find("a")
        if link is None:
            continue
        title = link.get_text(" ", strip=True)
        subtitle_div = link.find("div")
        subtitle = subtitle_div.get_text(" ", strip=True) if subtitle_div else None
        if subtitle and title.endswith(subtitle):
            title = title[: -len(subtitle)].strip()
        items.append({"title": title, "url": link.get("href"), "detail": subtitle})
    return items


def _parse_concalls(container: Tag) -> list[dict]:
    items = []
    for li in container.select("ul.list-links > li"):
        period_div = li.find("div")
        period = period_div.get_text(" ", strip=True) if period_div else None
        links = {}
        for link_el in li.find_all(["a", "button"], class_="concall-link"):
            label = link_el.get_text(" ", strip=True)
            href = link_el.get("href")
            if href:
                links[label] = href
        if period:
            items.append({"period": period, "links": links})
    return items


def parse_documents(soup: Tag) -> tuple[dict, list[str]]:
    warnings: list[str] = []
    result = {"announcements": [], "annual_reports": [], "credit_ratings": [], "concalls": []}

    section = soup.find("section", id="documents")
    if section is None:
        warnings.append("Could not locate the documents section — page structure may have changed.")
        return result, warnings

    mapping = {
        "announcements": None,
        "annual_reports": "annual-reports",
        "credit_ratings": "credit-ratings",
    }
    for key, extra_class in mapping.items():
        if extra_class is None:
            container = section.find("div", class_=lambda c: c and "documents" in c.split()
                                      and "annual-reports" not in c.split()
                                      and "credit-ratings" not in c.split()
                                      and "concalls" not in c.split())
        else:
            container = section.find("div", class_=extra_class)
        if container is None:
            warnings.append(f"Could not locate the '{key}' documents subsection.")
            continue
        result[key] = _parse_simple_links(container)

    concalls_container = section.find("div", class_="concalls")
    if concalls_container is None:
        warnings.append("Could not locate the concalls subsection.")
    else:
        result["concalls"] = _parse_concalls(concalls_container)

    return result, warnings
