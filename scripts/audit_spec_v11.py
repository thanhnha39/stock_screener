"""Pre-evaluation audit of unadjusted prices and foreign value scale."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd


def main() -> None:
    conn = sqlite3.connect("data/screener.db")
    try:
        d = pd.read_sql_query("""SELECT d.symbol,d.trade_date,d.close,d.close_adj,d.ref_price,d.value,
            d.deal_val,d.f_net_val,d.f_missing,s.exchange FROM daily_stock d
            JOIN symbols s ON s.ticker=d.symbol WHERE d.source='ssi'
            ORDER BY d.symbol,d.trade_date""", conn)
        payload = conn.execute("SELECT payload FROM raw_responses WHERE source='ssi' AND n_rows>0 ORDER BY id DESC LIMIT 1").fetchone()
        keys = list(json.loads(payload[0])[0]) if payload else []
    finally:
        conn.close()
    d["previous_close"] = d.groupby("symbol")["close"].shift()
    d["raw_return"] = d["close"] / d["previous_close"] - 1
    limits = d["exchange"].map({"HOSE": .07, "HNX": .10, "UPCOM": .15})
    d["limit_breach"] = d["raw_return"].abs() > limits + .005
    d["ref_gap"] = (d["ref_price"] / d["previous_close"] - 1).abs() > .005
    d["anomaly"] = d["limit_breach"] | d["ref_gap"]
    base = d[d["previous_close"].gt(0)].copy()
    summary = base.groupby("exchange").agg(rows=("symbol", "size"), breaches=("limit_breach", "sum"), ref_gaps=("ref_gap", "sum"), reference_rows=("ref_price", "count"))
    summary["ordinary_ref_equals_prev_pct"] = base[~base["anomaly"]].groupby("exchange").apply(lambda x: (x["ref_price"] / x["previous_close"] - 1).abs().le(.005).mean() * 100, include_groups=False)
    print("raw keys", keys)
    print("close_adj populated", d["close_adj"].notna().sum(), "ref_price populated", d["ref_price"].notna().sum())
    print(summary.to_string())
    eligible = pd.read_csv("reports/dq_scores_latest.csv", usecols=["symbol", "trade_date", "eligible"], low_memory=False)
    eligible = eligible[eligible["eligible"] == True]
    inspected = d.merge(eligible[["symbol", "trade_date"]], on=["symbol", "trade_date"], how="inner")
    print("eligible price anomaly rows", int(inspected["anomaly"].sum()))
    foreign = pd.read_csv("reports/dq_scores_latest.csv", usecols=["symbol", "trade_date", "exchange", "eligible", "fnet_10"], low_memory=False)
    foreign = foreign[foreign["eligible"] == True]
    print("abs fnet_10 percentiles", foreign["fnet_10"].abs().quantile([.5,.9,.99,.999]).to_dict())
    print("abs fnet_10 >=5", int(foreign["fnet_10"].abs().ge(5).sum()))
    Path("reports").mkdir(exist_ok=True)
    d.loc[d["anomaly"], ["symbol", "exchange", "trade_date", "previous_close", "close", "ref_price", "raw_return", "limit_breach", "ref_gap"]].to_csv("reports/price_event_candidates.csv", index=False)
    foreign.loc[foreign["fnet_10"].abs().ge(5)].to_csv("reports/foreign_extremes.csv", index=False)


if __name__ == "__main__":
    main()
