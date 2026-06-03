CREATE DATABASE IF NOT EXISTS tushare_data DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tushare_data;

CREATE TABLE IF NOT EXISTS tushare_daily (
  ts_code VARCHAR(16) NOT NULL,
  trade_date CHAR(8) NOT NULL,
  open DECIMAL(18,4) NULL,
  high DECIMAL(18,4) NULL,
  low DECIMAL(18,4) NULL,
  close DECIMAL(18,4) NULL,
  vol DECIMAL(24,4) NULL,
  amount DECIMAL(24,4) NULL,
  source_api VARCHAR(64) NULL,
  fetch_batch_id VARCHAR(64) NULL,
  fetched_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (ts_code, trade_date),
  KEY idx_tushare_daily_trade_date (trade_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
