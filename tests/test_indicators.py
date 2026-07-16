import pandas as pd

from screener_mcp_pro.technicals.indicators import _atr, _compute, _rsi


def _fake_history(n: int = 260, start: float = 100.0) -> pd.DataFrame:
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    close = pd.Series([start + i * 0.5 for i in range(n)], index=dates)
    high = close + 1
    low = close - 1
    return pd.DataFrame({"High": high, "Low": low, "Close": close})


def test_rsi_is_bounded():
    history = _fake_history()
    rsi = _rsi(history["Close"])
    valid = rsi.dropna()
    assert (valid >= 0).all() and (valid <= 100).all()


def test_rsi_high_for_strict_uptrend():
    # A strictly increasing series should have RSI approaching 100.
    history = _fake_history()
    rsi = _rsi(history["Close"])
    assert rsi.dropna().iloc[-1] > 90


def test_atr_is_nonnegative():
    history = _fake_history()
    atr = _atr(history)
    assert (atr.dropna() >= 0).all()


def test_compute_returns_expected_keys_and_flags():
    history = _fake_history()
    result = _compute(history)
    for key in ("latest_close", "52w_high", "52w_low", "sma20", "sma50", "sma200", "rsi14", "atr14"):
        assert key in result
    # Strictly increasing price should be above all its own moving averages.
    assert result["above_sma20"] is True
    assert result["above_sma50"] is True
    assert result["above_sma200"] is True


def test_compute_handles_short_history_without_crashing():
    history = _fake_history(n=10)
    result = _compute(history)
    assert result["sma200"] is None
    assert result["sma50"] is None
