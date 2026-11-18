# Data quality summary

- Run: `20261118T100204+0700-8029ac23`
- Database: `C:\Users\THANH NHA\Documents\stock-screener\stock-screener\data\screener.db`
- Raw rows: **62,013**; issues: **40,128**; clean rows: **62,013**
- Factors: **99,332**; scores: **99,332**

## Automatic decisions

- `rel_mom_dropped`: **1** (corr=0.9667 if available)
- `foreign_group_enabled`: **1** (incident_days=0/75, share=0.00%)
- `regime_normalization`: **0** (3G delta=-1.26% if available)

## Outputs

- `reports/dq_*.csv`
- `reports/dq_features_latest.csv`
- `reports/dq_scores_latest.csv`