"""Forward return windows for SPEC v1.1, with unadjusted-price event flags."""
from __future__ import annotations

import numpy as np
import pandas as pd


LIMITS = {"HOSE": .07, "HNX": .10, "UPCOM": .15}


def forward_windows(panel: pd.DataFrame, calendar: list[str], horizon: int,
                    tolerance: float = .005) -> pd.DataFrame:
    """Use t+1 to t+1+h; flag every event in that interval.

    Scores at t must never use the event flag. The flag is an evaluation-only
    exclusion applied after the scoring cross section has been frozen.
    """
    if horizon < 1:
        raise ValueError("horizon must be positive")
    parts = []
    for symbol, stock in panel.groupby("symbol", sort=False):
        stock = stock.drop_duplicates("trade_date", keep="last").set_index("trade_date").reindex(calendar)
        close = pd.to_numeric(stock["close"], errors="coerce")
        exchange = stock["exchange"].dropna().iloc[0] if stock["exchange"].notna().any() else None
        limit = LIMITS.get(exchange, np.nan)
        daily = close.pct_change(fill_method=None)
        event = daily.abs().gt(limit + tolerance).fillna(False)
        # Shift by one so event on the scoring date is not counted as a future event.
        future_event = pd.concat([event.shift(-k).fillna(False) for k in range(1, horizon + 2)], axis=1).any(axis=1)
        start, end = close.shift(-1), close.shift(-(horizon + 1))
        parts.append(pd.DataFrame({
            "symbol": symbol, "trade_date": calendar, "exchange": exchange,
            "future_return": (end / start - 1).values,
            "future_price_event": future_event.values,
            "missing_future_price": (start.isna() | end.isna()).values,
        }))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def clean_forward_windows(windows: pd.DataFrame) -> pd.DataFrame:
    result = windows.copy()
    result.loc[result["future_price_event"] | result["missing_future_price"], "future_return"] = np.nan
    return result
