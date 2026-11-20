"""Streamlit dashboard for the Vietnamese stock screener."""
import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API = os.getenv("SCREENER_API_URL", "http://127.0.0.1:8000")
GROUPS = {
    "momentum": "Động lượng",
    "liquidity": "Thanh khoản",
    "foreign": "Dòng tiền nước ngoài",
    "supply_demand": "Cung – cầu",
}
EXCHANGES = ["HOSE", "HNX", "UPCOM"]
INDEX_LABELS = {
    "VNINDEX": "VN-Index",
    "VN30": "VN30",
    "HNXINDEX": "HNX-Index",
    "UPCOMINDEX": "UPCoM-Index",
}

st.set_page_config(
    page_title="StockPulse | Xếp hạng cổ phiếu",
    page_icon=":material/monitoring:",
    layout="wide",
)

st.html(
    """
    <style>
      .stockpulse-hero {
        position: relative;
        overflow: hidden;
        padding: 1.65rem 2rem;
        border: 1px solid rgba(255,255,255,.16);
        border-radius: 1.2rem;
        color: #fff;
        background:
          radial-gradient(ellipse at 82% 18%, rgba(52,164,255,.48), transparent 35%),
          linear-gradient(115deg, #102b57 0%, #124b91 58%, #0879b8 100%);
        box-shadow: 0 14px 36px rgba(20, 72, 140, .16);
      }
      .stockpulse-hero::after {
        position: absolute;
        right: 4%;
        bottom: -3.2rem;
        width: 17rem;
        height: 7rem;
        border: 1px solid rgba(255,255,255,.18);
        border-radius: 50%;
        content: "";
        transform: rotate(-17deg);
      }
      .stockpulse-hero .eyebrow {
        margin: 0 0 .45rem;
        color: #b7dcff;
        font-size: .76rem;
        font-weight: 700;
        letter-spacing: .12em;
        text-transform: uppercase;
      }
      .stockpulse-hero h2 {
        margin: 0;
        color: #fff;
        font-size: clamp(1.55rem, 3vw, 2.25rem);
        font-weight: 750;
      }
      .stockpulse-hero p {
        max-width: 40rem;
        margin: .55rem 0 0;
        color: #e0efff;
        font-size: .98rem;
      }
    </style>
    <section class="stockpulse-hero">
      <p class="eyebrow">StockPulse · Thị trường EOD</p>
      <h2>Bộ lọc cổ phiếu thông minh</h2>
      <p>Xếp hạng từ dữ liệu cuối ngày, cùng độ phủ dữ liệu và giới hạn được công khai.</p>
    </section>
    """
)
st.caption("Dữ liệu EOD, không phải giá thời gian thực · Công cụ phân tích học thuật, không phải khuyến nghị đầu tư.")


@st.cache_data(ttl=120, show_spinner=False)
def get(path: str, **params):
    response = requests.get(
        f"{API}{path}",
        params={key: value for key, value in params.items() if value is not None},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


if st.sidebar.button("Làm mới dữ liệu", icon=":material/refresh:", width="stretch"):
    get.clear()
    st.rerun()

try:
    health = get("/health")
except requests.RequestException as exc:
    st.error(
        f"Không kết nối được backend tại {API}: {exc}. "
        "Hãy chạy `uvicorn screener.api.main:app --port 8000` rồi tải lại trang."
    )
    st.stop()

if any(source["source"] == "sim" for source in health.get("sources", [])):
    st.warning(
        "Backend đang dùng dữ liệu mô phỏng; kết quả không phản ánh thị trường thật.",
        icon=":material/warning:",
    )

if health.get("state") == "STALE":
    st.warning(
        "Dữ liệu đã cũ so với phiên gần nhất. Kiểm tra tab “Dữ liệu và nguồn”.",
        icon=":material/schedule:",
    )

if health.get("state") == "NO_DATA" or not health.get("latest_scored_date"):
    st.info("Chưa có dữ liệu đã chấm điểm. Hãy chạy pipeline EOD trước.")
    st.stop()

try:
    universe = pd.DataFrame(get("/universe"))
except requests.RequestException as exc:
    st.error(f"Không tải được danh mục mã từ backend: {exc}")
    st.stop()

sectors = (
    sorted(universe["sector"].dropna().astype(str).unique())
    if "sector" in universe
    else []
)
with st.sidebar:
    st.header("Bộ lọc xếp hạng", divider="blue")
    with st.form("ranking_filters"):
        exchange = st.selectbox("Sàn giao dịch", ["Tất cả", *EXCHANGES])
        sector = st.selectbox("Ngành", ["Tất cả", *sectors])
        min_value_bn = st.number_input(
            "GTGD trung bình 20 phiên tối thiểu (tỷ đồng)",
            min_value=0.0,
            max_value=1000.0,
            value=5.0,
            step=1.0,
        )
        min_history = st.number_input(
            "Số phiên lịch sử tối thiểu",
            min_value=0,
            max_value=500,
            value=25,
            step=5,
        )
        symbol_search = st.text_input(
            "Tìm mã",
            placeholder="Ví dụ: HPG, FPT, VCB",
            help="Tìm trong danh sách mã thỏa bộ lọc.",
        )
        st.subheader("Trọng số nhóm yếu tố")
        weights = {
            group: st.slider(label, 0.0, 1.0, 0.25, 0.05, key=f"weight_{group}")
            for group, label in GROUPS.items()
        }
        st.form_submit_button(
            "Áp dụng bộ lọc",
            type="primary",
            icon=":material/filter_alt:",
            width="stretch",
        )

if sum(weights.values()) <= 0:
    st.sidebar.error("Tổng trọng số phải lớn hơn 0.")
    st.stop()

params = {
    "top": 2000,
    "include_excluded": True,
    "min_value": min_value_bn * 1_000_000_000,
    "min_history": int(min_history),
    "exchange": None if exchange == "Tất cả" else exchange,
    "sector": None if sector == "Tất cả" else sector,
    "w_momentum": weights["momentum"],
    "w_liquidity": weights["liquidity"],
    "w_foreign": weights["foreign"],
    "w_supply_demand": weights["supply_demand"],
}
try:
    rank_response = get("/rank", **params)
except requests.RequestException as exc:
    st.error(f"Không tải được bảng xếp hạng: {exc}")
    st.stop()

all_scores = pd.DataFrame(rank_response.get("data") or [])
if all_scores.empty:
    ranked = all_scores.copy()
    excluded = all_scores.copy()
else:
    ranked = all_scores[all_scores["rank"].notna()].copy()
    excluded = all_scores[all_scores["rank"].isna()].copy()

if symbol_search.strip():
    ranked = ranked[
        ranked["symbol"].astype(str).str.contains(
            symbol_search.strip(), case=False, regex=False
        )
    ].copy()
    ranked["rank"] = ranked["score"].rank(ascending=False, method="first")

latest_date = health.get("latest_trade_date") or rank_response.get("date") or "—"
status_label = {
    "OK": "Dữ liệu mới",
    "STALE": "Dữ liệu cũ",
    "NO_DATA": "Chưa có dữ liệu",
}.get(health.get("state"), health.get("state", "Không rõ trạng thái"))
st.caption(
    f":green-badge[{status_label}]  ·  Phiên dữ liệu: **{latest_date}**  ·  "
    f"Universe: **{len(universe):,} mã**"
)

tab_ranking, tab_detail, tab_market, tab_data, tab_method = st.tabs(
    [
        "Xếp hạng",
        "Chi tiết các mã",
        "Thị trường và cơ cấu",
        "Dữ liệu và nguồn",
        "Phương pháp và giới hạn",
    ],
    on_change="rerun",
)

if tab_ranking.open:
    eligible_count = len(ranked)
    coverage = (
        ranked["s_foreign"].notna().mean() * 100
        if eligible_count and "s_foreign" in ranked
        else 0.0
    )
    median_value = (
        pd.to_numeric(ranked["avg_value_20d"], errors="coerce").median() / 1e9
        if eligible_count and "avg_value_20d" in ranked
        else float("nan")
    )
    metric_a, metric_b, metric_c, metric_d = st.columns(4)
    metric_a.metric("Mã đủ điều kiện", f"{eligible_count:,}")
    metric_b.metric(
        "Mã xếp hạng cao nhất",
        ranked.iloc[0]["symbol"] if eligible_count else "—",
        f"Điểm {ranked.iloc[0]['score']:.2f}" if eligible_count else None,
    )
    metric_c.metric("Độ phủ dữ liệu nước ngoài", f"{coverage:.1f}%")
    metric_d.metric(
        "GTGD trung vị 20 phiên",
        f"{median_value:,.1f} tỷ" if pd.notna(median_value) else "—",
    )

    left, right = st.columns([1.8, 1], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("Bảng xếp hạng")
            st.caption(
                f"Phiên {rank_response.get('date', latest_date)} · "
                f"Điểm tổng là điểm tổng hợp cắt ngang, không phải xác suất sinh lời."
            )
            if ranked.empty:
                st.info("Không có mã nào phù hợp với bộ lọc hiện tại.")
            else:
                display = ranked.head(30).copy()
                if "avg_value_20d" in display:
                    display["avg_value_bn"] = (
                        pd.to_numeric(display["avg_value_20d"], errors="coerce") / 1e9
                    )
                columns = {
                    "rank": "Hạng",
                    "symbol": "Mã",
                    "exchange": "Sàn",
                    "sector": "Ngành",
                    "score": "Điểm tổng",
                    "s_momentum": "Động lượng",
                    "s_liquidity": "Thanh khoản",
                    "s_foreign": "Dòng tiền NN",
                    "s_supply_demand": "Cung – cầu",
                    "avg_value_bn": "GTGD TB (tỷ)",
                    "regime": "Độ phủ nhóm",
                }
                visible_columns = [
                    key for key in columns if key in display.columns
                ]
                st.dataframe(
                    display[visible_columns].rename(columns=columns),
                    hide_index=True,
                    width="stretch",
                    height=430,
                    alt="Xếp hạng cổ phiếu theo điểm tổng hợp và bốn nhóm yếu tố",
                    column_config={
                        "Hạng": st.column_config.NumberColumn(format="%d"),
                        "Điểm tổng": st.column_config.NumberColumn(format="%.2f"),
                        "Động lượng": st.column_config.NumberColumn(format="%+.2f"),
                        "Thanh khoản": st.column_config.NumberColumn(format="%+.2f"),
                        "Dòng tiền NN": st.column_config.NumberColumn(format="%+.2f"),
                        "Cung – cầu": st.column_config.NumberColumn(format="%+.2f"),
                        "GTGD TB (tỷ)": st.column_config.NumberColumn(format="%.1f"),
                    },
                )
    with right:
        with st.container(border=True):
            st.subheader("Điểm nhóm · Top 10")
            if ranked.empty:
                st.caption("Chưa có dữ liệu để vẽ biểu đồ.")
            else:
                contribution_columns = [
                    f"c_{group}" for group in GROUPS if f"c_{group}" in ranked
                ]
                contributions = ranked.head(10)[
                    ["symbol", *contribution_columns]
                ].melt(
                    id_vars="symbol",
                    var_name="group",
                    value_name="contribution",
                )
                contributions["group"] = (
                    contributions["group"].str.removeprefix("c_").map(GROUPS)
                )
                figure = px.bar(
                    contributions,
                    x="contribution",
                    y="symbol",
                    color="group",
                    orientation="h",
                    barmode="relative",
                    labels={
                        "contribution": "Đóng góp vào điểm tổng",
                        "symbol": "Mã",
                        "group": "Nhóm yếu tố",
                    },
                    color_discrete_sequence=[
                        "#2878E3",
                        "#10A7A1",
                        "#40B77A",
                        "#F2A640",
                    ],
                )
                figure.update_layout(
                    height=430,
                    margin=dict(l=8, r=8, t=18, b=8),
                    legend_title_text="",
                )
                st.plotly_chart(
                    figure,
                    width="stretch",
                    config={"displayModeBar": False},
                    alt="Biểu đồ đóng góp của bốn nhóm yếu tố vào điểm tổng Top 10",
                )
    if not excluded.empty:
        excluded_details = st.expander(
            f"{len(excluded):,} mã không đủ điều kiện",
            on_change="rerun",
        )
        if excluded_details.open:
            with excluded_details:
                reason_columns = [
                    column
                    for column in ["symbol", "exchange", "excluded_reason"]
                    if column in excluded
                ]
                st.dataframe(
                    excluded[reason_columns].rename(
                        columns={
                            "symbol": "Mã",
                            "exchange": "Sàn",
                            "excluded_reason": "Lý do",
                        }
                    ),
                    hide_index=True,
                    width="stretch",
                    alt="Mã bị loại khỏi xếp hạng và lý do",
                )

if tab_detail.open:
    st.header("Chi tiết các mã", icon=":material/query_stats:")
    detail_symbols = sorted(ranked["symbol"].astype(str).unique()) if not ranked.empty else []
    if not detail_symbols:
        st.info("Không có mã để xem chi tiết theo bộ lọc hiện tại.")
    else:
        preferred = detail_symbols.index("HPG") if "HPG" in detail_symbols else 0
        symbol = st.selectbox("Chọn mã cổ phiếu", detail_symbols, index=preferred)
        try:
            detail = get(f"/stock/{symbol}", days=250)
        except requests.RequestException as exc:
            st.error(f"Không tải được dữ liệu {symbol}: {exc}")
        else:
            prices = pd.DataFrame(detail.get("prices") or [])
            stock_scores = pd.DataFrame(detail.get("scores") or [])
            factors = pd.DataFrame(detail.get("latest_factors") or [])
            current = ranked[ranked["symbol"].eq(symbol)]
            current = current.iloc[0] if not current.empty else None
            if current is not None:
                info_a, info_b, info_c, info_d = st.columns(4)
                info_a.metric("Hạng hiện tại", f"{int(current['rank'])}")
                info_b.metric("Điểm tổng", f"{current['score']:.2f}")
                info_c.metric("Ngành", str(current.get("sector") or "—"))
                info_d.metric("Sàn", str(current.get("exchange") or "—"))
                st.caption(str(current.get("explanation") or ""))

            if not prices.empty:
                prices = prices.sort_values("trade_date").copy()
                close = pd.to_numeric(prices.get("close"), errors="coerce")
                adjusted = pd.to_numeric(
                    prices.get("close_adj", pd.Series(index=prices.index, dtype=float)),
                    errors="coerce",
                )
                prices["price"] = adjusted.fillna(close)
                price_figure = px.line(
                    prices,
                    x="trade_date",
                    y="price",
                    labels={"trade_date": "Phiên", "price": "Giá đóng cửa (VND)"},
                    title=f"{symbol} · Giá đóng cửa",
                )
                price_figure.update_layout(height=340, margin=dict(t=48, b=8))
                st.plotly_chart(
                    price_figure,
                    width="stretch",
                    alt=f"Diễn biến giá đóng cửa của {symbol}",
                )
            else:
                st.info("Chưa có chuỗi giá cho mã này.")

            if not stock_scores.empty and "rank" in stock_scores:
                stock_scores = stock_scores.dropna(subset=["rank"]).sort_values(
                    "trade_date"
                )
                if not stock_scores.empty:
                    rank_figure = px.line(
                        stock_scores,
                        x="trade_date",
                        y="rank",
                        labels={"trade_date": "Phiên", "rank": "Thứ hạng"},
                        title="Thứ hạng theo thời gian (1 là cao nhất)",
                    )
                    rank_figure.update_yaxes(autorange="reversed")
                    rank_figure.update_layout(height=280, margin=dict(t=48, b=8))
                    st.plotly_chart(
                        rank_figure,
                        width="stretch",
                        alt=f"Lịch sử thứ hạng của {symbol}",
                    )
            if not factors.empty:
                st.subheader("Yếu tố mới nhất")
                st.dataframe(
                    factors.rename(columns={"factor": "Yếu tố", "value": "Giá trị"}),
                    hide_index=True,
                    width="stretch",
                    alt=f"Các yếu tố đầu vào mới nhất của {symbol}",
                )

if tab_market.open:
    st.header("Thị trường và cơ cấu", icon=":material/monitoring:")
    try:
        market = pd.DataFrame(get("/market", days=90))
    except requests.RequestException as exc:
        st.error(f"Không tải được chuỗi chỉ số thị trường: {exc}")
    else:
        if market.empty:
            st.info("Backend chưa có dữ liệu chỉ số thị trường.")
        else:
            market["trade_date"] = pd.to_datetime(market["trade_date"])
            market["index_value"] = pd.to_numeric(
                market["index_value"], errors="coerce"
            )
            market = market.dropna(subset=["index_value"]).sort_values("trade_date")
            latest_indices = market.groupby("index_id", as_index=False).tail(1)
            index_columns = st.columns(4)
            for column, index_id in zip(
                index_columns, ["VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX"]
            ):
                row = latest_indices[latest_indices["index_id"].eq(index_id)]
                with column:
                    if row.empty:
                        st.metric(INDEX_LABELS[index_id], "—")
                    else:
                        values = row.iloc[0]
                        change = pd.to_numeric(
                            pd.Series([values.get("ratio_change")]), errors="coerce"
                        ).iloc[0]
                        st.metric(
                            INDEX_LABELS[index_id],
                            f"{values['index_value']:,.2f}",
                            f"{change:+.2f}%" if pd.notna(change) else None,
                        )

            with st.container(border=True):
                st.subheader("Diễn biến chỉ số · quy đổi phiên đầu = 100")
                market["rebased"] = market.groupby("index_id")[
                    "index_value"
                ].transform(lambda values: values / values.iloc[0] * 100)
                market["index_label"] = market["index_id"].map(INDEX_LABELS).fillna(
                    market["index_id"]
                )
                index_figure = px.line(
                    market,
                    x="trade_date",
                    y="rebased",
                    color="index_label",
                    labels={
                        "trade_date": "Phiên",
                        "rebased": "Chỉ số (phiên đầu = 100)",
                        "index_label": "Chỉ số",
                    },
                )
                st.plotly_chart(
                    index_figure,
                    width="stretch",
                    alt="Diễn biến tương đối của VN-Index, VN30, HNX-Index và UPCoM-Index",
                )
                st.caption("Nguồn SSI EOD; quy đổi về cùng mốc để so sánh xu hướng.")

    if not ranked.empty:
        st.subheader("Cơ cấu nhóm đủ điều kiện xếp hạng")
        st.caption("Số liệu theo các bộ lọc hiện đang áp dụng.")
        structure_a, structure_b = st.columns(2)
        if "exchange" in ranked:
            exchange_counts = (
                ranked.groupby("exchange", dropna=False)
                .size()
                .rename("Số mã")
                .reset_index()
            )
            with structure_a:
                exchange_figure = px.bar(
                    exchange_counts,
                    x="Số mã",
                    y="exchange",
                    orientation="h",
                    labels={"exchange": "Sàn"},
                )
                exchange_figure.update_layout(
                    height=280, margin=dict(l=8, r=8, t=8, b=8)
                )
                st.plotly_chart(
                    exchange_figure,
                    width="stretch",
                    alt="Số mã đủ điều kiện xếp hạng theo sàn",
                )
        if "sector" in ranked:
            sector_counts = (
                ranked.groupby("sector", dropna=True)
                .size()
                .sort_values(ascending=False)
                .head(15)
                .rename("Số mã")
                .reset_index()
            )
            with structure_b:
                sector_figure = px.bar(
                    sector_counts,
                    x="Số mã",
                    y="sector",
                    orientation="h",
                    labels={"sector": "Ngành"},
                )
                sector_figure.update_layout(
                    height=420, margin=dict(l=8, r=8, t=8, b=8)
                )
                st.plotly_chart(
                    sector_figure,
                    width="stretch",
                    alt="Mười lăm ngành có nhiều mã đủ điều kiện xếp hạng nhất",
                )
        if "ret_20" in ranked:
            positive = pd.to_numeric(ranked["ret_20"], errors="coerce")
            breadth_a, breadth_b = st.columns(2)
            breadth_a.metric(
                "Mã tăng trong 20 phiên",
                f"{(positive > 0).sum():,}",
            )
            breadth_b.metric(
                "Mã giảm hoặc đi ngang",
                f"{positive.notna().sum() - (positive > 0).sum():,}",
            )
    else:
        st.info("Chưa có mã đủ điều kiện theo bộ lọc hiện tại để tổng hợp cơ cấu.")

if tab_data.open:
    st.header("Dữ liệu và nguồn", icon=":material/database:")
    source_a, source_b, source_c = st.columns(3)
    source_a.metric("Trạng thái", status_label)
    source_b.metric("Phiên EOD mới nhất", latest_date)
    source_c.metric("Thu thập lần cuối", (health.get("last_collected_at") or "—")[:19])
    st.caption(
        "Backend chỉ đọc dữ liệu EOD. Số bản ghi theo nguồn được lấy trực tiếp từ API health."
    )
    sources = pd.DataFrame(health.get("sources") or [])
    if not sources.empty:
        sources["source"] = sources["source"].replace(
            {"ssi": "SSI FastConnect", "neo": "NEO backup", "ssi_index": "SSI chỉ số"}
        )
        st.subheader("Bản ghi đang lưu theo nguồn")
        st.dataframe(
            sources.rename(columns={"source": "Nguồn", "n": "Số bản ghi"}),
            hide_index=True,
            width="stretch",
            alt="Số bản ghi EOD đang lưu theo nguồn dữ liệu",
        )

    try:
        quality = get("/quality")
    except requests.RequestException as exc:
        st.error(f"Không tải được báo cáo chất lượng dữ liệu: {exc}")
    else:
        collection = pd.DataFrame(quality.get("collection") or [])
        if not collection.empty:
            st.subheader("Nhật ký thu thập")
            st.dataframe(
                collection,
                hide_index=True,
                width="stretch",
                alt="Kết quả thu thập dữ liệu theo nguồn",
            )
        issues = pd.DataFrame(quality.get("issues") or [])
        if not issues.empty:
            st.subheader("Bản ghi bị loại hoặc gắn cờ")
            st.dataframe(
                issues,
                hide_index=True,
                width="stretch",
                alt="Số lượng vấn đề chất lượng dữ liệu theo loại",
            )
        fallback = pd.DataFrame(quality.get("fallback_events") or [])
        fallback_details = st.expander(
            f"Sự kiện nguồn dự phòng và lỗi ({len(fallback):,})",
            on_change="rerun",
        )
        if fallback_details.open:
            with fallback_details:
                if fallback.empty:
                    st.caption("Không có sự kiện dự phòng hoặc lỗi trong nhật ký.")
                else:
                    st.dataframe(
                        fallback,
                        hide_index=True,
                        width="stretch",
                        alt="Lịch sử chuyển nguồn dự phòng và lỗi thu thập",
                    )

if tab_method.open:
    st.header("Phương pháp và giới hạn", icon=":material/science:")
    try:
        methodology = get("/methodology")
        validation = get("/validation")
    except requests.RequestException as exc:
        st.error(f"Không tải được thông tin phương pháp: {exc}")
    else:
        st.subheader("Quy trình chấm điểm")
        for item in methodology.get("method", []):
            st.markdown(f"- {item}")

        st.subheader("Độ tin cậy và kiểm chứng")
        summary = pd.DataFrame(validation.get("ic_summary") or [])
        if summary.empty:
            st.info("Chưa có kết quả kiểm chứng IC.")
        else:
            st.dataframe(
                summary,
                hide_index=True,
                width="stretch",
                alt="Tóm tắt kiểm chứng IC theo kỳ hạn",
            )
        if validation.get("lock_tag"):
            st.caption(
                f"Phiên bản kiểm chứng: {validation['lock_tag']} · "
                f"Spec: {validation.get('spec_version', '—')}"
            )

        st.subheader("Giới hạn cần lưu ý")
        for item in methodology.get("limitations", []):
            st.markdown(f"- {item}")
        st.warning(
            methodology.get("disclaimer")
            or health.get("disclaimer")
            or "Công cụ phân tích học thuật, không phải khuyến nghị đầu tư.",
            icon=":material/info:",
        )
        if methodology.get("config"):
            config_details = st.expander("Cấu hình phiên bản", on_change="rerun")
            if config_details.open:
                with config_details:
                    st.json(methodology["config"])
