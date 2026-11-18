"""Frontend Streamlit: Bo loc co phieu thong minh.  Chay: streamlit run app/dashboard.py   (can backend: uvicorn screener.api.main:app)"""
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

API = os.getenv("SCREENER_API_URL", "http://127.0.0.1:8000")
GROUPS = {"momentum": "Động lượng", "liquidity": "Thanh khoản", "foreign": "Dòng tiền NN", "supply_demand": "Cung–cầu"}
st.set_page_config(page_title="Bộ lọc cổ phiếu thông minh", layout="wide")

st.title("VN-QuantScreener — Hệ thống Sàng lọc & Xếp hạng Cổ phiếu Đa yếu tố Thị trường Việt Nam")
st.caption("Mục tiêu: hỗ trợ sinh viên tài chính, nhà nghiên cứu và nhà đầu tư cá nhân sàng lọc cổ phiếu phổ thông trên HOSE, HNX, UPCOM bằng dữ liệu cuối ngày (EOD).")


def get(path, **params):
    r = requests.get(f"{API}{path}", params={k: v for k, v in params.items() if v is not None}, timeout=10)
    r.raise_for_status()
    return r.json()


# ---------- Header + trạng thái dữ liệu ----------
try:
    health = get("/health")
except Exception as e:
    st.error(f"Không kết nối được backend ({e}). Chạy `uvicorn screener.api.main:app --port 8000` rồi tải lại trang.")
    st.stop()

if any(s["source"] == "sim" for s in health.get("sources", [])):
    st.warning("ĐANG DÙNG DỮ LIỆU MÔ PHỎNG – kết quả không phản ánh thị trường thật.")
state = health["state"]
badge = {"OK": "🟢 Dữ liệu mới", "STALE": "🟠 Dữ liệu cũ", "NO_DATA": "⚪ Chưa có dữ liệu"}.get(state, state)
c1, c2, c3 = st.columns(3)
c1.metric("Trạng thái", badge)
c2.metric("Phiên dữ liệu mới nhất", health.get("latest_trade_date") or "—")
c3.metric("Thu lần cuối", (health.get("last_collected_at") or "—")[:19])
if state == "STALE":
    st.warning("Dữ liệu đã cũ hơn bình thường (quá cuối tuần/lễ). Hãy kiểm tra tab 'Dữ liệu & nguồn'.")
if state == "NO_DATA" or not health.get("latest_scored_date"):
    st.info("Chưa có điểm số cho phiên mới. Chạy scripts/compute_scores.py sau khi thu EOD.")
    st.stop()

# ---------- Sidebar: bộ lọc & trọng số ----------
st.sidebar.header("Trọng số nhóm yếu tố")
w = {g: st.sidebar.slider(label, 0.0, 1.0, 0.25, 0.05) for g, label in GROUPS.items()}
st.sidebar.header("Bộ lọc")
exchange_filter = st.sidebar.selectbox("Sàn giao dịch", ["Tất cả", "HOSE", "HNX", "UPCOM"])
min_val_bn = st.sidebar.number_input("GTGD TB 20 phiên tối thiểu (tỷ đồng)", 0.0, 1000.0, 5.0, 0.5)
min_hist = st.sidebar.number_input("Số phiên lịch sử tối thiểu", 0, 500, 25, 5)
top_n = st.sidebar.slider("Số mã hiển thị", 5, 100, 30)
if sum(w.values()) == 0:
    st.sidebar.error("Tổng trọng số phải > 0"); st.stop()
try:
    rk = get("/rank", w_momentum=w["momentum"], w_liquidity=w["liquidity"], w_foreign=w["foreign"], w_supply_demand=w["supply_demand"],
             min_value=min_val_bn * 1e9, min_history=int(min_hist), exchange=None if exchange_filter == "Tất cả" else exchange_filter,
             top=2000, include_excluded=True)
except Exception as e:
    st.error(f"Lỗi tải xếp hạng: {e}"); st.stop()
df = pd.DataFrame(rk["data"])
ranked, excluded = df[df["rank"].notna()].copy(), df[df["rank"].isna()]

# KPI rubric: quy mo thi truong, dong thuan dong tien, va thanh khoan Top 20%.
if len(ranked):
    ranked["pct"] = ranked["score"].rank(method="average", pct=True) * 100
    top20 = ranked[ranked["pct"] >= 80]
    high10 = ranked[ranked["pct"] >= 90]
    exchange_mix = ranked["exchange"].value_counts(normalize=True).mul(100).round(1).to_dict() if "exchange" in ranked else {}
    mix_text = ", ".join(f"{k} {v:.1f}%" for k, v in exchange_mix.items()) or "chua co du lieu san"
    foreign_available = ranked["s_foreign"].notna().mean() * 100 if "s_foreign" in ranked else float("nan")
    avg_val = top20["avg_value_20d"].mean() / 1e9 if "avg_value_20d" in top20 else float("nan")
    avg_ret = top20["ret_20"].mean() * 100 if "ret_20" in top20 else float("nan")
else:
    top20 = high10 = ranked
    mix_text = "chua co du lieu"
    foreign_available = avg_val = avg_ret = float("nan")

kpi_a, kpi_b, kpi_c = st.columns(3)
kpi_a.metric("Quy mo du dieu kien E_t", f"{len(ranked)}/{len(df)} ({len(ranked) / len(df) * 100:.1f}%)" if len(df) else "0/0")
kpi_a.caption(f"Phan bo 3 san: {mix_text}")
kpi_b.metric("Dong thuan dong tien", f"{len(high10) / len(ranked) * 100:.1f}% Top 10" if len(ranked) else "—")
kpi_b.caption(f"Che do 4G/proxy co du lieu ngoai: {foreign_available:.1f}%" if pd.notna(foreign_available) else "Chua co cot regime tu backend")
kpi_c.metric("Thanh khoan Top 20%", f"{avg_val:.2f} ty/phien" if pd.notna(avg_val) else "—")
kpi_c.caption(f"Loi suat TB 20 phien: {avg_ret:+.2f}%" if pd.notna(avg_ret) else "Backend chua tra avg_value_20d/ret_20")

# ---------- KPI tổng hợp ----------
val = {s["horizon"]: s for s in (get("/validation").get("ic_summary") or [])}
k1, k2, k3, k4 = st.columns(4)
k1.metric("Mã được xếp hạng", len(ranked))
k2.metric("Mã bị loại (bộ lọc/thiếu dữ liệu)", len(excluded))
k3.metric("IC trung bình (5 phiên)", f"{val[5]['mean_ic']:+.3f}" if 5 in val and "mean_ic" in val[5] else "—")
k4.metric("Mã đứng đầu", ranked.iloc[0]["symbol"] if len(ranked) else "—")

t1, t2, t3, t4, t5 = st.tabs(["🏆 Xếp hạng", "📊 Phân tích", "🔍 Chi tiết mã", "✅ Kiểm chứng", "🔌 Dữ liệu & nguồn"])

with t1:
    show = ranked.head(top_n)
    st.dataframe(show[["rank", "symbol", "score", "s_momentum", "s_liquidity", "s_foreign", "s_supply_demand", "n_groups", "explanation"]]
                 .rename(columns={"rank": "Hạng", "symbol": "Mã", "score": "Điểm", "s_momentum": "Động lượng", "s_liquidity": "Thanh khoản",
                                  "s_foreign": "NN", "s_supply_demand": "Cung–cầu", "n_groups": "Số nhóm", "explanation": "Giải thích"}),
                 width="stretch", hide_index=True)
    if len(excluded):
        with st.expander(f"{len(excluded)} mã bị loại"):
            st.dataframe(excluded[["symbol", "excluded_reason"]], hide_index=True)

with t2:   # trực quan hoá 1: cột chồng đóng góp; 2: tán xạ
    cc = ranked.head(15).melt(id_vars="symbol", value_vars=[f"c_{g}" for g in GROUPS], var_name="g", value_name="đóng góp")
    cc["g"] = cc["g"].str[2:].map(GROUPS)
    st.plotly_chart(px.bar(cc, x="symbol", y="đóng góp", color="g", title="Đóng góp từng nhóm vào điểm tổng (Top 15)"), width="stretch")
    st.plotly_chart(px.scatter(ranked, x="s_momentum", y="s_liquidity", color="score", hover_name="symbol",
                               title="Động lượng vs Thanh khoản (điểm nhóm)", color_continuous_scale="Viridis"), width="stretch")

with t3:
    sym = st.selectbox("Chọn mã", ranked["symbol"].tolist() or [""])
    if sym:
        d = get(f"/stock/{sym}")
        p = pd.DataFrame(d["prices"]); sc = pd.DataFrame(d["scores"])
        fig = go.Figure(go.Scatter(x=p["trade_date"], y=p["close_adj"].fillna(p["close"]), name="Giá (điều chỉnh)"))
        fig.update_layout(title=f"{sym} – giá đóng cửa", height=320)
        st.plotly_chart(fig, width="stretch")
        if len(sc):
            st.plotly_chart(px.line(sc.dropna(subset=["rank"]), x="trade_date", y="rank", title="Thứ hạng theo thời gian (1 = tốt nhất)").update_yaxes(autorange="reversed"), width="stretch")
            st.write(sc.sort_values("trade_date").iloc[-1]["explanation"])
        fl = pd.DataFrame(d["latest_factors"])
        if len(fl):
            st.dataframe(fl.rename(columns={"factor": "Yếu tố", "value": "Giá trị"}), hide_index=True)

with t4:
    v = get("/validation")
    st.write("**IC** = tương quan hạng (Spearman) giữa điểm hôm nay và lợi suất N phiên sau. t Newey–West hiệu chỉnh chồng lấn.")
    st.dataframe(pd.DataFrame(v.get("ic_summary") or []), hide_index=True)
    ic = pd.DataFrame(v.get("ic_daily") or [])
    if {"trade_date", "ic"}.issubset(ic.columns) and not ic.empty:
        if "horizon" not in ic.columns:
            summary = v.get("ic_summary") or []
            ic["horizon"] = summary[0].get("horizon", 5) if summary else 5
        ic = ic.sort_values("trade_date")
        ic["ic"] = pd.to_numeric(ic["ic"], errors="coerce")
        ic["IC tích lũy"] = ic.groupby("horizon")["ic"].cumsum()
        st.plotly_chart(px.line(ic, x="trade_date", y="IC tích lũy", color="horizon", title="IC tích lũy theo horizon"), width="stretch")
    else:
        st.info("Chưa có chuỗi IC theo ngày để hiển thị.")
    q = (v.get("quantiles") or {}).get("5")
    if q:
        st.plotly_chart(px.bar(pd.DataFrame(q), x="quantile", y="mean_fwd", title="Lợi suất TB 5 phiên sau theo nhóm điểm (1=thấp, 5=cao) – chẩn đoán, KHÔNG phải kết quả đầu tư"), width="stretch")
    st.write("**Độ nhạy theo trọng số**"); st.dataframe(pd.DataFrame(v.get("weight_sensitivity") or []), hide_index=True)
    st.caption(f"Độ ổn định thứ hạng giữa hai phiên liên tiếp: {v.get('rank_stability')}")

with t5:
    qd = get("/quality")
    st.write("**Nguồn dữ liệu trong kho**"); st.dataframe(pd.DataFrame(health["sources"]), hide_index=True)
    st.write("**Nhật ký thu thập**"); st.dataframe(pd.DataFrame(qd["collection"]), hide_index=True)
    st.write("**Bản ghi bị loại/gắn cờ**"); st.dataframe(pd.DataFrame(qd["issues"]), hide_index=True)
    st.write("**Sự kiện chuyển sang nguồn dự phòng / lỗi**"); st.dataframe(pd.DataFrame(qd["fallback_events"]), hide_index=True)
    m = get("/methodology")
    with st.expander("Phương pháp & giới hạn"):
        for x in m["method"]: st.write("• " + x)
        st.markdown("**Giới hạn**")
        for x in m["limitations"]: st.write("• " + x)
st.info(health.get("disclaimer") or "Công cụ phân tích học thuật, không phải khuyến nghị đầu tư.")
