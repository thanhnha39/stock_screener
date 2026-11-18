"""Audit M0 cho SPEC v1, khong goi mang."""
from __future__ import annotations

from pathlib import Path

import _common  # noqa: E402


def main() -> None:
    settings = _common.get_settings()
    db = _common.get_db(settings)
    try:
        lines: list[str] = ["# Data audit M0 — SPEC v1", "", "## Database", "", f"- File: `{db.path}`"]
        tables = db.query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")["name"].tolist()
        lines.append(f"- Tables: {', '.join(tables)}")
        symbols = db.query("SELECT * FROM symbols")
        lines += ["", "## Universe", "", f"- Số mã: **{len(symbols)}**", "", "```", symbols.groupby("exchange").size().to_string(), "```"]
        lines.append(f"- Có ngành: {int(symbols['sector'].notna().sum())}/{len(symbols)}")
        lines.append(f"- Mã active: {int((symbols['status'].str.lower() == 'active').sum())}/{len(symbols)}")
        stock = db.query("SELECT * FROM daily_stock WHERE source <> 'ssi_index'")
        indices = db.query("SELECT * FROM index_daily")
        lines += ["", "## Daily stock / calendar", "", f"- Số dòng cổ phiếu: **{len(stock):,}**", f"- Số mã có dòng: **{stock['symbol'].nunique()}**", f"- Ngày: **{stock['trade_date'].min()} → {stock['trade_date'].max()}** ({stock['trade_date'].nunique()} phiên)", f"- Dòng index_daily: **{len(indices):,}**", "- Chỉ số:"]
        for index_id, g in indices.groupby("index_id"):
            lines.append(f"  - `{index_id}`: {len(g)} phiên ({g.trade_date.min()} → {g.trade_date.max()})")
        lines += ["", "## Field compatibility", "", f"- `close_adj` có dữ liệu: {int(stock['close_adj'].notna().sum())}/{len(stock)}", f"- `ref_price` có dữ liệu: {int(stock['ref_price'].notna().sum())}/{len(stock)}", f"- `close` hợp lệ: {int((stock['close'] > 0).sum())}/{len(stock)}", f"- `value` min/median/max: {stock['value'].min():,.0f} / {stock['value'].median():,.0f} / {stock['value'].max():,.0f} VND", "- Order-book fields `totalBidQtty`/`totalOfferQtty`: không có trong raw SSI v3 probe; dùng proxy OHLC."]
        history = db.query("SELECT CASE WHEN n>=60 THEN '>=60' WHEN n>=30 THEN '30-59' WHEN n>=25 THEN '25-29' WHEN n>=20 THEN '20-24' ELSE '<20' END bucket, COUNT(*) symbols FROM (SELECT symbol, COUNT(DISTINCT trade_date) n FROM daily_stock WHERE source <> 'ssi_index' GROUP BY symbol) GROUP BY bucket ORDER BY bucket")
        lines += ["", "## History coverage", "", "```", history.to_string(index=False), "```"]
        four = db.query("SELECT symbol, f_missing, COUNT(*) AS days FROM daily_stock WHERE symbol IN ('VCB','FPT','HPG','MWG') AND source <> 'ssi_index' GROUP BY symbol, f_missing ORDER BY symbol, f_missing")
        lines += ["", "## Four-symbol foreign check", "", "```", four.to_string(index=False), "```"]
        lines += ["", "## Decisions required before lock", "", "1. Dùng `close` thay `close_adj` và ghi cờ `price_is_unadjusted=true`.", "2. Dùng `ref_price` nếu có; nếu thiếu, CLV/BP fallback `close[t-1]`.", "3. Dùng proxy `clv_5`/`bp_5`; không tính `order_imb_5` vì SSI v3 không có order book.", "4. `mom_20` chạy ngay; `mom_60` chỉ có dữ liệu khi đủ lịch sử."]
        Path("docs").mkdir(exist_ok=True)
        Path("docs/data_audit.md").write_text("\n".join(lines), encoding="utf-8")
        print("Da tao docs/data_audit.md")
    finally:
        db.close()


if __name__ == "__main__":
    main()
