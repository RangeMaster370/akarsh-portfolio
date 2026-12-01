import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.data import make, WEEKS, HORIZON
from src import models as M, metrics as K
from src.backtest import run
from src.inference import effects, anomaly_flags

def test_data_is_deterministic_positive_and_labelled():
    a, b = make(seed=3, n_series=5), make(seed=3, n_series=5)
    assert all(np.array_equal(x["y"], y["y"]) for x, y in zip(a, b))
    assert all((s["y"] > 0).all() and len(s["y"]) == WEEKS and s["anomaly"].sum() == 3 for s in a)
    assert not any(s["anomaly"].any() for s in make(seed=3, n_series=2, anomalies=False))

def test_seasonal_naive_is_exact_on_a_periodic_series():
    y = np.tile(np.arange(1, 53, dtype=float), 4)
    assert np.array_equal(M.seasonal_naive(y), y[:HORIZON])

def test_mase_zero_for_perfect_forecast_and_one_at_the_seasonal_naive_scale():
    train = np.arange(104, dtype=float)                                   # seasonal difference is 52 everywhere
    assert K.mase(np.array([5.0, 6.0]), np.array([5.0, 6.0]), train) == 0
    assert abs(K.mase(np.array([0.0]), np.array([52.0]), train) - 1.0) < 1e-12

def test_coverage_and_width():
    a = np.array([1.0, 2.0, 3.0, 4.0]); lo = np.array([0.0, 0.0, 3.5, 0.0]); hi = np.array([2.0, 1.5, 4.0, 5.0])
    assert K.coverage(a, lo, hi) == 0.5 and K.width(np.array([1.0]), np.array([3.0]), np.array([2.0])) == 1.0

def test_backtest_targets_start_after_the_origin():
    s = make(seed=1, n_series=2); rows, _, kept = run(s, origins=[181], with_models=("snaive",), keep=(0, 181))
    assert np.array_equal(kept["actual"], s[0]["y"][182:182 + HORIZON]) and len(kept["train"]) == 182 and len(rows) == 2

def test_lightgbm_forecast_ignores_everything_after_the_origin():
    s = make(seed=2, n_series=3); o = 181
    f1 = M.lgbm_fit_predict(s, o)
    s2 = [dict(x, y=np.r_[x["y"][:o + 1], x["y"][o + 1:] * 5.0]) for x in s]    # corrupt the future
    f2 = M.lgbm_fit_predict(s2, o)
    assert all(np.allclose(f1[k][0], f2[k][0]) for k in f1)

def test_ets_falls_back_to_seasonal_naive_when_it_cannot_fit():
    m, lo, hi, fb = M.ets_forecast(np.array([1.0, 2.0, 3.0] * 20))             # too short for a 52-week season
    assert fb and lo is None and len(m) == HORIZON

def test_effect_estimates_recover_noise_free_truth():
    n = WEEKS; rng = np.random.default_rng(0); promo = (rng.random(n) < 0.15).astype(float); price = 10 * (1 - 0.15 * promo) * np.exp(rng.normal(0, 0.03, n))
    t = np.arange(n); mu = 5 + 0.0005 * t + 0.3 * np.sin(2 * np.pi * t / 52) + 0.25 * promo - 1.1 * np.log(price / 10)
    p, _, e, _ = effects(dict(y=np.exp(mu) * np.exp(rng.normal(0, 1e-6, n)), promo=promo, price=price))
    assert abs(p - 0.25) < 0.01 and abs(e + 1.1) < 0.01

def test_anomaly_detector_flags_injected_spike_and_few_false_alarms():
    s = make(seed=4, n_series=1, anomalies=False)[0]; y = s["y"].copy(); y[200] *= 3.0
    fl = anomaly_flags(dict(s, y=y)); assert fl[200] and fl.sum() <= 4

def test_quantile_band_contains_point_forecast():
    s = make(seed=5, n_series=3); f = M.lgbm_fit_predict(s, 181)
    assert all(np.all(lo <= p + 1e-9) and np.all(p <= hi + 1e-9) for p, lo, hi in f.values())
