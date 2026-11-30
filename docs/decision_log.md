# Nhật ký quyết định SPEC v1

## SPEC v1.1 — 2026-11-18 (Asia/Ho_Chi_Minh)

- Chưa chạy đánh giá lợi suất tương lai. Kiểm tra `raw_responses` SSI v3: có `close`, `totalMatchValue`, `totalDealValue`, nhưng không có `close_adj` hoặc `refPrice`. Trong SQLite, cả `close_adj` và `ref_price` đều rỗng ở 62.799 dòng SSI. Không thể dựng lợi suất điều chỉnh từ giá tham chiếu.
- Quét toàn bộ lịch sử theo biên độ sàn danh nghĩa +0,5 điểm phần trăm: 15 phiên HOSE, 3 HNX, 304 UPCOM vượt ngưỡng; 2 dòng thuộc tập đủ điều kiện. Đây là cờ nghi vấn, không khẳng định là sự kiện quyền. Đánh giá phải loại các cửa sổ tương lai có cờ, rồi trình bày độ nhạy với việc loại cửa sổ.
- `fnet_10` cũ nhân tử số với 10: p99 của trị tuyệt đối = 5,28; 96/8.516 dòng đủ điều kiện có trị tuyệt đối >=5. Sửa thành tỷ lệ **tổng** giá trị ròng / **tổng** giá trị giao dịch trong cùng cửa sổ, cộng giá trị thỏa thuận nếu SSI trả; kẹp [-1,1]. Không diễn giải 1,13% cũ là độ phủ dữ liệu ngoại.
- Bổ sung alias `totalDealValue`; phục hồi từ JSON gốc cho 4.593 dòng. Các dòng không có trường này vẫn dùng giá trị khớp lệnh làm mẫu số, được ghi rõ là giới hạn nguồn dữ liệu.
- Khóa v1.1 dùng dấu vân tay bảng SSI đến hết 17/11; các phiên sau ngày đó không đổi mẫu khóa. Tag v1 cũ được giữ nguyên. Mọi điều chỉnh này dựa trên kiểm tra chất lượng và ánh xạ dữ liệu, chưa xem lợi suất tương lai.

- 2026-11-18, giờ Việt Nam: Bổ sung 25 phiên cổ phiếu SSI từ 30/07 đến 07/09; trước đó 225 dòng tháng 8 trong `daily_stock` chỉ là bản sao của chỉ số (`ssi_index`). Chưa chạy đánh giá lợi suất trong quá trình điều chỉnh dữ liệu.
- `close_adj` không có dữ liệu; dùng `close` chưa điều chỉnh. Soát 08/09 theo biên độ sàn thấy PWA UPCOM tăng 20% so với 07/09. PWA khớp 200 cổ phiếu, giá trị 1,19 triệu đồng ngày 08/09, dưới ngưỡng thanh khoản 5 tỷ. Đã tải lại toàn bộ cửa sổ của mã PWA trong một lần gọi.
- `abs(fnet_10) >= 5` là ngưỡng của **tỷ lệ giá trị mua ròng trên giá trị giao dịch**, không phải số ngày dữ liệu ngoại hợp lệ. Điều kiện `foreign.v10_min: 5` trong SPEC là số quan sát hợp lệ; cần đếm riêng từ `f_missing`.
- Khóa dữ liệu được tạo lại sau khi chạy bù EOD 17/11, trước lần đánh giá lợi suất đầu tiên. Việc cập nhật khóa dựa trên chất lượng và độ phủ dữ liệu, không dựa trên lợi suất tương lai.
- HNX và UPCOM chỉ có khoảng 17 và 14 mã đủ điều kiện mỗi ngày. Xếp hạng riêng từng sàn hoặc phân tích phơi nhiễm theo sàn sẽ nhiễu do ô mẫu nhỏ. Q5 có khoảng 33 mã/ngày; kết quả danh mục nhạy với một số mã biến động mạnh.
# 2026-11-22 — Mở rộng kiểm chứng và sửa cổng vận hành

## 2026-11-25 — Chẩn đoán thăm dò riêng theo yêu cầu bổ sung

Người dùng yêu cầu tiến hành bổ sung phần thiếu; assistant thông báo rõ tính riêng trên dữ liệu hiện tại. `build_validation_diagnostics.py` giữ nguyên hàm score_spec_all/forward_windows và file cấu hình, dùng historical_factors ở đúng ngày có IC trong báo cáo cũ. Lưu riêng `validation_exploratory_diagnostics.json`, exploratory=true, ngày chạy, hash báo cáo tham chiếu và ba ngày sai khác. Không ghép vào primary hoặc gắn nhãn thuộc bản khóa.

Q1–Q5 được tính từng ngày trên các mã có lợi suất hợp lệ rồi trung bình theo nhóm; correlation là Spearman nhóm trung bình từng ngày; sensitivity gồm baseline, liq_2, liq_10, winsor_5_95, hiển thị theo khóa tên. Mỗi biến thể lưu IC trung bình, chênh lệch Top20–benchmark, số ngày. Không đưa trend_on vì backend chưa thực thi bộ lọc này. File kết quả từ chối ghi đè để tránh chọn lại lần đẹp hơn. GET /validation/diagnostics chỉ đọc file có hash báo cáo chính khớp. Primary giữ nguyên hash.

## 2026-11-25 — Bổ sung thống kê từ chuỗi IC lưu sẵn

`supplement_saved_validation.py` chỉ đọc chuỗi daily trong báo cáo chính. Tính moving-block percentile bootstrap với seed/n theo config khóa, khối bằng horizon; tính KTC Student và trung bình của mẫu IC không chồng lấn, kiểm tra t/p khớp kết quả đã lưu trong sai số 1e-7. Đây là thống kê bổ sung hậu kiểm, không hồi tố thành kết quả đã lưu ở lần chạy khóa. Báo cáo chính không đổi SHA-256 `60df1ad9af0b61e8bc8a2338ea0bfa199f309c38d136fc0f528625bb3eb756ce`.

Kết quả bổ sung lưu riêng `reports/spec_v11_supplementary.json` với băm báo cáo gốc; `/validation` chỉ ghép dữ liệu nếu băm khớp, không ghép summary legacy chưa có provenance. Thử tái hiện từ historical_factors hiện tại phát hiện 3 ngày khác kết quả gốc, ghi `reports/validation_replay_audit.json`; không xuất Q1–Q5, correlation hoặc sensitivity từ mẫu sai khác. UI ẩn các khối đó.

Theo yêu cầu người dùng, kiểm kê kết quả bổ sung trước khi tính. `validation_summary` và `ic_daily` rỗng; báo cáo JSON chỉ có primary/daily. Chi tiết công sức và nơi lưu trong `docs/validation_extension_inventory.md`.

Không chạy lại đánh giá chính. Không sửa config, công thức, file khóa hoặc tag. SHA-256 báo cáo chính trước/sau: `60df1ad9af0b61e8bc8a2338ea0bfa199f309c38d136fc0f528625bb3eb756ce`. Hash bảng ic_daily/validation_summary trước và sau bằng nhau; bằng chứng đầy đủ trong `reports/validation_extension_audit.json`.

Fingerprint hiện tại không khớp: 62.800 dòng, bắt đầu 28/07, trong khi khóa 62.799 dòng, bắt đầu 30/07. Không có snapshot DB gốc ở data/. Phạm vi scoring còn có thay đổi đầu ra hist_days so với tag. Vì vậy không tạo kết quả phụ gắn nhãn bản khóa từ dữ liệu hiện tại; không tự loại dòng để khớp băm. Cần snapshot khớp SHA-256 gốc trước khi tính phụ.

Cổng đánh giá chuyển từ HEAD tại tag + cây sạch sang config khớp khóa + dữ liệu khớp fingerprint + toàn bộ tệp thuộc LOCKED_SCOPE không đổi so tag. LOCKED_SCOPE gồm config/spec_v1.yaml, factors/spec_v1.py, scoring/spec_v1.py, validation/spec_v11.py, validation/ic.py, store/loaders.py. Không coi frontend là phạm vi luật khóa.

Lần đánh giá tương lai lưu bốn cờ config/data/head/tree và cờ locked_scope_matches/passed, commit, exploratory vào bảng runs. Việc đọc API không chạy Git hoặc băm database; chỉ trả metadata đã lưu. Lần cũ không có run/checks được giữ nguyên, không hồi tố dấu đạt. Chặn ghi đè báo cáo chính vẫn giữ nguyên.

GET /validation/supplementary chỉ đọc file bổ sung nếu có và primary_report_sha256 khớp báo cáo chính. Hiện trả not_available và các trường null; frontend có schema tùy chọn và ẩn phần thiếu. Không sử dụng summary legacy có quy ước lợi suất khác.


## 2026-11-28T19:01:21.869859+07:00 ? Audit preflight on feat/audit-evidence (awaiting user decision)

- Evidence is generated in reports/numbers.json and reports/consistency_report.json. Source config is config/spec_v1.yaml; no separate config/spec_v1_1.yaml exists.
- Configured winsor values and scoring defaults agree: [0.01, 0.99]. The audit did not change scoring, factors, evaluation, lock files or tags.
- Tag target: 5c5d4fa53b9e0a35f9ff8efd4b12014a7b3ca310; lock-time HEAD: 64ed4029d246d318a5478feb200a0a526e3d83ee. The locked scope is identical between these two commits; their different provenance roles must remain explicit.
- Reconstructed stock-only snapshot: 62799 rows, SHA-256 2afc04b938e52acf404903e8f26c20f820164b525358f058ef7f0be27917e9f7; MATCH with the locked stock fingerprint. Rebuilt exclusively from pre-lock raw responses, without adding or dropping rows to force a hash. This is a verified daily_stock reconstruction, not yet a complete evaluation database.
- Current data through cutoff: 64394 rows. Compared with the verified stock snapshot: 1595 added keys and 86 changed-value keys; details in reports/audit/data_differences.csv. This is not just a one-row discrepancy. No source supports attributing every historical mention of 62.800 to a specific observation time; that claim remains unverified.
- STOP C-09-H: locked config declares evaluation.primary.hypothesis=mean_ic_gt_0 (one-sided greater), while the tagged summarize_ic calls scipy.stats.ttest_1samp without alternative (two-sided). Saved p=0.5111588000906379 matches the latter. No new returns or evaluation results were computed. User must decide whether to retain and explicitly document this historical discrepancy or authorize a separate version.
- C-04 FAIL: current scoring file differs from tag only by outputting hist_days (pre-existing commit 3bfabe3). It is still a file-scope difference; no automatic exemption or revert was applied.
- C-07: request formula yields 46 sessions; evaluator excludes the entry session as well and saved report has 45. Record the difference; do not force arithmetic by changing the locked evaluator.
- No live-DB writes. Auxiliary audit_checks are stored in data/audit/evidence.db. No simulated or production switch events were created. Test/coverage evidence remains null until the requested full suite is run after the stop is resolved.
- Preflight tests: 4 passed. Full FI, coverage, routes and dashboard work have not been claimed complete.
- K?t qu? ch?nh kh?ng ??i: hash 60df1ad9af0b61e8bc8a2338ea0bfa199f309c38d136fc0f528625bb3eb756ce; verification reports/audit/invariance.json. Existing uncommitted changes were preserved; no blanket commit was made.


## 2026-11-28T19:43:46.006293+07:00 — User-approved audit decisions and completed evidence

- User explicitly authorized retaining the saved two-sided p=0.5111588000906379 despite mean_ic_gt_0 in the locked configuration. C-09-H is WARN with historical explanation; no new evaluation version, no recomputation of returns, no lock/config edits.
- User explicitly authorized keeping the metadata-only hist_days output from commit 3bfabe3. C-04 is WARN only when the diff is exactly that single added output line. Any other locked-scope diff remains FAIL; no tag moved.
- Snapshot daily_stock: 62799 rows, hash 2afc04b938e52acf404903e8f26c20f820164b525358f058ef7f0be27917e9f7. Snapshot metadata/index references are described separately in reports/audit/snapshot_manifest.json; original run checks are absent and are not invented.
- One-row explanation: 62800 current SSI rows through cutoff excluding the latest repair-mode inserts versus 62799 locked rows. Extra non-repair key: [{"symbol": "VBG", "trade_date": "2026-07-28", "source": "ssi", "change_type": "added_since_candidate", "collected_at": "2026-11-26T15:35:23+07:00", "collection_mode": "daily", "changed_fields": ""}]. This identifies VBG, not a made-up counting adjustment.
- Test suite: 99/99 Python; 23/23 frontend; final run quality-4e383e3b8ab3470ba61ceec1f8d6eabc. Vietnamese registry labels were normalized after the run without altering IDs, statuses, assertions or durations. Additional targeted guard/consistency tests passed after the final small adapter refinements.
- Coverage: total 90.584029%, core 91.238671%; each configured core group exceeds 80%. Core threshold is enforced per directory group plus scripts/lock_spec.py; file-level percentages remain visible, including individual files below the group threshold. No denominator hidden or threshold lowered.
- FI-01 through FI-12 are mode=fault_injection on isolated DBs and fake transports. NEO real drill is SKIP; no simulated rows in production switches. SSI internal comparison has actual read-only endpoint responses stored separately.
- API GET endpoints read prebuilt evidence. Market GET DB handle is read-only and does not apply schema migrations. Operational ingestion uses a separate validator/write guard; it blocks changed business values for existing pre-cutoff rows and logs into the auxiliary evidence DB. This does not retroactively repair already drifted live rows.
- C-03 WARN distinguishes tag target and lock-time HEAD; C-06 WARN retains historical journal citations alongside generated current facts; C-07 WARN explains the extra entry session excluded by the evaluator; C-08 WARN lacks original pre-exclusion totals/overlap; C-10 WARN notes no exact prohibited-phrase lexicon supplied while disclaimers remain present. These are evidence limitations, not suppressed failures.
- Kết quả chính không đổi: hash 60df1ad9af0b61e8bc8a2338ea0bfa199f309c38d136fc0f528625bb3eb756ce. Verification: reports/audit/invariance.json. No live market DB was changed by the audit suite; tests used the audit copy/fixtures.


## 2026-11-29 — Rà soát bằng chứng, không đổi luật khóa

- Chạy lại quality suite một lần trên DB kiểm toán cách ly; thu bù phiên 27/11 trên bản sao riêng, không ghi DB sống.
- Git diff hai commit 5c5d4fa và 64ed402 trong sáu tệp khóa trả rỗng; giữ nguyên tag.
- OHLC FPT ngày 27/11 trả close, high, low, open, symbol, tradingDate, value, volume; không có trường adjusted/reference trong phản hồi mẫu này. Chỉ lưu tên trường vào báo cáo kiểm toán.
- Độ nhạy đang dùng mẫu thăm dò khác mẫu gốc tại 05/11, 06/11, 09/11/2026. Snapshot cổ phiếu khớp băm, nhưng provenance đầy đủ của universe và yếu tố gốc chưa được chứng minh, nên chưa đủ cơ sở tái chạy và gọi đó là cùng mẫu khóa. Không chạy lại hoặc ghi đè kết quả; ghi chú trực tiếp dưới bảng và đổi nhãn baseline thành cấu hình gốc trên mẫu thăm dò.
- Đổi tiêu đề khối nội bộ SSI để nói rõ không phải đối chiếu SSI–NEO.
