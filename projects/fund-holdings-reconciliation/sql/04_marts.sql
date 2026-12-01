DROP TABLE IF EXISTS mart_fund_reconciliation; DROP TABLE IF EXISTS mart_currency_exposure; DROP TABLE IF EXISTS mart_position_changes;

-- holdings against the fund's balance sheet
CREATE TABLE mart_fund_reconciliation AS
SELECT f.accession, f.series_name, f.period, f.net_assets, f.tot_assets,
       COUNT(h.holding_no) AS holdings, SUM(h.val_usd) AS holdings_usd, SUM(h.pct_val) AS holdings_pct,
       SUM(h.val_usd) / f.net_assets * 100 AS holdings_pct_recomputed,
       (SELECT url FROM source_files WHERE source_id = f.accession) AS source_url
FROM stg_fund f LEFT JOIN stg_holdings h USING (accession) GROUP BY f.accession;

-- exposure by currency in USD and EUR (EUR at the ECB USD rate on the last ECB day on or before period end);
-- source_holdings lists the raw rows behind every figure
CREATE TABLE mart_currency_exposure AS
WITH usd AS (
  SELECT f.accession, (SELECT per_eur FROM stg_fx WHERE currency = 'USD' AND rate_date = (SELECT MAX(rate_date) FROM stg_fx WHERE currency = 'USD' AND rate_date <= f.period)) AS usd_per_eur
  FROM stg_fund f)
SELECT f.series_name, f.period, h.cur_cd AS currency, COUNT(*) AS holdings, SUM(h.val_usd) AS value_usd,
       SUM(h.val_usd) / u.usd_per_eur AS value_eur, SUM(h.val_usd) / f.net_assets * 100 AS pct_net_assets,
       f.accession, GROUP_CONCAT(h.holding_no, ',') AS source_holdings
FROM stg_holdings h JOIN stg_fund f USING (accession) JOIN usd u USING (accession)
GROUP BY f.accession, h.cur_cd;

-- quarter-on-quarter change per fund and security (ISIN, else the filer's own id), split into quantity and price/FX effects
CREATE TABLE mart_position_changes AS
WITH k AS (
  SELECT f.series_name, f.period, COALESCE(h.isin, h.other_id, h.name) AS sec_key, h.name, SUM(h.balance) AS balance, SUM(h.val_usd) AS val_usd
  FROM stg_holdings h JOIN stg_fund f USING (accession) GROUP BY 1, 2, 3),
p AS (SELECT series_name, MIN(period) AS p0, MAX(period) AS p1 FROM stg_fund GROUP BY series_name HAVING COUNT(DISTINCT period) = 2),
keys AS (SELECT DISTINCT k.series_name, k.sec_key FROM k JOIN p USING (series_name))
SELECT keys.series_name, keys.sec_key, COALESCE(b.name, a.name) AS name,
       a.balance AS balance_start, b.balance AS balance_end, a.val_usd AS usd_start, b.val_usd AS usd_end,
       CASE WHEN a.balance IS NULL THEN 'new' WHEN b.balance IS NULL THEN 'exited'
            WHEN b.balance > a.balance THEN 'increased' WHEN b.balance < a.balance THEN 'decreased' ELSE 'unchanged' END AS change,
       -- quantity effect at the start price; the rest is price and currency movement
       CASE WHEN a.balance > 0 AND b.balance IS NOT NULL THEN (b.balance - a.balance) * a.val_usd / a.balance END AS quantity_effect_usd,
       CASE WHEN a.balance > 0 AND b.balance IS NOT NULL THEN b.val_usd - a.val_usd - (b.balance - a.balance) * a.val_usd / a.balance END AS price_fx_effect_usd
FROM keys JOIN p USING (series_name)
LEFT JOIN k a ON a.series_name = keys.series_name AND a.sec_key = keys.sec_key AND a.period = p.p0
LEFT JOIN k b ON b.series_name = keys.series_name AND b.sec_key = keys.sec_key AND b.period = p.p1;
