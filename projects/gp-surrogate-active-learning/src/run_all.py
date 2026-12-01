"""Run every experiment and write results/ (CSV, SVG, summary.json, REPORT.md, manifest.json)."""
import csv, hashlib, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import simulator as sim
from src.gp import GP
from src.active import run_strategy, unit_prior, level_set_search, true_crossing
from src.svgplot import line_plot

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
SEEDS = list(range(8)); SIZES = [10, 15, 20, 30, 40, 60]
STRATS = ["random", "active", "active_prior"]
LABEL = {"random": "random design", "active": "active (variance)", "active_prior": "active + physics prior"}

def test_set():
    rng = np.random.default_rng(12345)
    U = rng.random((500, 3)); Xp = sim.from_unit(U)
    return U, sim.true_hotspot(Xp), sim.simulate(Xp, np.random.default_rng(999))

def fit_eval(strategy, n, seed, Ut, ytrue, ynoisy):
    rng = np.random.default_rng(1000 * seed + n)
    X, y = run_strategy(strategy, n, rng)
    gp = GP(prior_mean=unit_prior if strategy == "active_prior" else None).fit(X, y, restarts=3, seed=seed)
    mu, _ = gp.predict(Ut); so = gp.predict_obs_std(Ut)
    z = (ynoisy - mu) / so
    return dict(rmse=float(np.sqrt(np.mean((mu - ytrue) ** 2))), cov95=float(np.mean(np.abs(z) <= 1.96)),
                cov68=float(np.mean(np.abs(z) <= 1.0)), noise_sd=float(np.sqrt(gp.noise)))

def main():
    os.makedirs(OUT, exist_ok=True); t0 = time.time()
    Ut, ytrue, ynoisy = test_set()
    rows = []
    for s in STRATS:
        for n in SIZES:
            for seed in SEEDS:
                rows.append(dict(strategy=s, n_runs=n, seed=seed, **fit_eval(s, n, seed, Ut, ytrue, ynoisy)))
    with open(f"{OUT}/learning_curves.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    agg = {s: {n: {k: float(np.mean([r[k] for r in rows if r["strategy"] == s and r["n_runs"] == n])) for k in ("rmse", "cov95", "cov68", "noise_sd")} for n in SIZES} for s in STRATS}
    line_plot(f"{OUT}/rmse_vs_runs.svg", "Test RMSE against truth (degC) vs simulator runs, mean of 8 seeds", "simulator runs", "RMSE (degC)",
              [(LABEL[s], SIZES, [agg[s][n]["rmse"] for n in SIZES]) for s in STRATS])
    # level-set search on the EV-count slice
    thr, amb, shift = 120.0, 20.0, 0.0
    truth = true_crossing(thr, amb, shift)
    ests, used = [], []
    for seed in SEEDS:
        e, n = level_set_search(thr, amb, shift, np.random.default_rng(500 + seed), n_init=4, max_runs=12)
        ests.append(e); used.append(n)
    # one illustrative run for the plot
    rng = np.random.default_rng(500)
    grid = np.arange(0, 251); curve = sim.true_hotspot(np.c_[np.full(251, amb), grid, np.full(251, shift)])
    sweep_runs = len(range(0, 251, 8)); brute = 251
    line_plot(f"{OUT}/level_set.svg", f"Hot-spot vs EV count (ambient {amb:.0f} degC, no shifting); {thr:.0f} degC limit", "EVs charging", "hot-spot (degC)",
              [("true response", list(grid), list(curve)), ("limit", [0, 250], [thr, thr])],
              points=[("search estimates (8 seeds)", ests, [thr] * len(ests))])
    summary = dict(
        simulator_noise_sd_degC=sim.NOISE_SD, seeds=len(SEEDS), test_points=len(Ut),
        learning={s: {str(n): agg[s][n] for n in SIZES} for s in STRATS},
        level_set=dict(threshold_degC=thr, ambient_degC=amb, shifted_share=shift, true_crossing_evs=truth,
                       estimates=[float(e) for e in ests], mean_abs_error_evs=float(np.mean(np.abs(np.array(ests) - truth))),
                       gp_search_runs=int(used[0]), sweep_runs_step8=sweep_runs, brute_force_runs=brute),
        runtime_s=round(time.time() - t0, 1))
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=2)
    L = summary["learning"]
    rep = ["# Results", "", "Synthetic transformer hot-spot simulator, noise sd 1.0 degC. Means over 8 seeds, 500 test points.", "",
           "| runs | random RMSE | active RMSE | active + prior RMSE |", "|---|---|---|---|"]
    for n in SIZES:
        rep.append(f"| {n} | {L['random'][str(n)]['rmse']:.2f} | {L['active'][str(n)]['rmse']:.2f} | {L['active_prior'][str(n)]['rmse']:.2f} |")
    rep += ["", "Interval coverage at 40 runs (target 0.95 and 0.68): " + ", ".join(f"{LABEL[s]} {L[s]['40']['cov95']:.2f} / {L[s]['40']['cov68']:.2f}" for s in STRATS),
            "", f"Level-set search for the {thr:.0f} degC crossing: true {truth} EVs, estimates {[round(float(e),1) for e in ests]}, {used[0]} runs versus {sweep_runs} for a step-8 sweep and {brute} for brute force."]
    open(f"{OUT}/REPORT.md", "w").write("\n".join(rep) + "\n")
    import datetime, platform
    man = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "python": platform.python_version(),
           "results": {fn: hashlib.sha256(open(f"{OUT}/{fn}", "rb").read()).hexdigest() for fn in sorted(os.listdir(OUT)) if fn != "manifest.json"}}
    json.dump(man, open(f"{OUT}/manifest.json", "w"), indent=2)
    print(open(f"{OUT}/REPORT.md").read())

if __name__ == "__main__":
    main()
