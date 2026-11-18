# 12 yếu tố, chấm điểm, kiểm chứng
| Nhóm | Yếu tố | Công thức (ngày t, chỉ dùng dữ liệu ≤ t) | Dấu |
|---|---|---|---|
| Động lượng | mom_20, mom_60 | P_t/P_{t−n} − 1 (giá điều chỉnh) | + |
| | sharpe_60 | mean(r)/std(r), 60 phiên | + |
| | rel_mom_60 | mom_60 − lợi suất VN-Index 60 phiên | + |
| Thanh khoản | liq_value_20 | ln(GTGD TB 20 phiên) | + |
| | turnover_20 | TB(KL / số CP niêm yết), 20 phiên | + |
| | amihud_20 | TB(\|r\|/GTGD)·10⁹, 20 phiên | − |
| Nước ngoài | fnet_5, fnet_20 | Σ giá trị ròng NN / Σ GTGD (ngày thiếu → NaN) | + |
| | fbuy_days_10 | tỷ lệ ngày NN mua ròng / 10 phiên | + |
| Cung–cầu | close_loc_5 | TB((đóng−thấp)/(cao−thấp)), 5 phiên | + |
| | order_imb_5 | Σ(KL mua−bán)/Σ(KL mua+bán), 5 phiên — *cần xác minh nghĩa trường* | + |

**Chấm điểm (mỗi ngày, cắt ngang):** lọc cứng (đủ lịch sử, GTGD tối thiểu) → cắt cực đoan 1%/99% → z-score trên **tập mã đủ điều kiện** (mã bị loại không làm méo) → nhân dấu → điểm nhóm = TB yếu tố → điểm tổng = Σ w_g·s_g / Σ w_g (chỉ các nhóm có dữ liệu; cần ≥ `min_groups`). Giải thích dùng mẫu câu xác định, số liệu lấy từ dữ liệu.

**Kiểm chứng:** (1) IC Spearman(điểm_t, lợi suất t→t+h), h∈{1,5,10}; t-stat thường và **Newey–West** (IC chồng lấn khi h>1). (2) chia 5 nhóm điểm → lợi suất TB (chẩn đoán, không phải kết quả đầu tư). (3) độ ổn định hạng giữa hai phiên liền kề. (4) độ nhạy: trọng số đều vs từng nhóm riêng (mở rộng: cửa sổ, mức cắt, ngưỡng lọc). (5) kiểm thử "tín hiệu cài sẵn" trên dữ liệu mô phỏng: có tín hiệu → phát hiện; không có → IC ≈ 0.
**Không nhìn trước:** lợi suất tương lai chỉ ở `validation/`; `test_no_lookahead` đổi giá/khối lượng sau ngày t ×7 và yêu cầu yếu tố ≤ t không đổi.

Tham khảo (kiểm tra lại định dạng trích dẫn): Jegadeesh & Titman (1993), *J. Finance* — động lượng; Amihud (2002), *J. Financial Markets* — phi thanh khoản; Newey & West (1987), *Econometrica* — t-stat; Grinold & Kahn, *Active Portfolio Management* — IC.
