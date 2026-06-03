CREATE DATABASE IF NOT EXISTS tushare_data DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tushare_data;

CREATE TABLE IF NOT EXISTS tushare_trade_cal (
  exchange VARCHAR(16) NOT NULL,
  cal_date CHAR(8) NOT NULL,
  is_open TINYINT NOT NULL,
  pretrade_date CHAR(8) NULL,
  source_api VARCHAR(64) NULL,
  fetch_batch_id VARCHAR(64) NULL,
  fetched_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (exchange, cal_date),
  KEY idx_tushare_trade_cal_cal_date (cal_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
