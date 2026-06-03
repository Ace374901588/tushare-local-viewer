CREATE DATABASE IF NOT EXISTS tushare_data DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tushare_data;

CREATE TABLE IF NOT EXISTS tushare_stock_basic (
  ts_code VARCHAR(16) NOT NULL,
  symbol VARCHAR(16) NULL,
  name VARCHAR(64) NULL,
  area VARCHAR(64) NULL,
  industry VARCHAR(128) NULL,
  market VARCHAR(32) NULL,
  list_date CHAR(8) NULL,
  delist_date CHAR(8) NULL,
  source_api VARCHAR(64) NULL,
  fetch_batch_id VARCHAR(64) NULL,
  fetched_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (ts_code),
  KEY idx_tushare_stock_basic_list_date (list_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
