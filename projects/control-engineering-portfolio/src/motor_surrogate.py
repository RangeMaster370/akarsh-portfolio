"""Synthetic motor-map surrogate; a new reproduction, not thesis data."""

from __future__ import annotations

import numpy as np


def synthetic_motor_map(currents: np.ndarray) -> np.ndarray:
    """Return normalized torque, d-axis flux, q-axis flux for illustrative currents.

    The equations are smooth analytic test functions, not a fitted motor or FEM data.
    """
    currents = np.asarray(currents, dtype=float)
    if currents.ndim != 2 or currents.shape[1] != 2:
        raise ValueError("Expected N-by-2 array of d- and q-axis currents")
    i_d, i_q = currents.T
    flux_d = 0.85 + 0.22 * i_d - 0.025 * i_d**3 + 0.018 * i_q**2
    flux_q = 0.18 * i_q + 0.012 * i_q**3 - 0.01 * i_d * i_q
    torque = 1.5 * (flux_d * i_q - flux_q * i_d)
    return np.column_stack((torque, flux_d, flux_q))


def run_motor_surrogate(out, gp_predict, csv_write, chart):
    """Fit fixed-kernel GPs and export independent held-out comparisons."""
    rng = np.random.default_rng(20261006)
    train_x = rng.uniform(-1, 1, (160, 2))
    test_x = rng.uniform(-1, 1, (180, 2))
    train_y = synthetic_motor_map(train_x)
    test_y = synthetic_motor_map(test_x)
    test_pred = np.column_stack(
        [gp_predict(train_x, train_y[:, j], test_x)[0] for j in range(3)]
    )
    rmse = np.sqrt(np.mean((test_pred - test_y) ** 2, axis=0))
    baseline = np.tile(np.mean(train_y, axis=0), (len(test_y), 1))
    baseline_rmse = np.sqrt(np.mean((baseline - test_y) ** 2, axis=0))
    cols = ["i_d", "i_q", "torque", "flux_d", "flux_q"]
    csv_write(out / "motor_train.csv", cols, np.column_stack((train_x, train_y)))
    csv_write(
        out / "motor_test.csv",
        ["i_d", "i_q", "torque_true", "flux_d_true", "flux_q_true",
         "torque_pred", "flux_d_pred", "flux_q_pred"],
        np.column_stack((test_x, test_y, test_pred)),
    )
    sweep = np.linspace(-1, 1, 201)
    grid = np.column_stack((np.zeros_like(sweep), sweep))
    true_slice = synthetic_motor_map(grid)
    predicted_slice = np.column_stack(
        [gp_predict(train_x, train_y[:, j], grid)[0] for j in range(3)]
    )
    chart(
        out / "motor_torque_slice.svg",
        "Synthetic motor map: torque surrogate at i_d = 0",
        sweep,
        [("Analytic reference", true_slice[:, 0]), ("GP prediction", predicted_slice[:, 0])],
        "Normalized q-axis current", "Normalized torque",
    )
    chart(
        out / "motor_flux_slice.svg",
        "Synthetic motor map: d-axis flux surrogate at i_d = 0",
        sweep,
        [("Analytic reference", true_slice[:, 1]), ("GP prediction", predicted_slice[:, 1])],
        "Normalized q-axis current", "Normalized flux",
    )
    return {
        "provenance": "New synthetic analytic motor map; not original thesis data or FEM output.",
        "seed": 20261006,
        "train_points": len(train_x),
        "test_points": len(test_x),
        "torque_test_rmse": float(rmse[0]),
        "flux_d_test_rmse": float(rmse[1]),
        "flux_q_test_rmse": float(rmse[2]),
        "torque_mean_baseline_rmse": float(baseline_rmse[0]),
    }
