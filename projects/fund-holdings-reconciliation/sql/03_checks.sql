-- Findings on rows that stay in use. Thresholds are parameters bound from Python (:fx_bps, :pct_tol, :name_min).
DROP TABLE IF EXISTS fx_compare;

INSERT INTO dq_issues SELECT 'lei_checksum', accession, holding_no, lei FROM stg_holdings WHERE lei IS NOT NULL AND NOT LEI_OK(lei);
INSERT INTO dq_issues SELECT 'isin_check_digit', accession, holding_no, isin FROM stg_holdings WHERE isin IS NOT NULL AND NOT ISIN_OK(isin);
INSERT INTO dq_issues SELECT 'no_lei', accession, holding_no, name FROM stg_holdings WHERE lei IS NULL AND asset_cat IN ('EC', 'EP');

-- pctVal must equal valUSD / netAssets * 100 as filed
INSERT INTO dq_issues
SELECT 'pct_of_net_assets_mismatch', h.accession, h.holding_no, printf('filed %.6f, recomputed %.6f', h.pct_val, h.val_usd / f.net_assets * 100)
FROM stg_holdings h JOIN stg_fund f USING (accession)
WHERE ABS(h.pct_val - h.val_usd / f.net_assets * 100) > :pct_tol;

-- Exchange rates, one row per filing and currency.
-- fund_rate: the fund's rate in currency per USD. ecb_rate: the ECB cross rate (currency per EUR / USD per EUR) on the last
-- ECB day on or before period end. The ECB fixes at 14:15 CET while US funds usually value at the 16:00 London close,
-- so some difference is expected; the band flags differences larger than that for review, not as errors.
CREATE TABLE fx_compare AS
WITH r AS (
  SELECT h.accession, f.period, h.cur_cd, MIN(h.exchange_rt) AS fund_rate, MAX(h.exchange_rt) AS fund_rate_max, COUNT(*) AS holdings
  FROM stg_holdings h JOIN stg_fund f USING (accession) WHERE h.cur_cd <> 'USD' GROUP BY h.accession, h.cur_cd),
e AS (
  SELECT r.*, (SELECT MAX(rate_date) FROM stg_fx WHERE rate_date <= r.period AND currency = r.cur_cd) AS ecb_date FROM r)
SELECT e.*, c.per_eur / u.per_eur AS ecb_rate
FROM e LEFT JOIN stg_fx c ON c.rate_date = e.ecb_date AND c.currency = e.cur_cd
       LEFT JOIN stg_fx u ON u.rate_date = e.ecb_date AND u.currency = 'USD';

DROP TABLE IF EXISTS fx_findings;
CREATE TABLE fx_findings AS
SELECT accession, period, cur_cd, holdings, fund_rate, ecb_rate,
       (fund_rate / ecb_rate - 1) * 10000 AS dev_vs_ecb_bp
FROM fx_compare WHERE ecb_rate IS NOT NULL AND fund_rate IS NOT NULL;

INSERT INTO dq_issues SELECT 'no_reference_rate', h.accession, h.holding_no, h.cur_cd FROM stg_holdings h JOIN fx_compare c ON c.accession = h.accession AND c.cur_cd = h.cur_cd WHERE c.ecb_rate IS NULL;
INSERT INTO dq_issues SELECT 'no_fund_rate', accession, holding_no, cur_cd FROM stg_holdings WHERE cur_cd <> 'USD' AND exchange_rt IS NULL;
INSERT INTO dq_issues SELECT 'fund_rate_differs_within_filing', accession, NULL, cur_cd FROM fx_compare WHERE fund_rate_max - fund_rate > 1e-9;
INSERT INTO dq_issues
SELECT 'fx_outside_band', accession, NULL, printf('%s %s fund %.6f ECB %.6f (%+.1f bp)', period, cur_cd, fund_rate, ecb_rate, dev_vs_ecb_bp)
FROM fx_findings WHERE ABS(dev_vs_ecb_bp) > :fx_bps;
-- the same currency on the same date should carry the same rate in every fund of the same trust
INSERT INTO dq_issues
SELECT 'fund_rate_differs_across_funds', NULL, NULL, period || ' ' || cur_cd || ': ' || MIN(fund_rate) || ' to ' || MAX(fund_rate)
FROM fx_compare GROUP BY period, cur_cd HAVING MAX(fund_rate) - MIN(fund_rate) > 1e-9;

-- LEI against the GLEIF golden copy
INSERT INTO dq_issues SELECT 'lei_not_in_gleif', accession, holding_no, lei FROM stg_holdings
WHERE lei IS NOT NULL AND LEI_OK(lei) AND lei NOT IN (SELECT lei FROM raw_lei);
INSERT INTO dq_issues SELECT 'lei_registration_not_issued', h.accession, h.holding_no, l.registration_status
FROM stg_holdings h JOIN raw_lei l USING (lei) WHERE l.registration_status <> 'ISSUED';
INSERT INTO dq_issues SELECT 'lei_entity_not_active', h.accession, h.holding_no, l.entity_status
FROM stg_holdings h JOIN raw_lei l USING (lei) WHERE l.entity_status <> 'ACTIVE';
INSERT INTO dq_issues SELECT 'lei_name_mismatch', h.accession, h.holding_no, h.name || ' | ' || l.legal_name
FROM stg_holdings h JOIN raw_lei l USING (lei) WHERE NAME_SIM(h.name, l.legal_name, l.other_names) < :name_min;
INSERT INTO dq_issues SELECT 'country_differs_from_lei_legal_address', h.accession, h.holding_no, h.inv_country || ' vs ' || l.legal_country
FROM stg_holdings h JOIN raw_lei l USING (lei) WHERE h.inv_country <> l.legal_country;
