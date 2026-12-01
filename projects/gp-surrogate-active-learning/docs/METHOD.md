# Method

## Simulator (synthetic)
Inputs: ambient temperature (-10 to 35 degC), EVs charging (0 to 250), share of charging shifted by a battery (0 to 1). Output: transformer hot-spot temperature from a steady-state, IEC 60076-7 style calculation for a 630 kVA unit with a 330 kVA base load, 3.2 kVA per EV and an assumed 30 degC hot-spot gradient. Gaussian noise with standard deviation 1.0 degC is added to every run. All constants are assumptions chosen for the exercise, not measured data.

## Model
f(x) ~ GP(m(x), k(x, x')) with k an ARD squared-exponential kernel plus Gaussian noise. Inputs are scaled to the unit cube. Hyperparameters (length-scales, signal variance, noise variance) come from minimising the negative log marginal likelihood with L-BFGS-B and 2 to 3 random restarts. Prediction uses a Cholesky factorisation. The physics prior mean `m(x)` is a simplified load-squared formula; the GP learns the residual.

## Active learning
Start from 8 Latin-hypercube runs. At each step draw 1500 random candidates, run the simulator at the one with the largest predictive standard deviation, and refit hyperparameters every 4 runs (the posterior is updated every run). Random design uses the same 8 starting runs plus uniform random points.

## Evaluation
RMSE against the noise-free simulator on 500 fixed test points; interval coverage against a noisy copy of the test values using the predictive standard deviation including noise. 8 seeds per setting.

## Level-set search
On the EV axis (ambient 20 degC, no shifting) start from 4 runs and place each next run where |mean - 120| / std is smallest, up to 12 runs. The estimate is the first grid point (step 0.42 EVs) where the GP mean reaches 120 degC.

## Limits
- Synthetic data. Real simulations add discretisation error, non-stationarity and discontinuities that a stationary kernel handles poorly.
- Exact GP cost grows as n cubed; fine for tens to a few hundred runs, not for large data sets.
- Variance-driven selection ignores whether a region matters for decisions, and the pool is random, not optimised.
- Coverage is checked on one simulator; the 60-run results sit at the noise floor, so differences there are small.

## Next steps
Neural-network surrogates and PINNs for comparison, Bayesian optimisation instead of variance sampling, a real solver (for example COMSOL or a finite-element model) as the data source, and experiment tracking with MLflow.
