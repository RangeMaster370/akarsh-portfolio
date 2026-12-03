# Akarsh portfolio

Engineering projects by Akarsh Hareendran Nair (M.Sc. Information and Communication Engineering, TU Darmstadt). Each folder under `projects/` is self-contained: code in `src/`, tests in `tests/`, generated results in `results/`, and a README with its method, limits and what was not done. Live portfolio: https://akarsh-nair-portfolio.akarshhari007.workers.dev/

| Project | Topic | Notes |
|---|---|---|
| `control-engineering-portfolio` | Sampled PID control, Gaussian-process surrogate, fault studies, synthetic motor surrogate | Reconstruction of earlier work with synthetic data (Oct 2026), not the original files |
| `grid-connection-study` | PV and battery grid connection, load flow, IEC 60909 | pandapower on the CIGRE benchmark network, study assumptions |
| `transformer-thermal-ageing` | IEC 60076-7 transformer thermal model, EV hosting capacity, ageing | Python, verified against the standard's rated-load values |
| `ev-lv-feeder-hosting` | EV charging in a low-voltage network: uncontrolled, smart charging, §14a EnWG dimming, V2G and PV-following charging | MATLAB load flow written from scratch, checked against pandapower |
| `kicad-sensor-interface-board` | KiCad sensor interface board, routing and checks | Design and checks only, board not manufactured |
| `sensor-frontend-spice-verification` | ngspice verification of the sensor front end, Monte Carlo tolerances | Simulation only |
| `avr-bringup-firmware-sim` | C firmware for an AVR board with self-tests | Simulated in simavr, not run on hardware |
| `gp-surrogate-active-learning` | NumPy Gaussian process, active learning, calibrated intervals, level-set search | Synthetic simulator, no PyTorch, no PINN (Oct 2026) |
| `surrogate-prediction-api` | FastAPI service for a Gaussian-process surrogate, tests, Dockerfile, CI file | Docker image and CI not yet run, not deployed to a cloud (Oct 2026) |
| `sql-fund-data-pipeline` | SQLite pipeline: staging, rejects, window-function marts, data-quality checks | Synthetic data, no cloud warehouse (Oct 2026) |
| `rag-retrieval-eval` | TF-IDF and BM25 retrieval evaluation with error analysis | Retrieval only, no LLM, synthetic documents (Oct 2026) |
| `demand-forecasting-backtest` | Rolling-origin backtest of ETS, ARIMA and LightGBM with intervals, effects and anomalies | Synthetic data, no neural forecasters, no cloud (Oct 2026) |
| `agentic-requirements-review` | LangGraph multi-agent requirements review: classification, quality checks, pgvector hybrid trace recovery, guardrails, human review, MCP server | 969 real PROMISE_exp requirements; synthetic test cases; no LLM in reported runs (Nov 2026) |

Several projects are practice builds on synthetic data or public benchmarks and are labelled that way in their own READMEs. Run a project by changing into its folder and following its README.
