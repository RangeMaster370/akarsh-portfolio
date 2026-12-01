"""Rolling-origin backtest of four forecasters on synthetic weekly demand; effect estimation; anomaly detection. Writes results/."""
import csv, datetime, hashlib, json, os, platform, sys, time
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.data import make, HORIZON
from src.backtest import run, ORIGINS
from src.inference import effects, anomaly_flags
from src.svgplot import bar_plot, forecast_plot
OUT = os.path.join(ROOT, "results"); MODELS = ["snaive", "ets", "arima", "lgbm"]
NAME = {"snaive": "seasonal naive", "ets": "ETS", "arima": "ARIMA + Fourier", "lgbm": "LightGBM (global)"}

def boot_ci(x, n=2000, seed=0):
    rng = np.random.default_rng(seed); x = np.asarray(x); m = [rng.choice(x, len(x)).mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))

def main():
    os.makedirs(OUT, exist_ok=True); t0 = time.time()
    series = make(seed=0, n_series=20)
    rows, fb, kept = run(series, keep=(0, ORIGINS[-1]))
    with open(f"{OUT}/backtest_by_origin.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    per_series = {m: np.array([np.mean([r["mase"] for r in rows if r["model"] == m and r["series"] == s]) for s in range(20)]) for m in MODELS}
    agg = {}
    for m in MODELS:
        rr = [r for r in rows if r["model"] == m]; lo, hi = boot_ci(per_series[m])
        cov = [r["cov80"] for r in rr if r["cov80"] is not None]
        agg[m] = dict(mase=float(per_series[m].mean()), mase_ci95=[lo, hi], smape=float(np.mean([r["smape"] for r in rr])),
                      cov80=float(np.mean(cov)) if cov else None, width80=float(np.mean([r["width80"] for r in rr if r["width80"] is not None])) if cov else None)
    diffs = per_series["ets"] - per_series["lgbm"]; dlo, dhi = boot_ci(diffs, seed=1)
    with open(f"{OUT}/backtest_summary.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "mase", "mase_ci_low", "mase_ci_high", "smape", "coverage_80", "rel_width_80"])
        for m in MODELS: a = agg[m]; w.writerow([NAME[m], a["mase"], a["mase_ci95"][0], a["mase_ci95"][1], a["smape"], a["cov80"], a["width80"]])
    bar_plot(f"{OUT}/mase_by_model.svg", "Rolling-origin MASE by model (20 series, 6 origins, 13-week horizon)", [NAME[m] for m in MODELS],
             [agg[m]["mase"] for m in MODELS], [(agg[m]["mase_ci95"][1] - agg[m]["mase_ci95"][0]) / 2 for m in MODELS], "MASE (lower is better)")
    fc = kept["forecasts"]; tr = kept["train"][-52:]
    forecast_plot(f"{OUT}/example_forecast.svg", "Series 0, last origin: LightGBM and ETS against actuals", tr, kept["actual"],
                  [("LightGBM (global), 80 % band", fc["lgbm"][0]), ("ETS", fc["ets"][0])], band=(fc["lgbm"][1], fc["lgbm"][2], "band"))
    # effect estimation against known truth
    est = [effects(s) for s in series]
    pe = np.array([e[0] - s["truth"]["promo"] for e, s in zip(est, series)]); el = np.array([e[2] - s["truth"]["elasticity"] for e, s in zip(est, series)])
    pc = np.mean([abs(e[0] - s["truth"]["promo"]) <= 1.96 * e[1] for e, s in zip(est, series)]); ec = np.mean([abs(e[2] - s["truth"]["elasticity"]) <= 1.96 * e[3] for e, s in zip(est, series)])
    # anomaly detection
    tp = fp = fn = 0
    for s in series:
        fl = anomaly_flags(s); tp += int((fl & s["anomaly"]).sum()); fp += int((fl & ~s["anomaly"]).sum()); fn += int((~fl & s["anomaly"]).sum())
    summary = dict(series=20, origins=len(ORIGINS), horizon_weeks=HORIZON, models=agg, ets_minus_lgbm_mase=dict(mean=float(diffs.mean()), ci95=[dlo, dhi]),
                   fallbacks_to_seasonal_naive=fb, lgbm_beats_ets_in_series=int((per_series["lgbm"] < per_series["ets"]).sum()),
                   effects=dict(promo_mean_abs_error=float(np.mean(np.abs(pe))), elasticity_mean_abs_error=float(np.mean(np.abs(el))), promo_ci_covers_truth=float(pc), elasticity_ci_covers_truth=float(ec)),
                   anomalies=dict(true=tp + fn, flagged_correct=tp, false_alarms=fp, missed=fn, precision=tp / max(tp + fp, 1), recall=tp / max(tp + fn, 1)),
                   runtime_s=round(time.time() - t0, 1), note="Synthetic data from a known generator; no real client data; no neural forecasters, foundation models or cloud deployment.")
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=2)
    rep = ["# Results", "", "Synthetic weekly demand, 20 series, rolling-origin backtest with 6 origins and a 13-week horizon.", "",
           "| model | MASE (95 % bootstrap CI over series) | sMAPE | 80 % interval coverage | relative width |", "|---|---|---|---|---|"]
    for m in MODELS:
        a = agg[m]; rep.append(f"| {NAME[m]} | {a['mase']:.3f} ({a['mase_ci95'][0]:.3f} to {a['mase_ci95'][1]:.3f}) | {a['smape']:.3f} | " + (f"{a['cov80']:.2f} | {a['width80']:.2f} |" if a["cov80"] is not None else "n/a | n/a |"))
    e, an = summary["effects"], summary["anomalies"]
    rep += ["", f"ETS minus LightGBM MASE: {summary['ets_minus_lgbm_mase']['mean']:.3f} (95 % CI {dlo:.3f} to {dhi:.3f}); LightGBM better in {summary['lgbm_beats_ets_in_series']} of 20 series.",
            f"Fallbacks to seasonal naive: {fb}.", f"Promotion effect: mean absolute error {e['promo_mean_abs_error']:.3f} (log scale), 95 % CI covers truth in {e['promo_ci_covers_truth']:.0%} of series. Price elasticity: error {e['elasticity_mean_abs_error']:.3f}, coverage {e['elasticity_ci_covers_truth']:.0%}.",
            f"Anomalies: {an['flagged_correct']} of {an['true']} found, {an['false_alarms']} false alarms (precision {an['precision']:.2f}, recall {an['recall']:.2f})."]
    open(f"{OUT}/REPORT.md", "w").write("\n".join(rep) + "\n")
    man = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "python": platform.python_version(),
           "results": {fn: hashlib.sha256(open(f"{OUT}/{fn}", "rb").read()).hexdigest() for fn in sorted(os.listdir(OUT)) if fn != "manifest.json"}}
    json.dump(man, open(f"{OUT}/manifest.json", "w"), indent=2)
    print(open(f"{OUT}/REPORT.md").read())

if __name__ == "__main__":
    main()
