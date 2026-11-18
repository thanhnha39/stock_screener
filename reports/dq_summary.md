# Data quality summary

- Run: `20261118T103736+0700-b4cfd265`
- Database: `C:\Users\THANH NHA\Documents\stock-screener\stock-screener\data\screener.db`
- Raw rows: **62,799**; issues: **40,614**; clean rows: **62,799**
- Factors: **99,408**; scores: **99,408**

## Automatic decisions

- `rel_mom_dropped`: **1** (corr=0.9676 if available)
- `foreign_group_enabled`: **1** (incident_days=0/76, share=0.00%)
- `regime_normalization`: **0** (3G delta=-1.31% if available)

## Outputs

- `reports/dq_*.csv`
- `reports/dq_features_latest.csv`
- `reports/dq_scores_latest.csv`