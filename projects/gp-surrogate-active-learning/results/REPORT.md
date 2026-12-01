# Results

Synthetic transformer hot-spot simulator, noise sd 1.0 degC. Means over 8 seeds, 500 test points.

| runs | random RMSE | active RMSE | active + prior RMSE |
|---|---|---|---|
| 10 | 3.62 | 3.19 | 0.97 |
| 15 | 2.74 | 1.23 | 0.70 |
| 20 | 1.65 | 0.97 | 0.79 |
| 30 | 1.01 | 0.62 | 0.64 |
| 40 | 0.92 | 0.63 | 0.55 |
| 60 | 0.67 | 0.50 | 0.48 |

Interval coverage at 40 runs (target 0.95 and 0.68): random design 0.94 / 0.69, active (variance) 0.95 / 0.70, active + physics prior 0.94 / 0.68

Level-set search for the 120 degC crossing: true 162 EVs, estimates [161.7, 160.8, 162.5, 160.8, 160.8, 161.7, 160.8, 160.8], 12 runs versus 32 for a step-8 sweep and 251 for brute force.
