import pandas as pd
from screener.ingest.normalize import normalize_stock_row, normalize_index_row
from screener.quality.checks import check_daily

RAW = {"TradingDate": "19/07/2023", "Symbol": "vcb", "RefPrice": "20150", "CeilingPrice": "21550", "FloorPrice": "18750",
       "OpenPrice": "20950", "HighestPrice": "20950", "LowestPrice": "20000", "ClosePrice": "20000", "ClosePriceAdjusted": "17392",
       "TotalMatchVol": "18,900", "TotalMatchVal": "380230000", "ForeignBuyVolTotal": "100", "ForeignSellVolTotal": "40",
       "ForeignBuyValTotal": "2000000", "Toreignsellvaltotal": "800000", "TotalBuyTradeVol": "5000", "TotalSellTradeVol": "3000"}


def test_normalize_aliases_typo_and_numbers():
    r = normalize_stock_row(RAW, "ssi", "backfill", "t")
    assert r["symbol"] == "VCB" and r["trade_date"] == "2023-07-19"
    assert r["volume"] == 18900 and r["close_adj"] == 17392
    assert r["f_sell_val"] == 800000            # loi chinh ta 'Toreign...' van doc duoc
    assert r["f_net_val"] == 1200000 and r["f_net_vol"] == 60     # tu tinh khi API khong tra
    assert r["buy_trade_vol"] == 5000 and r["f_missing"] == 0


def test_foreign_zero_is_missing_not_zero():
    raw = {**RAW, "ForeignBuyVolTotal": "0", "ForeignSellVolTotal": "0", "ForeignBuyValTotal": "0", "Toreignsellvaltotal": "0"}
    assert normalize_stock_row(raw, "ssi", "x", "t")["f_missing"] == 1
    assert normalize_stock_row(raw, "ssi", "x", "t", foreign_zero_missing=False)["f_missing"] == 0
    assert normalize_stock_row({**raw, "TotalMatchVol": "0"}, "ssi", "x", "t")["f_missing"] == 0   # khong giao dich -> khong ket luan thieu


def test_bad_rows_return_none():
    assert normalize_stock_row({"Symbol": "X"}, "ssi", "x", "t") is None
    assert normalize_stock_row({"TradingDate": "garbage", "Symbol": "X"}, "ssi", "x", "t") is None


def test_index_row():
    r = normalize_index_row({"IndexId": "VN30", "IndexValue": "1238.7", "TradingDate": "14/08/2023", "Advances": "21", "Ceilings": "2"}, "VN30", "ssi", "d", "t")
    assert r["index_id"] == "VN30" and r["advances"] == 21 and r["ceilings"] == 2


def test_quality_drops_and_flags():
    base = normalize_stock_row(RAW, "ssi", "b", "t")
    rows = [base, {**base}, {**base, "trade_date": "2023-07-20", "close": -1.0}, {**base, "trade_date": "2023-07-21", "close": 99999.0},
            {**base, "trade_date": "2023-07-24", "high": 1.0, "low": 5.0}]
    clean, issues = check_daily(pd.DataFrame(rows))
    kinds = set(issues["kind"])
    assert {"duplicate", "non_positive_or_missing_price", "close_outside_price_limits", "high_below_low"} <= kinds
    assert "2023-07-20" not in set(clean["trade_date"]) and "2023-07-21" in set(clean["trade_date"])   # ngoai bien: gan co, khong xoa
