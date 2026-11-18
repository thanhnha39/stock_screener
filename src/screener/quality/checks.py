"""Kiem tra chat luong du lieu ngay. Tra ve (du_lieu_sach, bang_van_de). Khong am tham sua gia tri: moi bo/gan co deu co ly do."""
from __future__ import annotations
import numpy as np
import pandas as pd


def check_daily(df: pd.DataFrame, tol: float = 0.001):
    issues = []
    d = df.copy()

    def flag(mask, kind, drop):
        nonlocal d
        for _, r in d[mask].iterrows():
            issues.append(dict(symbol=r["symbol"], trade_date=r["trade_date"], kind=kind, detail="loai" if drop else "gan co"))
        if drop:
            d = d[~mask]

    dup = d.duplicated(["symbol", "trade_date", "source"], keep="last")
    flag(dup, "duplicate", True)
    bad_px = d[["close", "open", "high", "low"]].le(0).any(axis=1) | d["close"].isna()
    flag(bad_px, "non_positive_or_missing_price", True)
    flag((d["volume"].fillna(0) < 0) | (d["value"].fillna(0) < 0), "negative_volume_or_value", True)
    flag(d["high"] < d["low"], "high_below_low", True)
    lim = (d["ceiling_price"].gt(0) & d["floor_price"].gt(0)) & ((d["close"] > d["ceiling_price"] * (1 + tol)) | (d["close"] < d["floor_price"] * (1 - tol)))
    flag(lim, "close_outside_price_limits", False)
    flag(d["f_missing"].fillna(0).astype(int) == 1, "foreign_fields_missing_or_zero", False)
    return d.reset_index(drop=True), pd.DataFrame(issues, columns=["symbol", "trade_date", "kind", "detail"])


def coverage(df: pd.DataFrame, trading_days: list[str]) -> pd.DataFrame:
    """Ty le ngay co du lieu cua tung ma so voi lich giao dich (suy ra tu index_daily)."""
    n = max(len(trading_days), 1)
    have = df[df["trade_date"].isin(trading_days)].groupby("symbol")["trade_date"].nunique()
    return pd.DataFrame({"n_days": have, "coverage": have / n}).reset_index()


def cross_source_diff(df: pd.DataFrame, a: str = "ssi", b: str = "neo", col: str = "close") -> pd.DataFrame:
    """Doi chieu cheo hai nguon tren cung (ma, ngay): chenh lech tuong doi (bps)."""
    x = df[df["source"] == a][["symbol", "trade_date", col]].rename(columns={col: a})
    y = df[df["source"] == b][["symbol", "trade_date", col]].rename(columns={col: b})
    m = x.merge(y, on=["symbol", "trade_date"])
    m["diff_bps"] = (m[a] - m[b]).abs() / m[a].replace(0, np.nan) * 1e4
    return m
