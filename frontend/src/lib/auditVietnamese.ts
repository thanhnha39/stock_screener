/** Vietnamese presentation only: raw audit evidence and technical identifiers stay unchanged. */
const phrases:Record<string,string>={
 'Winsor configuration and scoring defaults':'Mức cắt cực đoan trong cấu hình và mặc định của mã chấm điểm',
 'Liquidity/history parameters consumed from config':'Tham số thanh khoản và lịch sử được đọc từ cấu hình',
 'Tag target versus lock-time HEAD':'Đối chiếu commit của tag và HEAD tại thời điểm tạo khóa',
 'Locked files unchanged from tag':'Kiểm tra tệp thuộc phạm vi khóa so với tag',
 'Reconstructed snapshot fingerprint matches lock':'Đối chiếu dấu vân tay bản dữ liệu khôi phục với bản khóa',
 'Narrative numbers and provenance references':'Đối chiếu số liệu và nguồn trích dẫn trong tài liệu',
 'Forward-window session count':'Số phiên trong cửa sổ lợi suất tương lai',
 'Observation accounting':'Đối soát số lượt quan sát',
 'Saved p-value against t-test on saved non-overlap IC':'Đối chiếu p-value với kiểm định trên IC không chồng lấn đã lưu',
 'Historical hypothesis mismatch accepted by user (two-sided result retained)':'Sai khác giả thuyết lịch sử đã được xác nhận: giữ kết quả hai phía',
 'Disclaimer and prohibited vocabulary specification':'Tuyên bố miễn trừ trách nhiệm và quy định từ ngữ',
 'SPEC provenance version':'Phiên bản SPEC và nguồn đặc tả',
 'Narrative citations require context review; do not edit locked configuration.':'Cần đọc trích dẫn theo ngữ cảnh; không sửa cấu hình đã khóa.',
 'Two distinct provenance roles; scope is identical between the two commits. Do not rewrite lock or move tag.':'Hai commit có vai trò khác nhau; phạm vi khóa giữa chúng giống nhau. Không sửa tệp khóa hoặc di chuyển tag.',
 'User-approved metadata-only hist_days output from 3bfabe3; scoring formulas unchanged; primary report SHA-256 preserved.':'Đã được chấp thuận: commit 3bfabe3 chỉ thêm trường thông tin hist_days. Công thức không đổi; SHA-256 báo cáo chính được giữ nguyên.',
 'Historical prose and frontend constants not rewritten yet: citation scanner reports remaining historical references; generated-number sections and audit dashboard use numbers.json.':'Bộ quét còn ghi nhận trích dẫn lịch sử trong tài liệu. Các mục số liệu sinh tự động và giao diện kiểm toán sử dụng numbers.json; cần phân biệt ghi chép cũ với số liệu hiện hành.',
 'Implementation excludes entry session t+1 as well; do not change evaluation to force N-25-h.':'Mã đánh giá loại thêm phiên vào lệnh t+1; không sửa phép đánh giá để ép số phiên khớp N-25-h.',
 'Original report lacks joined pre-exclusion count and overlap of exclusion flags; arithmetic sum alone cannot prove full reconciliation.':'Báo cáo gốc thiếu tổng quan sát trước khi loại và phần giao giữa các cờ loại trừ; chỉ cộng số học chưa đủ chứng minh đối soát đầy đủ.',
 'User confirmed retaining the historical two-sided p-value. More conservative than configured one-sided greater; both conclusions are non-significant. Do not alter the lock or rerun evaluation.':'Đã xác nhận giữ p-value hai phía của lần chạy gốc. Cách này thận trọng hơn kiểm định một phía đã khai báo; cả hai đều chưa đạt ý nghĩa thống kê. Không sửa khóa hoặc chạy lại đánh giá.',
 'No exact banned-phrase list supplied. Do not flag educational explanations or disclaimer wording as investment recommendations.':'Chưa có danh sách từ/cụm từ cấm cụ thể. Không coi phần giải thích học thuật hoặc miễn trừ trách nhiệm là khuyến nghị đầu tư.',
 'Every evidence number sourced from reports/numbers.json':'Mọi số liệu bằng chứng được lấy từ reports/numbers.json',
 'Saved total scored observations before exclusions':'Tổng lượt chấm điểm đã lưu trước bước loại trừ',
 'Assertions passed on isolated in-memory DB; no external API calls':'Các phép kiểm tra đạt trên DB trong bộ nhớ, được cách ly; không gọi API bên ngoài',
 'Controlled read-only failover drill':'Diễn tập chuyển nguồn có kiểm soát, chỉ đọc dữ liệu',
 'Use real NEO only when configured and authorized':'Chỉ dùng NEO thật khi đã cấu hình và được cho phép',
 'Real NEO drill skipped by current user instruction':'Bỏ qua diễn tập NEO thật theo chỉ thị hiện tại',
 'Raw SSI v3 summary and OHLC close in VND; no automatic unit rescaling':'Giá đóng cửa gốc từ tổng hợp SSI v3 và OHLC, đơn vị VNĐ; không tự quy đổi đơn vị',
 'ssi_internal':'Nội bộ SSI (ssi_internal)','ssi_neo':'SSI–NEO (ssi_neo)',
 'ssi/neo (simulated)':'SSI/NEO (giả lập)','ssi':'SSI','neo':'NEO',
 'Frontend':'Giao diện','MATCH':'Khớp (MATCH)','BLOCKED':'Bị chặn (BLOCKED)',
 'PASS':'Đạt (PASS)','PASSED':'Đạt (PASSED)','FAIL':'Không đạt (FAIL)','FAILED':'Không đạt (FAILED)',
 'WARN':'Cảnh báo (WARN)','SKIP':'Bỏ qua (SKIP)','SKIPPED':'Bỏ qua (SKIPPED)',
 'ok':'Có dữ liệu','empty':'Không có dữ liệu','failed':'Thất bại','error':'Lỗi','fallback_used':'Đã chuyển nguồn dự phòng',
 'two-sided':'Hai phía (two-sided)','greater':'Một phía, lớn hơn (greater)',
 'Assertions pass':'Các phép kiểm tra đều đạt',
 'Every key parameter has a source and missing metrics have reasons':'Mọi tham số chính đều có nguồn; đại lượng chưa có được ghi rõ lý do',
 'No FAIL; C04 and C09H are WARN with explanations':'Không có FAIL; C-04 và C-09-H được ghi WARN kèm giải trình',
 'Explicit prohibited-phrase list plus UI/API/README disclaimer':'Danh sách cụm từ cấm cụ thể và tuyên bố miễn trừ trên giao diện, API, README',
 'user audit specification':'Đặc tả kiểm toán của dự án',
 'Failed to fetch':'Không kết nối được máy chủ dữ liệu',
 'Audit numbers have not been generated':'Chưa sinh nguồn số liệu kiểm toán',
 'See case':'Xem mô tả ca kiểm thử',
 'Accepted historical mismatches remain explicit WARN':'Các sai khác lịch sử đã chấp thuận vẫn được ghi rõ là WARN',
 'Parameters in generated numbers have provenance':'Tham số trong nguồn số liệu sinh tự động có thông tin xuất xứ',
 'Build lock in isolated fixture and verify fingerprint':'Tạo khóa trong dữ liệu thử cách ly và xác minh dấu vân tay',
 'Temporary lock matches only temporary data; real lock untouched':'Khóa thử khớp dữ liệu thử; không thay đổi khóa thật',
 'Lock builder refuses absent DB or missing required config':'Từ chối tạo khóa khi thiếu DB hoặc cấu hình bắt buộc',
 'Failure before producing a lock':'Báo lỗi trước khi tạo tệp khóa',
 'Read-only API handle cannot write':'Kết nối API chỉ đọc không được phép ghi',
 'SQLite rejects writes while SELECT succeeds':'SQLite từ chối ghi nhưng vẫn cho phép SELECT',
 'Operational ingestion blocks pre-cutoff overwrites':'Bộ thu chặn ghi đè dữ liệu trước ngày chốt',
 'Keep old close, allow new session, record auxiliary warning':'Giữ giá đóng cửa cũ, cho phép phiên mới và ghi cảnh báo phụ trợ'
};
const testTitles:Record<string,string>={
 audit_get_schema:'Kiểm tra cấu trúc phản hồi API kiểm toán',faults_and_real_events_are_not_combined:'Không trộn sự kiện giả lập với sự kiện thực',audit_numbers_missing_is_404:'Trả HTTP 404 khi chưa có nguồn số liệu kiểm toán',consistency_accepted_exceptions:'Ghi rõ ngoại lệ nhất quán đã được chấp thuận',numbers_provenance:'Xác minh nguồn xuất xứ của số liệu',neo_retry_and_all_read_methods:'Thử lại và kiểm tra các phương thức đọc NEO',market_stream_auth_subscription_and_failed_reconnect:'Xác thực, đăng ký kênh và xử lý lỗi kết nối lại luồng thị trường',quality_crosscheck_and_coverage:'Đối chiếu chất lượng và độ phủ dữ liệu',validation_supplementary_paths_on_synthetic_panel:'Kiểm tra các nhánh kiểm chứng bổ sung bằng dữ liệu mô phỏng',lock_cli_on_isolated_database:'Tạo và xác minh khóa trên DB thử cách ly',lock_cli_refuses_invalid_inputs:'Từ chối tạo khóa với đầu vào không hợp lệ',fingerprint_negative_62800_is_not_62799:'Phát hiện dấu vân tay không khớp khi lệch một dòng',equal_row_counts_do_not_hide_changed_values:'Phát hiện giá trị đổi dù số dòng không đổi',matching_fingerprint_ignores_location_only:'Dấu vân tay không phụ thuộc vị trí tệp DB',reconstructed_snapshot_really_matches_lock:'Bản dữ liệu khôi phục thực sự khớp khóa',readonly_handle_refuses_writes:'Kết nối chỉ đọc từ chối thao tác ghi',operational_guard_on_fixture:'Kiểm tra cơ chế bảo vệ ghi trên dữ liệu thử',backfill_idempotent_and_raw_saved:'Nạp lịch sử lặp không nhân đôi và lưu phản hồi gốc',daily_update_uses_recovery_overlap_window:'Cập nhật ngày có cửa sổ chồng lấn để phục hồi khoảng thiếu',daily_history_without_target_is_stale_but_still_saved:'Ghi nhận dữ liệu cũ khi thiếu phiên đích nhưng vẫn lưu lịch sử',daily_target_is_ok_even_when_response_is_unsorted:'Nhận đúng phiên đích dù phản hồi không được sắp xếp',repair_only_inserts_missing_dates_and_preserves_existing_price:'Thu bù chỉ thêm ngày thiếu và giữ nguyên giá đã lưu',failover_recorded_in_source_and_log:'Ghi nhận nguồn dự phòng và nhật ký chuyển nguồn',both_sources_down_logs_failure_without_crash:'Ghi lỗi khi cả hai nguồn mất kết nối, không làm dừng chương trình',panel_prefers_primary_and_uses_backup_for_gaps:'Ưu tiên nguồn chính và dùng dự phòng để bù khoảng trống',universe_fallback_when_all_sources_fail:'Dùng danh mục dự phòng khi các nguồn đều lỗi',momentum_hand_calculated:'Đối chiếu động lượng với phép tính mẫu',liquidity_turnover_and_amihud:'Kiểm tra thanh khoản, vòng quay và Amihud',foreign_ratio_and_missing_is_nan_not_zero:'Tỷ trọng khối ngoại giữ thiếu dưới dạng NaN, không gán 0',supply_demand_factors:'Kiểm tra các yếu tố cung–cầu',no_lookahead_future_changes_do_not_alter_past:'Thay đổi dữ liệu tương lai không ảnh hưởng yếu tố quá khứ',winsorize_zscore:'Kiểm tra cắt cực đoan và chuẩn hóa Z-score',ranking_weights_and_sign:'Kiểm tra thứ hạng, trọng số và chiều tác động',filters_and_missing_groups_reweighted:'Lọc điều kiện và chia lại trọng số khi thiếu nhóm',excluded_names_do_not_distort_cross_section:'Mã bị loại không làm lệch chuẩn hóa cắt ngang',explanation_mentions_rank_and_groups:'Giải thích có thứ hạng và các nhóm yếu tố',date_list_contains_history_beyond_latest_snapshot:'Danh sách ngày có lịch sử ngoài phiên hiện hành',historical_rank_recomputes_weights_without_latest_scores:'Chấm lại trọng số đúng phiên lịch sử',historical_price_and_market_do_not_use_future_rows:'Giá và thị trường lịch sử không sử dụng dữ liệu tương lai',unknown_historical_session_returns_404:'Trả HTTP 404 khi không có phiên lịch sử',normalize_aliases_typo_and_numbers:'Chuẩn hóa tên trường, lỗi chính tả và số liệu',foreign_zero_is_missing_not_zero:'Phân biệt dữ liệu ngoại khuyết thiếu với giá trị 0',bad_rows_return_none:'Loại bản ghi không hợp lệ',index_row:'Chuẩn hóa bản ghi chỉ số sàn',quality_drops_and_flags:'Loại và gắn cờ theo quy tắc chất lượng',eod_window_skips_weekend_and_before_cutoff:'Bỏ qua cuối tuần và thời điểm trước giờ thu EOD',eod_window_allows_after_cutoff:'Cho phép thu EOD sau giờ quy định',comparison_denominators_thresholds_and_exclusions:'Kiểm tra mẫu số, ngưỡng và điều kiện loại trong đối chiếu',no_eligible_no_previous_no_division_by_zero:'Xử lý thiếu mã đủ điều kiện hoặc phiên trước mà không chia 0',flags_are_deduplicated_and_missing_foreign_not_zero:'Khử cờ trùng và không gán dữ liệu ngoại thiếu bằng 0',endpoint_historical_session_and_previous_session:'API trả đúng phiên lịch sử và phiên liền trước',endpoint_unknown_date_returns_404:'API trả HTTP 404 cho ngày không có dữ liệu',market_stream_uses_secure_url_after_http_redirect:'Luồng thị trường dùng URL bảo mật sau chuyển hướng',market_stream_decodes_json_and_plain_text:'Giải mã JSON và văn bản trong luồng thị trường',market_stream_loads_multiple_subscriptions:'Nạp nhiều đăng ký kênh thị trường',ssi_paging_and_params:'Kiểm tra phân trang và tham số SSI',ssi_version_configurable:'Cho phép cấu hình phiên bản SSI',ssi_lists_all_market_securities:'Lấy danh mục cổ phiếu toàn thị trường từ SSI',ssi_retry_on_5xx_then_success_and_401_refresh:'SSI thử lại lỗi 5xx và làm mới token khi gặp 401',ssi_error_status_and_exhausted_retries:'Xử lý trạng thái lỗi và hết lượt thử lại SSI',ssi_index_components_flatten:'Chuẩn hóa danh sách thành phần chỉ số SSI',rate_limiter_spacing:'Kiểm tra khoảng cách giữa các lần gọi API',neo_requires_config_and_never_places_orders:'NEO yêu cầu cấu hình và không có chức năng đặt lệnh',chain_primary_ok_never_calls_backup:'Không gọi dự phòng khi nguồn chính hoạt động',chain_fallback_on_error_and_on_suspicious_empty:'Chuyển dự phòng khi lỗi hoặc phản hồi rỗng bất thường',chain_both_fail_raises_and_both_empty_is_not_error:'Phân biệt cả hai nguồn lỗi với cả hai nguồn trả rỗng',chain_circuit_breaker_skips_primary_then_recovers:'Cầu dao tạm bỏ qua nguồn chính và cho phép phục hồi',retry_script_exists_and_is_read_only_market_logic:'Script thu lại chỉ sử dụng thao tác đọc dữ liệu thị trường',spec_uses_20_day_factors_and_proxy_supply_demand:'SPEC dùng yếu tố 20 phiên và cung–cầu ước lượng',locked_candle_uses_previous_close_fallback:'Phiên khóa biên độ dùng đóng cửa trước khi thiếu tham chiếu',evaluation_rejects_missing_lock:'Từ chối đánh giá khi chưa có khóa',data_lock_detects_old_mutation_but_ignores_new_sessions:'Khóa phát hiện thay đổi lịch sử và cho phép phiên mới',future_event_excluded_without_changing_past_factor:'Loại sự kiện giá tương lai mà không đổi yếu tố quá khứ',market_universe_keeps_active_common_stocks_only:'Danh mục chỉ giữ cổ phiếu phổ thông đang hoạt động',frontend_dirty_and_different_head_do_not_fail_scoped_gate:'Thay đổi ngoài phạm vi khóa không tự làm cổng phạm vi thất bại',validation_detects_planted_signal_and_null_is_near_zero:'Kiểm chứng nhận diện tín hiệu cài sẵn và mẫu không tín hiệu',newey_west_wider_than_naive_for_autocorrelated_series:'Newey–West điều chỉnh tương quan chuỗi',forward_returns_are_future_only_and_end_nan:'Lợi suất kỳ hạn chỉ dùng tương lai và giữ thiếu ở cuối mẫu',api_endpoints:'Kiểm tra các API, tham số và trạng thái lỗi',settings_numeric_types_from_yaml:'Đọc đúng kiểu số từ cấu hình YAML'
};
const frontTitles:Record<string,string>={
 'audit evidence states shows loading':'Hiển thị trạng thái đang tải bằng chứng','audit evidence states shows error':'Hiển thị lỗi tải bằng chứng','audit evidence states shows empty':'Hiển thị khi chưa có bằng chứng','audit evidence states shows data':'Hiển thị bằng chứng đã có','audit evidence states keeps fault fixtures separate from real events':'Tách dữ liệu giả lập khỏi sự kiện thực','audit evidence states highlights FAIL with icon and text':'Làm nổi bật FAIL bằng biểu tượng và chữ','GET API client requires API URL':'Yêu cầu cấu hình URL API','GET API client validates response structure':'Xác minh cấu trúc phản hồi API','GET API client retries server failures twice':'Thử lại khi máy chủ gặp lỗi','GET API client does not retry client failures':'Không thử lại với lỗi phía máy khách','Vietnamese formatting preserves missing values':'Định dạng tiếng Việt giữ nguyên dữ liệu thiếu','Vietnamese formatting formats positive and negative values':'Định dạng số dương và âm theo tiếng Việt','Vietnamese formatting formats ISO dates in Vietnam':'Hiển thị ngày ISO theo múi giờ Việt Nam','Vietnamese formatting escapes CSV and spreadsheet formulas':'Xuất CSV an toàn với công thức bảng tính','calculates signed Pearson correlation and ignores paired nulls':'Tính tương quan Pearson có dấu và bỏ cặp thiếu','does not invent correlations for small or constant samples':'Không tạo tương quan khi mẫu nhỏ hoặc không biến thiên','trailing MA20 uses preceding observations even when the chart shows only the last 20':'MA20 dùng đủ dữ liệu trước cửa sổ biểu đồ','trailing MA20 does not invent missing closes or average a partial window':'MA20 không điền giá thiếu hoặc lấy trung bình cửa sổ chưa đủ','EOD detail metrics uses reference price before previous close':'Chỉ số EOD ưu tiên giá tham chiếu trước đóng cửa liền trước','EOD detail metrics falls back only to the preceding close and leaves unknown changes missing':'Chỉ dùng đóng cửa liền trước khi cần, giữ thiếu nếu chưa rõ biến động','EOD detail metrics preserves negative foreign flow and does not replace missing flow with zero':'Giữ ngoại ròng âm và không thay dữ liệu ngoại thiếu bằng 0','EOD detail metrics distinguishes unknown observations from zero-volume and locked sessions':'Phân biệt thiếu quan sát, khối lượng 0 và khóa biên độ','EOD detail metrics limits checks to the last twenty available sessions':'Giới hạn kiểm tra trong cửa sổ quan sát gần nhất'
};
const faultContent:Record<string,string[]>={
 'FI-01':['SSI hết thời gian chờ','Chèn lỗi hết thời gian chờ đến khi hết lượt thử','Chuyển sang NEO; ghi dữ liệu với source=neo'],
 'FI-02':['SSI trả lỗi HTTP 5xx','Chèn HTTP 503 liên tiếp','Cầu dao mở và tạm bỏ qua SSI'],
 'FI-03':['SSI trả HTTP 401','Token hết hạn, vẫn lỗi sau khi làm mới','Làm mới một lần rồi chuyển NEO'],
 'FI-04':['Nguồn trả rỗng','Cả hai nguồn trả rỗng khi nạp lịch sử ngày nghỉ','Thử dự phòng khi rỗng bất thường; cả hai rỗng không bị coi là lỗi'],
 'FI-05':['Phản hồi sai cấu trúc','Bản ghi SSI thiếu mã hoặc ngày','Lớp xác minh từ chối cấu trúc lỗi và dùng NEO'],
 'FI-06':['Cả hai nguồn lỗi','Chèn lỗi vào cả hai nhà cung cấp','Ghi failed, không lưu dở dang dữ liệu cổ phiếu'],
 'FI-07':['Nguồn chính phục hồi','Kết thúc thời gian chờ của cầu dao','Quay lại sử dụng SSI'],
 'FI-08':['API giới hạn tần suất HTTP 429','Trả 429 rồi phản hồi thành công','Chờ lùi lũy tiến và tuân thủ giới hạn tần suất'],
 'FI-09':['Ghi trùng dữ liệu','Lặp cùng mã và ngày','Chỉ giữ một bản ghi, không nhân đôi'],
 'FI-10':['Cập nhật muộn vào dữ liệu khóa','Giá đổi tại hoặc trước ngày chốt','Giữ bản ghi cũ và ghi cảnh báo ở DB phụ trợ'],
 'FI-11':['Giá hai nguồn chênh lệch','Chênh lệch vượt ngưỡng đối chiếu','Gắn cờ sai khác, không âm thầm chọn một mức giá'],
 'FI-12':['Giá đóng cửa không hợp lệ','Giá âm, thiếu hoặc NaN','Bộ kiểm tra chất lượng loại bản ghi lỗi']
};
export const summaryLabels:Record<string,string>={total:'Tổng số ca',passed:'Đạt',failed:'Không đạt',skipped:'Bỏ qua',python_total:'Ca Python',frontend_total:'Ca giao diện',PASS:'Đạt (PASS)',FAIL:'Không đạt (FAIL)',WARN:'Cảnh báo (WARN)'};
export function auditText(value:unknown):string{
 if(value==null)return 'Chưa có';
 if(typeof value==='object')return JSON.stringify(value,(_key,v)=>typeof v==='string'?(phrases[v]??v):v);
 const text=String(value);
 if(phrases[text])return phrases[text];
 if(text.startsWith('All assertions in '))return 'Tất cả phép kiểm tra tại '+text.slice(18).replace(' pass (auto-registered existing test)',' đều đạt (ca có sẵn được đăng ký tự động)');
 return text;
}
export function auditTitle(row:Record<string,any>):string{
 const key=String(row.nodeid??'').split('::').at(-1)?.replace(/^test_/,'').split('[')[0]??'';
 const title=String(row.title??'');
 return faultContent[row.tc_id]?.[0]??frontTitles[title]??testTitles[key]??phrases[title]??(title.startsWith('test ')?testTitles[title.slice(5).replaceAll(' ','_').split('[')[0]]:undefined)??`Kiểm tra theo ca ${row.tc_id??''}`;
}
export function auditCell(row:Record<string,any>,key:string):string{
 if(key==='title')return auditTitle(row);
 if(row.check_id==='C-06'&&key==='actual'&&Array.isArray(row.actual))return row.actual.map((r:Record<string,any>)=>`Trích dẫn tại ${r.file}:${r.line}`).join('; ');
 const fault=faultContent[row.scenario_id??row.tc_id];
 if(fault&&['description','injected_fault','expected'].includes(key))return fault[['description','injected_fault','expected'].indexOf(key)];
 return auditText(row[key]);
}
