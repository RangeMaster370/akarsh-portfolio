"""Synthetic weekly retail demand with known drivers (seasonality, trend, promotion, price) and labelled anomalies."""
import numpy as np

WEEKS = 260; HORIZON = 13

def make(seed=0, n_series=20, anomalies=True):
    rng = np.random.default_rng(seed)
    t = np.arange(WEEKS); out = []
    for s in range(n_series):
        level = rng.uniform(80, 400); trend = rng.normal(0.0004, 0.0004)
        amp = rng.uniform(0.15, 0.45); phase = rng.uniform(0, 2 * np.pi)
        season = amp * np.sin(2 * np.pi * t / 52 + phase) + 0.3 * amp * np.sin(4 * np.pi * t / 52 + 2 * phase)
        promo = (rng.random(WEEKS) < 0.12).astype(float)
        price = 10.0 * (1 - 0.15 * promo) * np.exp(rng.normal(0, 0.03, WEEKS))
        promo_eff = rng.normal(0.20, 0.03); elast = rng.normal(-1.2, 0.15)
        mu = np.log(level) + trend * t + season + promo_eff * promo + elast * np.log(price / 10.0)
        y = np.exp(mu + rng.normal(0, 0.08, WEEKS))
        label = np.zeros(WEEKS, bool)
        if anomalies:
            for w in rng.choice(np.arange(WEEKS - 52, WEEKS), 3, replace=False):
                y[w] *= rng.choice([0.5, 1.6]); label[w] = True
        out.append(dict(series=s, y=np.round(y, 2), promo=promo, price=np.round(price, 3), truth=dict(promo=promo_eff, elasticity=elast), anomaly=label))
    return out

def week_features(w):
    ang = 2 * np.pi * (np.asarray(w) % 52) / 52
    return np.sin(ang), np.cos(ang)
