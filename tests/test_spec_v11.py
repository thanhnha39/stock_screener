import numpy as np
import pandas as pd

from screener.factors.spec_v1 import compute_spec_factors
from screener.validation.spec_v11 import clean_forward_windows, forward_windows


def test_future_event_excluded_without_changing_past_factor():
    dates = pd.date_range("2024-01-01", periods=35, freq="B").strftime("%Y-%m-%d").tolist()
    base = pd.DataFrame({"symbol": "AAA", "exchange": "HOSE", "trade_date": dates,
                         "close": 100., "open": 100., "high": 101., "low": 99.,
                         "volume": 1000., "value": 10e9, "deal_val": 0.,
                         "f_missing": 0, "f_net_val": 0., "ref_price": np.nan})
    changed = base.copy()
    changed.loc[30, ["close", "high"]] = [70., 101.]
    idx = {"HOSE": pd.Series(100., index=dates)}
    a = compute_spec_factors(base, idx, dates, {})
    b = compute_spec_factors(changed, idx, dates, {})
    pd.testing.assert_frame_equal(a.iloc[:30], b.iloc[:30])
    flagged = forward_windows(changed, dates, 5)
    assert flagged.loc[24, "future_price_event"]
    assert pd.isna(clean_forward_windows(flagged).loc[24, "future_return"])
