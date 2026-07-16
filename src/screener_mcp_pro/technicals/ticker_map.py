"""Map an NSE/BSE trading symbol to a Yahoo Finance ticker."""

from __future__ import annotations

from typing import Literal

Exchange = Literal["NSE", "BSE"]

_SUFFIX = {"NSE": ".NS", "BSE": ".BO"}


def to_yahoo_symbol(symbol: str, exchange: Exchange = "NSE") -> str:
    """Best-effort suffix mapping. screener.in slugs are usually identical to
    NSE trading symbols, but some names (series suffixes, recently renamed
    companies) may diverge -- callers should treat a lookup failure from the
    caller (empty price history) as a signal to try the other exchange."""
    return f"{symbol.upper().strip()}{_SUFFIX[exchange]}"
