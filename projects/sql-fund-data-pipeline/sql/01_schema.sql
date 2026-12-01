DROP TABLE IF EXISTS raw_prices; DROP TABLE IF EXISTS raw_trades; DROP TABLE IF EXISTS dim_security; DROP TABLE IF EXISTS dim_fund;
DROP TABLE IF EXISTS stg_prices; DROP TABLE IF EXISTS stg_trades; DROP TABLE IF EXISTS rejects;
CREATE TABLE raw_prices (price_date TEXT, security_id TEXT, close TEXT);
CREATE TABLE raw_trades (trade_id TEXT, trade_date TEXT, fund_id TEXT, security_id TEXT, side TEXT, quantity TEXT, price TEXT);
CREATE TABLE dim_security (security_id TEXT PRIMARY KEY, name TEXT NOT NULL, currency TEXT NOT NULL);
CREATE TABLE dim_fund (fund_id TEXT PRIMARY KEY, name TEXT NOT NULL);
-- every rejected raw row, with the raw table's rowid so it can be traced back to the exact input line
CREATE TABLE rejects (source TEXT NOT NULL, raw_rowid INTEGER NOT NULL, row_key TEXT NOT NULL, reason TEXT NOT NULL);
