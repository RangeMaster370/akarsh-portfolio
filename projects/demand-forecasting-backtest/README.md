# Demand forecasting backtest

A rolling-origin backtest of four forecasting approaches on **synthetic** weekly retail demand, with prediction intervals, estimation of promotion and price effects, and anomaly detection. Built October 2026 as a practice project. The data come from a generator with known drivers; they are not real client data.

**Not done:** no neural forecasters (N-BEATS, N-HiTS, TFT), no time-series foundation models, no deployment to a cloud, no MLOps tooling, no real data.

## What it does
- 20 series of 260 weeks with trend, yearly seasonality, a known promotion uplift, a known price elasticity and noise.
- Models: seasonal naive, ETS (statsmodels), ARIMA with Fourier terms and promotion and price regressors, and one global LightGBM model (direct multi-horizon with quantile models for 80 % intervals).
- Rolling-origin backtest: 6 origins, 13-week horizon; every model sees only weeks up to its origin. Metrics: MASE, sMAPE, 80 % interval coverage and width. Bootstrap confidence intervals over series.
- Effect estimation: log-linear regression for promotion uplift and price elasticity, compared with the known truth.
- Anomaly detection with a robust z-score of the regression residuals.

## Results (from `results/summary.json`)
- MASE: seasonal naive 1.15, ETS 1.02, LightGBM 0.62, ARIMA with regressors 0.52. Lower is better.
- ARIMA with the promotion and price regressors is best here partly because the generator is log-linear in those drivers, so the result favours it. LightGBM beat ETS in all 20 series (MASE difference 0.40, 95 % CI 0.33 to 0.48).
- 80 % intervals cover less than 80 %: ETS 0.69, ARIMA 0.77, LightGBM 0.70. All are too narrow.
- Promotion uplift recovered with a mean absolute error of 0.028 on the log scale, price elasticity with 0.146.
- Anomalies: 59 of 60 injected anomalies found, 2 false alarms.

## Run
```
pip install -r requirements.txt
python3 -m pytest -q tests
python3 src/run_all.py      # about 6 minutes
```
See `docs/METHOD.md`.
