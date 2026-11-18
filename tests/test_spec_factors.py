import numpy as np
import pandas as pd

from screener.factors.spec_v1 import compute_spec_factors


def panel(n=50):
    dates = pd.date_range("2024-01-01", periods=n, freq="D").strftime("%Y-%m-%d").tolist()
    close = np.linspace(100, 120, n)
    return pd.DataFrame({
        "symbol": "AAA", "exchange": "HOSE", "trade_date": dates,
        "open": close - 0.5, "high": close + 1, "low": close - 1, "close": close,
        "volume": 1000.0, "value": 1e10, "f_net_val": 1e8, "f_missing": 0,
        "ref_price": np.nan,
    })


def test_spec_uses_20_day_factors_and_proxy_supply_demand():
    p = panel()
    result = compute_spec_factors(p, {"HOSE": pd.Series(120.0, index=p.trade_date)}, p.trade_date.tolist(), {})
    row = result.iloc[-1]
    assert "mom_20" in result and "mom_60" not in result
    assert "clv_5" in result and "bp_5" in result and "order_imb_5" not in result
    assert row["mom_20"] > 0 and pd.notna(row["sharpe_20"])


def test_locked_candle_uses_previous_close_fallback():
    p = panel()
    p.loc[10, ["open", "high", "low", "close"]] = 100.0
    result = compute_spec_factors(p, {"HOSE": pd.Series(120.0, index=p.trade_date)}, p.trade_date.tolist(), {})
    assert pd.notna(result.loc[13, "clv_5"])
