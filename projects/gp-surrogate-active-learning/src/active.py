"""Experiment design: random, variance-driven active learning, level-set search."""
import numpy as np
from . import simulator as sim
from .gp import GP

def unit_prior(x_unit):
    return sim.prior_mean(sim.from_unit(x_unit))

def run_strategy(strategy, n_runs, rng, n_init=8, pool=1500, refit_every=4):
    """Return unit-cube inputs and noisy outputs after n_runs simulator calls."""
    X = sim.sample_unit(n_init, rng)
    y = sim.simulate(sim.from_unit(X), rng)
    if strategy == "random":
        extra = rng.random((n_runs - n_init, 3))
        ye = sim.simulate(sim.from_unit(extra), rng)
        return np.vstack([X, extra]), np.r_[y, ye]
    pm = unit_prior if strategy == "active_prior" else None
    gp = GP(prior_mean=pm).fit(X, y, restarts=2)
    for i in range(n_runs - n_init):
        cand = rng.random((pool, 3))
        _, s = gp.predict(cand)
        xn = cand[np.argmax(s)][None, :]
        yn = sim.simulate(sim.from_unit(xn), rng)
        X = np.vstack([X, xn]); y = np.r_[y, yn]
        if (i + 1) % refit_every == 0 or i == n_runs - n_init - 1:
            gp = GP(prior_mean=pm).fit(X, y, restarts=2)
        else:
            gp.set_data(X, y)   # keep hyperparameters, refresh the posterior
    return X, y

def level_set_search(threshold, amb, shifted, rng, n_init=4, max_runs=30, tol_evs=1.0):
    """Find the EV count where hot-spot reaches `threshold` on a 1-D slice, sequentially.
    Next run is placed where |mean - threshold| / std is smallest (straddle heuristic)."""
    lo, hi = sim.BOUNDS[1]
    def u(n): return (n - lo) / (hi - lo)
    evs = list(np.linspace(lo, hi, n_init + 2)[1:-1])
    X = np.array([[u(n)] for n in evs]); y = np.array([sim.simulate([[amb, n, shifted]], rng)[0] for n in evs])
    grid = np.linspace(lo, hi, 601)
    G = (grid - lo) / (hi - lo)
    for _ in range(max_runs - n_init):
        gp = GP().fit(X, y, restarts=2)
        mu, sd = gp.predict(G[:, None])
        score = np.abs(mu - threshold) / np.maximum(sd, 1e-6)
        nn = grid[np.argmin(score)]
        X = np.vstack([X, [[u(nn)]]]); y = np.r_[y, sim.simulate([[amb, nn, shifted]], rng)]
    gp = GP().fit(X, y, restarts=2)
    mu, _ = gp.predict(G[:, None])
    idx = np.where(mu >= threshold)[0]
    est = grid[idx[0]] if len(idx) else float("nan")
    return est, len(y)

def true_crossing(threshold, amb, shifted):
    grid = np.arange(0, 301)
    f = sim.true_hotspot(np.c_[np.full(301, amb), grid, np.full(301, shifted)])
    idx = np.where(f >= threshold)[0]
    return int(grid[idx[0]]) if len(idx) else None
