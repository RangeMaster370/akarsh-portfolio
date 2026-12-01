-- IS_NUMBER(x) is registered from Python: optional minus sign, digits, optional decimal part.
-- (A GLOB such as '[0-9]*' would accept '12abc', and CAST would silently turn it into 12.)
DROP TABLE IF EXISTS price_checked; DROP TABLE IF EXISTS price_valid; DROP TABLE IF EXISTS numbered;

-- prices, step 1: first failing row rule
CREATE TEMP TABLE price_checked AS
SELECT rowid AS rn, price_date, security_id, close,
  CASE
    WHEN COALESCE(price_date, '') = '' OR COALESCE(security_id, '') = '' OR COALESCE(close, '') = '' THEN 'missing_value'
    WHEN NOT IS_NUMBER(close) THEN 'not_numeric'
    WHEN CAST(close AS REAL) <= 0 THEN 'non_positive_price'
    WHEN security_id NOT IN (SELECT security_id FROM dim_security) THEN 'unknown_security'
  END AS reason
FROM raw_prices;

-- prices, step 2: among valid rows, the same security and day must have one close.
-- Different closes for one key are all rejected (the pipeline does not guess); exact repeats keep the first row.
CREATE TEMP TABLE price_valid AS
SELECT rn, price_date, security_id, CAST(close AS REAL) AS close,
       MIN(CAST(close AS REAL)) OVER w AS lo, MAX(CAST(close AS REAL)) OVER w AS hi,
       ROW_NUMBER() OVER (PARTITION BY price_date, security_id ORDER BY rn) AS occurrence
FROM price_checked WHERE reason IS NULL
WINDOW w AS (PARTITION BY price_date, security_id);

INSERT INTO rejects (source, raw_rowid, row_key, reason)
SELECT 'prices', rn, COALESCE(price_date, '') || '|' || COALESCE(security_id, ''), reason FROM price_checked WHERE reason IS NOT NULL;
INSERT INTO rejects (source, raw_rowid, row_key, reason)
SELECT 'prices', rn, price_date || '|' || security_id, CASE WHEN lo <> hi THEN 'conflicting_close' ELSE 'duplicate_row' END
FROM price_valid WHERE lo <> hi OR occurrence > 1;

CREATE TABLE stg_prices AS
SELECT price_date, security_id, close FROM price_valid WHERE lo = hi AND occurrence = 1;

-- trades: first failing rule per raw row (rows are numbered so duplicates can be told apart)
CREATE TEMP TABLE numbered AS
SELECT rowid AS rn, *, ROW_NUMBER() OVER (PARTITION BY trade_id ORDER BY rowid) AS id_occurrence FROM raw_trades;

INSERT INTO rejects (source, raw_rowid, row_key, reason)
SELECT 'trades', rn, COALESCE(trade_id, ''), reason FROM (
  SELECT rn, trade_id,
    CASE
      WHEN COALESCE(trade_id, '') = '' OR COALESCE(trade_date, '') = '' OR COALESCE(fund_id, '') = '' OR COALESCE(security_id, '') = ''
           OR COALESCE(side, '') = '' OR COALESCE(quantity, '') = '' OR COALESCE(price, '') = '' THEN 'missing_value'
      WHEN id_occurrence > 1 THEN 'duplicate_id'
      WHEN side NOT IN ('BUY', 'SELL') THEN 'invalid_side'
      WHEN NOT IS_NUMBER(quantity) OR NOT IS_NUMBER(price) THEN 'not_numeric'
      WHEN CAST(quantity AS REAL) <= 0 THEN 'non_positive_quantity'
      WHEN CAST(price AS REAL) <= 0 THEN 'non_positive_price'
      WHEN security_id NOT IN (SELECT security_id FROM dim_security) OR fund_id NOT IN (SELECT fund_id FROM dim_fund) THEN 'unknown_security'
      WHEN trade_date NOT IN (SELECT DISTINCT price_date FROM stg_prices) THEN 'not_a_business_day'
      WHEN NOT EXISTS (SELECT 1 FROM stg_prices p WHERE p.price_date = n.trade_date AND p.security_id = n.security_id) THEN 'no_price_for_day'
      WHEN ABS(CAST(price AS REAL) / (SELECT close FROM stg_prices p WHERE p.price_date = n.trade_date AND p.security_id = n.security_id) - 1) > 0.05 THEN 'price_outside_band'
    END AS reason
  FROM numbered n
) WHERE reason IS NOT NULL;

CREATE TABLE stg_trades AS
SELECT trade_id, trade_date, fund_id, security_id, side, CAST(quantity AS REAL) AS quantity, CAST(price AS REAL) AS price,
       CASE side WHEN 'BUY' THEN 1.0 ELSE -1.0 END * CAST(quantity AS REAL) AS signed_qty
FROM numbered WHERE rn NOT IN (SELECT raw_rowid FROM rejects WHERE source = 'trades');
