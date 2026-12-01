# Method

## Data generator
Weekly demand for 20 series over 260 weeks: log demand = level + weekly trend + two yearly harmonics + promotion effect (about 0.20) + price elasticity (about -1.2) times log price + Gaussian noise (sd 0.08). Promotions occur in about 12 % of weeks and lower the price by 15 %; promotion and price are known in advance, as in a planned promotional calendar. Three anomalies (x0.5 or x1.6) are injected into the last year of each series and labelled.

## Backtest
Origins at weeks 181, 194, 207, 220, 233 and 246; the forecast horizon is the next 13 weeks. Training data end at the origin. Tests confirm that changing the future values does not change the LightGBM forecast.

## Models
- Seasonal naive: value from 52 weeks earlier.
- ETS: multiplicative error and seasonality, damped additive trend, period 52. Falls back to seasonal naive if the fit fails (none did).
- ARIMA(1,1,1) on log demand with four Fourier pairs, promotion and log price as regressors. The order was chosen on a separate tuning seed, not the evaluation data.
- LightGBM: one global model for all series, direct multi-horizon with the horizon as a feature, scaled lags, seasonal lag, rolling means, week-of-year terms and known promotion and price; two quantile models for the 10 % and 90 % bounds.

## Evaluation
MASE scaled by the in-sample seasonal naive error, sMAPE, empirical coverage and relative width of the 80 % interval. Confidence intervals are bootstrap resamples over the 20 series (origins within a series are not independent, so the intervals are indicative).

## Limits
- The generator favours log-linear models with known regressors; real demand has intermittent sales, stock-outs and unknown drivers.
- Intervals are under-covering; no recalibration (for example conformal) was applied.
- Effect estimates assume promotion and price vary independently of unobserved demand drivers, which is built into the generator and is the hard part in practice.
- Anomaly detection uses full-series residuals, so it is retrospective, not online.

## Next steps
Real public data (for example M5), neural forecasters and time-series foundation models for comparison, conformal intervals, hierarchical reconciliation and deployment behind an API.
