DROP TABLE IF EXISTS stg_fund; DROP TABLE IF EXISTS stg_holdings; DROP TABLE IF EXISTS stg_fx; DROP TABLE IF EXISTS h_checked;

CREATE TABLE stg_fund AS
SELECT accession, series_name, series_id, period, CAST(tot_assets AS REAL) AS tot_assets, CAST(tot_liabs AS REAL) AS tot_liabs,
       CAST(net_assets AS REAL) AS net_assets
FROM raw_fund WHERE IS_NUMBER(net_assets) AND CAST(net_assets AS REAL) > 0;
INSERT INTO rejects SELECT 'fund', accession, 'net_assets_missing_or_not_positive' FROM raw_fund WHERE NOT (IS_NUMBER(net_assets) AND CAST(net_assets AS REAL) > 0);

CREATE TEMP TABLE h_checked AS
SELECT h.*, ROW_NUMBER() OVER (PARTITION BY accession, COALESCE(isin, other_id, name), balance, val_usd ORDER BY holding_no) AS occurrence,
  CASE
    WHEN accession NOT IN (SELECT accession FROM stg_fund) THEN 'fund_rejected'
    WHEN COALESCE(name, '') = '' OR COALESCE(val_usd, '') = '' OR COALESCE(pct_val, '') = '' OR COALESCE(balance, '') = '' THEN 'missing_value'
    WHEN NOT IS_NUMBER(val_usd) OR NOT IS_NUMBER(pct_val) OR NOT IS_NUMBER(balance) OR (exchange_rt IS NOT NULL AND NOT IS_NUMBER(exchange_rt)) THEN 'not_numeric'
    WHEN COALESCE(cur_cd, '') = '' THEN 'missing_currency'
  END AS reason
FROM raw_holdings h;

INSERT INTO rejects SELECT 'holdings', accession || '#' || holding_no, reason FROM h_checked WHERE reason IS NOT NULL;
INSERT INTO rejects SELECT 'holdings', accession || '#' || holding_no, 'duplicate_holding' FROM h_checked WHERE reason IS NULL AND occurrence > 1;

CREATE TABLE stg_holdings AS
SELECT accession, holding_no, name, NULLIF(NULLIF(lei, 'N/A'), '') AS lei, isin, other_id, CAST(balance AS REAL) AS balance, units,
       cur_cd, CAST(exchange_rt AS REAL) AS exchange_rt, CAST(val_usd AS REAL) AS val_usd, CAST(pct_val AS REAL) AS pct_val,
       asset_cat, issuer_cat, inv_country
FROM h_checked WHERE reason IS NULL AND occurrence = 1;

CREATE TABLE stg_fx AS
SELECT rate_date, currency, CAST(per_eur AS REAL) AS per_eur FROM raw_fx WHERE IS_NUMBER(per_eur) AND CAST(per_eur AS REAL) > 0;
INSERT INTO rejects SELECT 'fx', rate_date || '|' || currency, 'not_numeric' FROM raw_fx WHERE NOT (IS_NUMBER(per_eur) AND CAST(per_eur AS REAL) > 0);
-- ECB reference rates are quoted per euro, so the euro itself is 1 on every ECB business day
INSERT INTO stg_fx SELECT DISTINCT rate_date, 'EUR', 1.0 FROM stg_fx WHERE currency = 'USD';
