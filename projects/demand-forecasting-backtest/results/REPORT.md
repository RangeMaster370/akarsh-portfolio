# Results

Synthetic weekly demand, 20 series, rolling-origin backtest with 6 origins and a 13-week horizon.

| model | MASE (95 % bootstrap CI over series) | sMAPE | 80 % interval coverage | relative width |
|---|---|---|---|---|
| seasonal naive | 1.148 (1.093 to 1.202) | 0.182 | n/a | n/a |
| ETS | 1.021 (0.953 to 1.105) | 0.163 | 0.69 | 0.39 |
| ARIMA + Fourier | 0.522 (0.498 to 0.544) | 0.086 | 0.77 | 0.22 |
| LightGBM (global) | 0.623 (0.594 to 0.651) | 0.103 | 0.70 | 0.27 |

ETS minus LightGBM MASE: 0.398 (95 % CI 0.331 to 0.477); LightGBM better in 20 of 20 series.
Fallbacks to seasonal naive: {'ets': 0, 'arima': 0}.
Promotion effect: mean absolute error 0.028 (log scale), 95 % CI covers truth in 95% of series. Price elasticity: error 0.146, coverage 100%.
Anomalies: 59 of 60 found, 2 false alarms (precision 0.97, recall 0.98).
