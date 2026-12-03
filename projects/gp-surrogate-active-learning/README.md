# GP surrogate with active learning and uncertainty

A small Gaussian-process (GP) surrogate for an expensive simulation, built in NumPy. I wanted to find out how few simulator runs are enough, and whether the model can tell how far to trust its own predictions. Built October 2026 as a practice project, not employer work.

**Not done:** no neural networks, no PyTorch, no physics-informed networks (PINNs), no HPC or parallel runs, no real simulator data. The "simulator" is a synthetic transformer hot-spot calculation with 1.0 degC noise.

## What it does

- GP regression with an ARD RBF kernel (one length-scale per input), fitted by maximum marginal likelihood.
- Optional physics prior mean: a simplified formula that I left wrong by tens of degrees at high load on purpose.
- Variance-driven active learning: each new run goes where predictive standard deviation is largest.
- Uncertainty check: share of noisy test values inside the 95 % and 68 % predictive intervals.
- Level-set search: finds the number of EVs at which hot-spot temperature reaches 120 degC.

## Results (from `results/summary.json`, 8 seeds, 500 test points)

| runs | random RMSE degC | active | active + prior |
|---|---|---|---|
| 10 | 3.62 | 3.19 | 0.97 |
| 15 | 2.74 | 1.23 | 0.70 |
| 20 | 1.65 | 0.97 | 0.79 |
| 40 | 0.92 | 0.63 | 0.55 |
| 60 | 0.67 | 0.50 | 0.48 |

- Active learning needs fewer runs than random design at small budgets. The physics prior helps most with 10 to 15 runs. With 60 runs the three strategies end within 0.2 degC of each other.
- Interval coverage at 40 runs: 94 to 95 % for the 95 % interval and 68 to 70 % for the 68 % interval, so the uncertainty is calibrated on this synthetic problem. This does not show it would be on a real simulator.
- Level-set search found the 120 degC crossing at 160.8 to 162.5 EVs (true 162) with 12 runs, against 32 runs for a step-8 sweep and 251 for brute force. Mean absolute error 0.9 EVs.

## Run

```
pip install numpy scipy pytest
python3 -m pytest -q tests
python3 src/run_all.py      # about 1 minute, writes results/
```

See `docs/METHOD.md` for the model, assumptions and limits.
