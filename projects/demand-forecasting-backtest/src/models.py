"""Forecasters: seasonal naive, ETS, ARIMA with Fourier terms, global LightGBM (point and quantile)."""
import warnings
import numpy as np
import pandas as pd
import lightgbm as lgb
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.statespace.sarimax import SARIMAX
from .data import HORIZON, week_features
warnings.filterwarnings("ignore")

def seasonal_naive(y, h=HORIZON):
    return np.array([y[len(y) - 52 + (i % 52)] for i in range(h)])

def ets_forecast(y, h=HORIZON, alpha=0.2):
    try:
        res = ETSModel(pd.Series(y, index=pd.date_range("2000-01-02", periods=len(y), freq="W")), error="mul", trend="add", damped_trend=True, seasonal="mul", seasonal_periods=52).fit(disp=False, maxiter=200)
        f = res.get_prediction(start=len(y), end=len(y) + h - 1).summary_frame(alpha=alpha)
        mean, lo, hi = f["mean"].to_numpy(), f["pi_lower"].to_numpy(), f["pi_upper"].to_numpy()
        if not (np.all(np.isfinite(mean)) and np.all(np.isfinite(lo)) and np.all(np.isfinite(hi))): raise ValueError("non-finite")
        return mean, lo, hi, False
    except Exception:
        m = seasonal_naive(y, h); return m, None, None, True

def _exog(weeks, promo, price, K=4):
    cols = [np.sin(2 * np.pi * k * (weeks % 52) / 52) for k in range(1, K + 1)] + [np.cos(2 * np.pi * k * (weeks % 52) / 52) for k in range(1, K + 1)]
    return np.column_stack(cols + [promo, np.log(price / 10.0)])

def arima_forecast(y, promo, price, h=HORIZON, alpha=0.2):
    n = len(y)
    try:
        res = SARIMAX(np.log(y), exog=_exog(np.arange(n), promo[:n], price[:n]), order=(1, 1, 1), enforce_stationarity=False).fit(disp=False, maxiter=100)
        fut = _exog(np.arange(n, n + h), promo[n:n + h], price[n:n + h])
        fc = res.get_forecast(h, exog=fut); ci = fc.conf_int(alpha=alpha)
        return np.exp(fc.predicted_mean), np.exp(ci[:, 0]), np.exp(ci[:, 1]), False
    except Exception:
        m = seasonal_naive(y, h); return m, None, None, True

def _rows(series, T, origins, h_range, predict=False):
    """Feature rows for forecast origins t (info up to and including week t) and horizons h; target week t+h."""
    X, Y, meta = [], [], []
    for s in series:
        y = s["y"]
        for t in origins:
            scale = y[max(0, t - 51):t + 1].mean()
            for h in h_range:
                w = t + h
                if not predict and w > T - 1: continue          # training rows need an observed target
                if t - 51 < 0: continue
                sin, cos = week_features(w)
                X.append([y[t] / scale, y[t - 1] / scale, y[t - 2] / scale, y[t - 3] / scale, y[max(0, w - 52)] / scale if w - 52 <= t else np.nan,
                          y[t - 3:t + 1].mean() / scale, y[t - 12:t + 1].mean() / scale, s["promo"][w], np.log(s["price"][w] / 10.0), float(sin), float(cos), h, s["series"]])
                Y.append(np.nan if predict else y[w] / scale); meta.append((s["series"], t, h, scale))
    return np.array(X, float), np.array(Y, float), meta

PARAMS = dict(n_estimators=250, learning_rate=0.05, num_leaves=15, min_child_samples=20, subsample=0.8, subsample_freq=1, colsample_bytree=0.9, verbose=-1, random_state=0)

def lgbm_fit_predict(series, origin, quantiles=(0.1, 0.9)):
    """Train only on targets observed before `origin` (week index of the last known week). Returns {series: (point, lo, hi)} for the next HORIZON weeks."""
    T = origin + 1                               # weeks 0..origin are known
    trunc = [dict(s, y=s["y"][:T], promo=s["promo"], price=s["price"]) for s in series]
    X, Y, _ = _rows(trunc, T, range(51, T - 1), range(1, HORIZON + 1))
    ok = np.isfinite(Y); X, Y = X[ok], Y[ok]
    point = lgb.LGBMRegressor(**PARAMS).fit(X, Y, categorical_feature=[12])
    qs = {q: lgb.LGBMRegressor(objective="quantile", alpha=q, **PARAMS).fit(X, Y, categorical_feature=[12]) for q in quantiles}
    out = {}
    for s in series:
        Xp, _, meta = _rows([dict(s, y=s["y"][:T])], T, [origin], range(1, HORIZON + 1), predict=True)
        scale = meta[0][3]
        pt = point.predict(Xp) * scale
        lo, hi = qs[quantiles[0]].predict(Xp) * scale, qs[quantiles[-1]].predict(Xp) * scale
        out[s["series"]] = (pt, np.minimum(lo, pt), np.maximum(hi, pt))
    return out
