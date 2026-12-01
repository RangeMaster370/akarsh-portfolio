# Model assumptions and metric definitions

## PID model

The normalized plant is `y'' + 2*zeta*omega*y' + omega^2*y = omega^2*(u-load)`, with `omega=4 rad/s`, `zeta=0.7`, and zero initial state. RK4 integrates a held control command for each 0.01-second sample. A test compares the integration with the analytic underdamped step response. This verifies the numerical implementation for that case, not the physical validity of the assumed plant.

Defaults: Kp 1.8, Ki 1.2, Kd 0.22; derivative filter time constant 0.05 s; command saturation ±1.5; run length 18 s; unit reference step at 1 s. The derivative acts on measurement to avoid a derivative kick at the reference step. Integration is conditional on saturation and error direction.

At 9 seconds, each separate fault scenario applies one change: load increases to 0.2; measurement bias increases to 0.1; or actuator effectiveness becomes 0.65. Their sizes are illustrative assumptions. The reconstruction does not establish the settings used in the earlier project.

## Metrics

- Overshoot: `max(0, max(true_output)-1)*100` after the reference step, relative to its unit final value.
- Settling time: elapsed time from the reference step until the true output enters and remains within ±0.02 of 1 for the remaining simulated interval. A later disturbance therefore affects this number. `null` means it has not settled by the end; a finite run cannot prove permanent settling or stability.
- Integral absolute error: numerical integral of `abs(reference-true_output)` after the reference step.
- Final mean error: average reference-minus-output error during the last two seconds. True and measured outputs are reported separately.
- Saturation fraction: fraction of samples after the reference step with command magnitude at the actuator limit.

## Gaussian process

100 independently sampled training points and 150 test points cover command in [-1.5,1.5] and load in [-0.35,0.35]. Seed: 20261005. The equilibrium equation is a generic nonlinear-stiffness example; there is no evidence that it was the original project's component model.

Kernel: unit-amplitude squared exponential, length scales 0.9 and 0.4; zero mean; diagonal regularization 1e-6; Cholesky solution. No fitted hyperparameters, physical units, data noise, domain-shift evaluation or calibrated uncertainty claim. Error values use normalized output units.

## Synthetic electric-machine map

For normalized d/q currents in [-1,1], the analytic reference defines `flux_d = 0.85 + 0.22*i_d - 0.025*i_d^3 + 0.018*i_q^2`, `flux_q = 0.18*i_q + 0.012*i_q^3 - 0.01*i_d*i_q`, and `torque = 1.5*(flux_d*i_q - flux_q*i_d)`. These equations are invented smooth test functions for a new reproduction; they are not a physical motor, measured data, FEM output or the original thesis model.

With seed 20261006, 160 training and 180 separately sampled held-out points are drawn uniformly across that domain. The same fixed-kernel NumPy GP implementation predicts normalized torque and each flux component independently. RMSE is calculated on the held-out set. A constant predictor set to the training mean provides a basic torque baseline; it is not a comparison with the original thesis or a tuned engineering baseline. The plotted slice fixes `i_d=0`. The evaluation does not test extrapolation, physical constraints, calibrated uncertainty or a production controller.
