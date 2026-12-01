import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import simulator as sim
from src.gp import GP, rbf
from src.active import run_strategy, level_set_search, true_crossing, unit_prior

def test_kernel_symmetric_psd():
    X = np.random.default_rng(0).random((20, 3))
    K = rbf(X, X, np.array([0.5, 1.0, 2.0]), 1.3)
    assert np.allclose(K, K.T)
    assert np.linalg.eigvalsh(K + 1e-9 * np.eye(20)).min() > 0

def test_gp_interpolates_smooth_data_with_low_noise():
    rng = np.random.default_rng(1); X = rng.random((25, 1)); y = np.sin(4 * X[:, 0])
    gp = GP().fit(X, y, restarts=3); mu, _ = gp.predict(X)
    assert np.max(np.abs(mu - y)) < 0.05

def test_variance_smaller_near_data_than_far():
    X = np.array([[0.1], [0.15], [0.2]]); y = np.array([0.0, 0.1, 0.2])
    gp = GP().fit(X, y, restarts=2)
    _, s_near = gp.predict(np.array([[0.15]])); _, s_far = gp.predict(np.array([[0.95]]))
    assert s_far[0] > s_near[0]

def test_ard_gives_irrelevant_input_a_long_length_scale():
    rng = np.random.default_rng(2); X = rng.random((60, 2)); y = np.sin(5 * X[:, 0]) + 0.01 * rng.normal(size=60)
    gp = GP().fit(X, y, restarts=4)
    assert gp.ls[1] > 3 * gp.ls[0]

def test_exact_prior_mean_gives_prior_back_with_no_data_signal():
    f = lambda X: 2.0 * X[:, 0] + 1.0
    X = np.random.default_rng(3).random((10, 2)); gp = GP(prior_mean=f).fit(X, f(X), restarts=2)
    mu, _ = gp.predict(np.random.default_rng(4).random((30, 2)))
    assert np.max(np.abs(mu - f(np.random.default_rng(4).random((30, 2))))) < 0.1

def test_interval_coverage_near_nominal_on_gp_draw():
    rng = np.random.default_rng(5); n = 300; X = rng.random((n, 2))
    K = rbf(X, X, np.array([0.4, 0.4]), 1.0) + 0.05 * np.eye(n)
    y = np.linalg.cholesky(K + 1e-9 * np.eye(n)) @ rng.normal(size=n)
    gp = GP().fit(X[:80], y[:80], restarts=3)
    mu, _ = gp.predict(X[80:]); so = gp.predict_obs_std(X[80:])
    cov = np.mean(np.abs((y[80:] - mu) / so) <= 1.96)
    assert 0.88 <= cov <= 1.0

def test_simulator_monotone_and_shifting_helps():
    n = np.linspace(0, 250, 50)
    hs = sim.true_hotspot(np.c_[np.full(50, 20.0), n, np.zeros(50)])
    assert np.all(np.diff(hs) > 0)
    assert sim.true_hotspot([[20, 200, 1.0]])[0] < sim.true_hotspot([[20, 200, 0.0]])[0]

def test_true_crossing_consistent_with_simulator():
    n = true_crossing(120, 20, 0)
    assert sim.true_hotspot([[20, n, 0]])[0] >= 120 > sim.true_hotspot([[20, n - 1, 0]])[0]

def test_active_design_runs_and_stays_in_bounds():
    X, y = run_strategy("active", 14, np.random.default_rng(6))
    assert X.shape == (14, 3) and y.shape == (14,) and X.min() >= 0 and X.max() <= 1

def test_level_set_search_finds_crossing_within_tolerance():
    est, runs = level_set_search(120.0, 20.0, 0.0, np.random.default_rng(7), n_init=4, max_runs=12)
    assert runs == 12 and abs(est - true_crossing(120, 20, 0)) <= 6

def test_physics_prior_helps_with_few_runs():
    rng = np.random.default_rng(8); U = rng.random((300, 3)); yt = sim.true_hotspot(sim.from_unit(U))
    errs = {}
    for name, pm in (("none", None), ("prior", unit_prior)):
        r = np.random.default_rng(9); X = sim.sample_unit(10, r); y = sim.simulate(sim.from_unit(X), r)
        mu, _ = GP(prior_mean=pm).fit(X, y, restarts=3).predict(U)
        errs[name] = np.sqrt(np.mean((mu - yt) ** 2))
    assert errs["prior"] < errs["none"]
