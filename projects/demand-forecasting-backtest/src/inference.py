"""Effect estimation and anomaly detection on the full series."""
import numpy as np
import statsmodels.api as sm
from .models import _exog

def effects(s):
    """OLS on log demand with Fourier terms, trend, promotion and log price. Returns (promo_coef, promo_se, elast, elast_se)."""
    n = len(s["y"]); X = np.column_stack([_exog(np.arange(n), s["promo"], s["price"]), np.arange(n) / 52.0]); X = sm.add_constant(X)
    r = sm.OLS(np.log(s["y"]), X).fit()
    return float(r.params[-3]), float(r.bse[-3]), float(r.params[-2]), float(r.bse[-2])

def anomaly_flags(s, z=3.5):
    """Robust z-score (median and MAD) of the OLS residuals."""
    n = len(s["y"]); X = sm.add_constant(np.column_stack([_exog(np.arange(n), s["promo"], s["price"]), np.arange(n) / 52.0]))
    res = sm.OLS(np.log(s["y"]), X).fit().resid
    mad = np.median(np.abs(res - np.median(res))) * 1.4826
    return np.abs(res - np.median(res)) / mad > z
