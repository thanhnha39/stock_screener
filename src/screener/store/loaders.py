from __future__ import annotations
import pandas as pd
from .db import Database

SOURCE_PRIORITY = ["ssi", "neo"]


def load_panel(db: Database, prefer=SOURCE_PRIORITY) -> pd.DataFrame:
    """Moi (ma, ngay) lay 1 dong: uu tien nguon chinh, thieu thi dung backup. Gan so co phieu niem yet."""
    # Index mirrors use source='ssi_index' and must not enter stock scoring.
    df = db.query("SELECT * FROM daily_stock WHERE source <> 'ssi_index'")
    if df.empty:
        return df
    rank = {s: i for i, s in enumerate(prefer)}
    df["_r"] = df["source"].map(rank).fillna(99)
    df = df.sort_values(["symbol", "trade_date", "_r"]).drop_duplicates(["symbol", "trade_date"], keep="first").drop(columns="_r")
    uni = db.query("SELECT ticker AS symbol, exchange, sector, status, listed_shares FROM symbols ORDER BY asof_date")
    if len(uni):
        df = df.merge(uni.drop_duplicates("symbol", keep="last"), on="symbol", how="left")
    else:
        df["listed_shares"] = None
    return df.sort_values(["symbol", "trade_date"]).reset_index(drop=True)


def load_index(db: Database, index_id: str = "VNINDEX") -> pd.Series:
    df = db.query("SELECT trade_date, index_value, source FROM index_daily WHERE index_id=? ORDER BY trade_date", (index_id,))
    if df.empty:
        return pd.Series(dtype=float)
    df = df.sort_values(["trade_date", "source"]).drop_duplicates("trade_date", keep="first")
    return df.set_index("trade_date")["index_value"].astype(float)
