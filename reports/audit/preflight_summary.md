> Historical preflight before user decisions; superseded by completion_summary.md. Original findings are retained as evidence.

# Audit preflight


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
