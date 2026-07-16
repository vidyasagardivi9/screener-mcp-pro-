"""Defense-in-depth check against screener.in's robots.txt disallow rules.

Verified against https://www.screener.in/robots.txt on 2026-07-16:

    User-agent: *
    Disallow: /user/*
    Disallow: /*?q=
    Disallow: /*?sort=
    Disallow: /*?limit=
    Disallow: /*?page=
    Disallow: /company/source/quarter/*

This module hardcodes those rules rather than fetching robots.txt at runtime,
since urls.py is already written to avoid constructing disallowed paths --
this is a second line of defense in case of a bug, not the primary control.
"""

from __future__ import annotations

from urllib.parse import urlparse

_DISALLOWED_PREFIXES = (
    "/user/",
    "/company/source/quarter/",
)
_DISALLOWED_QUERY_KEYS = ("q", "sort", "limit", "page")


class RobotsDisallowedError(Exception):
    """Raised when a request would target a path disallowed by robots.txt."""


def check_allowed(url: str) -> None:
    parsed = urlparse(url)
    path = parsed.path

    for prefix in _DISALLOWED_PREFIXES:
        if path.startswith(prefix):
            raise RobotsDisallowedError(f"Path '{path}' is disallowed by screener.in's robots.txt.")

    if parsed.query:
        query_keys = {pair.split("=", 1)[0] for pair in parsed.query.split("&") if pair}
        blocked = query_keys & set(_DISALLOWED_QUERY_KEYS)
        if blocked:
            raise RobotsDisallowedError(
                f"Query parameter(s) {sorted(blocked)} on '{path}' are disallowed by screener.in's robots.txt."
            )
