# Results

Clean load: 1500 price rows, 900 trades, rejected 0, failed checks 0.
Faulty load: 1505 price rows and 909 trades with 15 faulty rows injected; rejected by source and reason {'prices:conflicting_close': 2, 'prices:duplicate_row': 1, 'prices:non_positive_price': 1, 'prices:not_numeric': 1, 'prices:unknown_security': 1, 'trades:duplicate_id': 1, 'trades:invalid_side': 1, 'trades:missing_value': 1, 'trades:non_positive_price': 1, 'trades:non_positive_quantity': 1, 'trades:not_a_business_day': 1, 'trades:not_numeric': 1, 'trades:price_outside_band': 1, 'trades:unknown_security': 1}; every injected fault rejected with its own reason: True; unexpected rejects: none.
Publish gate: clean build publishable True; faulty build publishable False (failed checks: {'prices_missing_for_calendar': 1}).
SQL marts against an independent NumPy calculation: max absolute difference 0.00e+00 (value), 0.00e+00 (daily return).

| fund | days | total return | max drawdown |
|---|---|---|---|
| F1 | 250 | -0.0467 | -0.0688 |
| F2 | 250 | -0.0162 | -0.0854 |
| F3 | 250 | 0.0045 | -0.0632 |
