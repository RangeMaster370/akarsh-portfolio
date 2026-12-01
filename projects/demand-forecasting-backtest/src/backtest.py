"""Rolling-origin backtest: every model sees only weeks up to the origin; targets are the next 13 weeks."""
import numpy as np
from .data import HORIZON
from . import models as M
from .metrics import mase, smape, coverage, width

ORIGINS = [181, 194, 207, 220, 233, 246]     # last known week index; targets follow

def run(series, origins=ORIGINS, with_models=("snaive", "ets", "arima", "lgbm"), keep=None):
    rows = []; fallbacks = {"ets": 0, "arima": 0}; kept = {}
    for o in origins:
        lg = M.lgbm_fit_predict(series, o) if "lgbm" in with_models else None
        for s in series:
            y = s["y"]; train = y[:o + 1]; actual = y[o + 1:o + 1 + HORIZON]; sid = s["series"]
            res = {}
            if "snaive" in with_models: res["snaive"] = (M.seasonal_naive(train), None, None)
            if "ets" in with_models:
                m, lo, hi, fb = M.ets_forecast(train); fallbacks["ets"] += fb; res["ets"] = (m, lo, hi)
            if "arima" in with_models:
                m, lo, hi, fb = M.arima_forecast(train, s["promo"][:o + 1 + HORIZON], s["price"][:o + 1 + HORIZON]); fallbacks["arima"] += fb; res["arima"] = (m, lo, hi)
            if lg is not None: res["lgbm"] = lg[sid]
            if keep == (sid, o): kept = dict(actual=actual, train=train, forecasts=res)
            for name, (m, lo, hi) in res.items():
                rows.append(dict(model=name, series=sid, origin=o, mase=mase(actual, m, train), smape=smape(actual, m),
                                 cov80=None if lo is None else coverage(actual, lo, hi), width80=None if lo is None else width(lo, hi, actual)))
    return rows, fallbacks, kept
