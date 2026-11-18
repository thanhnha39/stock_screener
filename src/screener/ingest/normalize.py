"""Chuan hoa dong THO (SSI/NEO) -> ten truong chung. Doc ten truong khong phan biet hoa/thuong,
chiu duoc loi chinh ta trong tai lieu (vd 'Toreignsellvaltotal', 'Netforeivol')."""
from __future__ import annotations
import math
from typing import Optional
from ..timeutil import parse_date

# ten chung -> cac ten co the co (viet thuong)
ALIASES = {
    "ref_price": ["refprice"], "ceiling_price": ["ceilingprice", "ceiling"], "floor_price": ["floorprice", "floor"],
    "open": ["openprice", "open"], "high": ["highestprice", "high"], "low": ["lowestprice", "low"],
    "close": ["closeprice", "close"], "close_adj": ["closepriceadjusted", "closeadjusted"], "avg_price": ["averageprice", "average"],
    "volume": ["totalmatchvol", "totalmatch", "volume"], "value": ["totalmatchval", "totalmatchvalue", "value"],
    "deal_vol": ["totaldealvol", "totaldeal"], "deal_val": ["totaldealval", "totaldealvalue"],
    "f_buy_vol": ["foreignbuyvoltotal", "totalforeignbuy", "foreignbuyvol"],
    "f_sell_vol": ["foreignsellvoltotal", "totalforeignsell", "foreignsellvol"],
    "f_buy_val": ["foreignbuyvaltotal", "totalforeignbuyvalue", "foreignbuyval"],
    "f_sell_val": ["foreignsellvaltotal", "totalforeignsellvalue", "toreignsellvaltotal", "foreignsellval"],   # tai lieu SSI co loi chinh ta 'Toreign'
    "f_net_vol": ["netbuysellvol", "netforeivol", "netforeignvol"],
    "f_net_val": ["netbuysellval", "netforeignval"],
    "f_room": ["foreigncurrentroom", "remainforeignroom"],
    # !!! NGHIA CHINH XAC cua 4 truong sau CAN XAC MINH (lenh dat hay lenh khop?) - xem docs/api_probe
    "buy_trades": ["totalbuytrade", "totalbuy"], "buy_trade_vol": ["totalbuytradevol"],
    "sell_trades": ["totalselltrade", "totalsell"], "sell_trade_vol": ["totalselltradevol"],
    "total_traded_vol": ["totaltradedvol"], "total_traded_val": ["totaltradedvalue", "totaltradedval"],
}
SYMBOL_KEYS = ["symbol", "stocksymbol", "isin", "ticker"]
DATE_KEYS = ["tradingdate", "date"]
FOREIGN_FIELDS = ["f_buy_vol", "f_sell_vol", "f_buy_val", "f_sell_val"]

# TODO(NEO): bo sung alias theo tai lieu NEO sau khi chup mau phan hoi that
NEO_ALIASES: dict = {}


def _num(x) -> Optional[float]:
    if x is None or x == "":
        return None
    try:
        v = float(str(x).replace(",", ""))
    except ValueError:
        return None
    return None if math.isnan(v) or math.isinf(v) else v


def _pick(lower: dict, keys):
    for k in keys:
        if k in lower and lower[k] not in (None, ""):
            return lower[k]
    return None


def normalize_stock_row(raw: dict, source: str, mode: str, collected_at: str, foreign_zero_missing: bool = True) -> Optional[dict]:
    lower = {str(k).lower(): v for k, v in raw.items()}
    sym = _pick(lower, SYMBOL_KEYS)
    d = parse_date(_pick(lower, DATE_KEYS))
    if not sym or d is None:
        return None
    aliases = {**ALIASES, **NEO_ALIASES} if source == "neo" else ALIASES
    out = {"symbol": str(sym).upper(), "trade_date": d.isoformat(), "source": source}
    for name, keys in aliases.items():
        out[name] = _num(_pick(lower, keys))
    # tinh gia tri rong neu API khong tra
    if out.get("f_net_val") is None and out.get("f_buy_val") is not None and out.get("f_sell_val") is not None:
        out["f_net_val"] = out["f_buy_val"] - out["f_sell_val"]
    if out.get("f_net_vol") is None and out.get("f_buy_vol") is not None and out.get("f_sell_vol") is not None:
        out["f_net_vol"] = out["f_buy_vol"] - out["f_sell_vol"]
    # THIEU != 0: moi truong NN deu 0/None trong khi co giao dich -> gan co thieu
    fvals = [out.get(f) for f in FOREIGN_FIELDS]
    all_zero = all(v in (None, 0.0) for v in fvals)
    out["f_missing"] = int(foreign_zero_missing and all_zero and (out.get("volume") or 0) > 0)
    out["collection_mode"], out["collected_at"] = mode, collected_at
    return out


INDEX_ALIASES = {
    "index_value": ["indexvalue", "close"], "change": ["change", "pricechange"], "ratio_change": ["ratiochange", "pricechangepercentage"],
    "total_match_vol": ["totalmatchvol", "totalmatch"], "total_match_val": ["totalmatchval", "totalmatchvalue"],
    "advances": ["advances"], "declines": ["declines"], "no_changes": ["nochanges"],
    "ceilings": ["ceilings", "ceiling"], "floors": ["floors", "floor"],
}


def normalize_index_row(raw: dict, index_id: str, source: str, mode: str, collected_at: str) -> Optional[dict]:
    lower = {str(k).lower(): v for k, v in raw.items()}
    d = parse_date(_pick(lower, DATE_KEYS))
    if d is None:
        return None
    out = {"index_id": str(_pick(lower, ["indexid", "indexcode"]) or index_id).upper(), "trade_date": d.isoformat(), "source": source}
    for name, keys in INDEX_ALIASES.items():
        out[name] = _num(_pick(lower, keys))
    out["collection_mode"], out["collected_at"] = mode, collected_at
    return out
