"""Price-based technical indicators via Yahoo Finance (free, no login)."""

from __future__ import annotations

import asyncio

import pandas as pd
import yfinance as yf

from .ticker_map import Exchange, to_yahoo_symbol


class NoPriceDataError(Exception):
    pass


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rsi = 100 - (100 / (1 + avg_gain / avg_loss.replace(0, float("nan"))))
    # avg_loss == 0 means no down moves in the window: RSI is 100 (pure
    # uptrend) unless avg_gain is also 0 (flat price), which stays NaN.
    rsi = rsi.where(~((avg_loss == 0) & (avg_gain > 0)), 100.0)
    return rsi


def _atr(history: pd.DataFrame, period: int = 14) -> pd.Series:
    high, low, close = history["High"], history["Low"], history["Close"]
    prev_close = close.shift(1)
    true_range = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1
    ).max(axis=1)
    return true_range.rolling(window=period).mean()


def _compute(history: pd.DataFrame) -> dict:
    close = history["Close"]
    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean()
    sma200 = close.rolling(200).mean()
    rsi14 = _rsi(close, 14)
    atr14 = _atr(history, 14)

    def _last_or_none(series: pd.Series) -> float | None:
        value = series.iloc[-1]
        return None if pd.isna(value) else float(value)

    latest_close = float(close.iloc[-1])
    latest_sma20 = _last_or_none(sma20)
    latest_sma50 = _last_or_none(sma50)
    latest_sma200 = _last_or_none(sma200)
    latest_rsi14 = _last_or_none(rsi14)
    latest_atr14 = _last_or_none(atr14)

    return {
        "latest_close": latest_close,
        "52w_high": float(close.max()),
        "52w_low": float(close.min()),
        "sma20": latest_sma20,
        "sma50": latest_sma50,
        "sma200": latest_sma200,
        "rsi14": latest_rsi14,
        "atr14": latest_atr14,
        "above_sma20": (latest_sma20 is not None) and latest_close > latest_sma20,
        "above_sma50": (latest_sma50 is not None) and latest_close > latest_sma50,
        "above_sma200": (latest_sma200 is not None) and latest_close > latest_sma200,
    }


async def get_technical_indicators(symbol: str, exchange: Exchange = "NSE", period: str = "1y") -> dict:
    yahoo_symbol = to_yahoo_symbol(symbol, exchange)

    def _fetch() -> pd.DataFrame:
        ticker = yf.Ticker(yahoo_symbol)
        return ticker.history(period=period, interval="1d")

    history = await asyncio.to_thread(_fetch)
    if history.empty:
        raise NoPriceDataError(
            f"No price history found for '{yahoo_symbol}'. The symbol may be listed on a "
            f"different exchange (try exchange='BSE' instead of '{exchange}')."
        )

    indicators = _compute(history)
    return {"symbol": symbol.upper(), "yahoo_symbol": yahoo_symbol, "exchange": exchange, **indicators}
