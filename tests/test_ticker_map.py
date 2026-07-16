from screener_mcp_pro.technicals.ticker_map import to_yahoo_symbol


def test_nse_default():
    assert to_yahoo_symbol("TCS") == "TCS.NS"


def test_bse_suffix():
    assert to_yahoo_symbol("TCS", "BSE") == "TCS.BO"


def test_lowercase_and_whitespace_normalized():
    assert to_yahoo_symbol(" tcs ") == "TCS.NS"
