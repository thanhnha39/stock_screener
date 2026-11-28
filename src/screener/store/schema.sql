-- Moi ngay luu dang ISO yyyy-mm-dd; thoi diem thu luu ISO co offset +07:00
CREATE TABLE IF NOT EXISTS raw_responses(           -- JSON goc: bang chung tai lap
  id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, endpoint TEXT, symbol TEXT,
  from_date TEXT, to_date TEXT, fetched_at TEXT, n_rows INTEGER, payload TEXT
);
CREATE TABLE IF NOT EXISTS universe(
  index_code TEXT, symbol TEXT, asof_date TEXT, listed_shares REAL, source TEXT,
  exchange TEXT, sector TEXT, status TEXT,
  PRIMARY KEY(index_code, symbol, asof_date)
);
CREATE TABLE IF NOT EXISTS symbols(
  ticker TEXT PRIMARY KEY,
  exchange TEXT,
  sector TEXT,
  status TEXT,
  listed_shares REAL,
  asof_date TEXT,
  source TEXT
);
CREATE TABLE IF NOT EXISTS daily_stock(
  symbol TEXT NOT NULL, trade_date TEXT NOT NULL, source TEXT NOT NULL,
  ref_price REAL, ceiling_price REAL, floor_price REAL,
  open REAL, high REAL, low REAL, close REAL, close_adj REAL, avg_price REAL,
  volume REAL, value REAL, deal_vol REAL, deal_val REAL,
  f_buy_vol REAL, f_sell_vol REAL, f_buy_val REAL, f_sell_val REAL, f_net_vol REAL, f_net_val REAL, f_room REAL,
  buy_trades REAL, buy_trade_vol REAL, sell_trades REAL, sell_trade_vol REAL,
  total_traded_vol REAL, total_traded_val REAL,
  f_missing INTEGER DEFAULT 0,
  collection_mode TEXT, collected_at TEXT,
  PRIMARY KEY(symbol, trade_date, source)
);
CREATE INDEX IF NOT EXISTS ix_ds_date ON daily_stock(trade_date);
CREATE TABLE IF NOT EXISTS index_daily(
  index_id TEXT NOT NULL, trade_date TEXT NOT NULL, source TEXT NOT NULL,
  index_value REAL, change REAL, ratio_change REAL, total_match_vol REAL, total_match_val REAL,
  advances INTEGER, declines INTEGER, no_changes INTEGER, ceilings INTEGER, floors INTEGER,
  collection_mode TEXT, collected_at TEXT,
  PRIMARY KEY(index_id, trade_date, source)
);
CREATE TABLE IF NOT EXISTS collection_log(
  ts TEXT, job TEXT, symbol TEXT, source TEXT, status TEXT, n_rows INTEGER, detail TEXT
);
CREATE TABLE IF NOT EXISTS quality_log(
  ts TEXT, symbol TEXT, trade_date TEXT, kind TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS factor_values(
  symbol TEXT NOT NULL, trade_date TEXT NOT NULL, factor TEXT NOT NULL, value REAL,
  PRIMARY KEY(symbol, trade_date, factor)
);
CREATE TABLE IF NOT EXISTS scores(
  symbol TEXT NOT NULL, trade_date TEXT NOT NULL, rank INTEGER, score REAL,
  s_momentum REAL, s_liquidity REAL, s_foreign REAL, s_supply_demand REAL,
  n_groups INTEGER, excluded_reason TEXT, explanation TEXT,
  PRIMARY KEY(symbol, trade_date)
);
CREATE TABLE IF NOT EXISTS ic_daily(
  trade_date TEXT, horizon INTEGER, ic REAL, n INTEGER, PRIMARY KEY(trade_date, horizon)
);
CREATE TABLE IF NOT EXISTS validation_summary(
  key TEXT PRIMARY KEY, value TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS runs(
  run_id TEXT PRIMARY KEY,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  pipeline TEXT NOT NULL,
  db_path TEXT NOT NULL,
  rel_mom_corr REAL,
  rel_mom_dropped INTEGER,
  incident_days INTEGER,
  total_days INTEGER,
  incident_days_share REAL,
  foreign_group_enabled INTEGER,
  three_g_share_all REAL,
  three_g_share_top20 REAL,
  three_g_share_delta REAL,
  regime_normalization INTEGER,
  dq_rows INTEGER,
  factor_rows INTEGER,
  score_rows INTEGER,
  eligible_rows INTEGER,
  status TEXT NOT NULL,
  details TEXT
);
CREATE TABLE IF NOT EXISTS foreign_incident_days(
  trade_date TEXT PRIMARY KEY,
  top_n INTEGER NOT NULL,
  top_count INTEGER NOT NULL,
  missing_count INTEGER NOT NULL,
  missing_share REAL NOT NULL,
  incident INTEGER NOT NULL,
  method TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS latest_scores(
  symbol TEXT PRIMARY KEY,
  trade_date TEXT NOT NULL,
  exchange TEXT,
  sector TEXT,
  eligible INTEGER NOT NULL,
  exclusion_reason TEXT,
  composite REAL,
  pct REAL,
  regime TEXT,
  g_momentum REAL,
  g_liquidity REAL,
  g_foreign REAL,
  g_supply_demand REAL,
  avg_value_20d REAL,
  hist_days INTEGER,
  mom_20 REAL,
  explanation TEXT
);
CREATE TABLE IF NOT EXISTS latest_factors(
  symbol TEXT PRIMARY KEY,
  trade_date TEXT NOT NULL,
  exchange TEXT,
  sector TEXT,
  row_present INTEGER,
  hist_days INTEGER,
  avg_value_20d REAL,
  zero_vol_20 REAL,
  n_locked_20 REAL,
  flag_exrights_suspect INTEGER,
  mom_20 REAL,
  rel_mom_20 REAL,
  sharpe_20 REAL,
  liq_value_20 REAL,
  vol_surge_20 REAL,
  amihud_20 REAL,
  fnet_5 REAL,
  fnet_10 REAL,
  fbuy_days_10 REAL,
  clv_5 REAL,
  bp_5 REAL
);

CREATE TABLE IF NOT EXISTS historical_factors(
  symbol TEXT NOT NULL,
  trade_date TEXT NOT NULL,
  exchange TEXT,
  sector TEXT,
  row_present INTEGER,
  hist_days INTEGER,
  avg_value_20d REAL,
  zero_vol_20 REAL,
  n_locked_20 REAL,
  flag_exrights_suspect INTEGER,
  mom_20 REAL,
  rel_mom_20 REAL,
  sharpe_20 REAL,
  liq_value_20 REAL,
  vol_surge_20 REAL,
  amihud_20 REAL,
  fnet_5 REAL,
  fnet_10 REAL,
  fbuy_days_10 REAL,
  clv_5 REAL,
  bp_5 REAL,
  PRIMARY KEY(symbol, trade_date)
);
CREATE INDEX IF NOT EXISTS ix_historical_factors_date ON historical_factors(trade_date);
