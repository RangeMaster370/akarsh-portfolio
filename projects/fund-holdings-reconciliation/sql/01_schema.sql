DROP TABLE IF EXISTS raw_fund; DROP TABLE IF EXISTS raw_holdings; DROP TABLE IF EXISTS raw_lei; DROP TABLE IF EXISTS raw_fx;
DROP TABLE IF EXISTS source_files; DROP TABLE IF EXISTS rejects; DROP TABLE IF EXISTS dq_issues;
-- every input file, its URL and SHA-256: the root of the lineage
CREATE TABLE source_files (source_id TEXT PRIMARY KEY, kind TEXT NOT NULL, url TEXT NOT NULL, sha256 TEXT NOT NULL);
CREATE TABLE raw_fund (accession TEXT, series_name TEXT, series_id TEXT, period TEXT, tot_assets TEXT, tot_liabs TEXT, net_assets TEXT);
CREATE TABLE raw_holdings (accession TEXT, holding_no INTEGER, name TEXT, lei TEXT, title TEXT, cusip TEXT, isin TEXT, other_id TEXT,
  balance TEXT, units TEXT, cur_cd TEXT, exchange_rt TEXT, val_usd TEXT, pct_val TEXT, asset_cat TEXT, issuer_cat TEXT, inv_country TEXT, payoff TEXT);
CREATE TABLE raw_lei (lei TEXT, legal_name TEXT, other_names TEXT, legal_country TEXT, entity_status TEXT, registration_status TEXT, last_update TEXT);
CREATE TABLE raw_fx (rate_date TEXT, currency TEXT, per_eur TEXT);
-- rows that cannot be used at all
CREATE TABLE rejects (source TEXT NOT NULL, raw_key TEXT NOT NULL, reason TEXT NOT NULL);
-- rows that are used but carry a data-quality finding
CREATE TABLE dq_issues (check_name TEXT NOT NULL, accession TEXT, holding_no INTEGER, detail TEXT);
