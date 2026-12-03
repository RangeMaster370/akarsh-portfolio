# Akarsh portfolio

Engineering projects by Akarsh Hareendran Nair (M.Sc. Information and Communication Engineering, TU Darmstadt). Each folder under `projects/` has its own code (`src/`), tests (`tests/`), results (`results/`) and a README that explains the method, the limits and what I did not do. Live portfolio: https://akarsh-nair-portfolio.akarshhari007.workers.dev/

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
| `eu-ai-act-gdpr-rag` | Question answering on the GDPR and the EU AI Act with citations, evaluated on held-out questions | Runs locally with Ollama; small 3B model (Dec 2026) |
| `annual-report-extraction` | 27 figures from US 10-K reports, scored against the companies' SEC XBRL data | Rule-based, six filings (Nov 2026) |
| `fund-holdings-reconciliation` | SQL pipeline on real SEC N-PORT filings, checked against GLEIF and ECB data | Public data, one fund family, two dates (Nov 2026) |
| `building-energy-powerbi` | Star schema and Power BI model for 1,578 buildings' hourly electricity readings | Public Building Data Genome 2 data |
| `agentic-requirements-review` | LangGraph multi-agent requirements review: classification, quality checks, pgvector hybrid trace recovery, guardrails, human review, MCP server | 969 real PROMISE_exp requirements; synthetic test cases; no LLM in reported runs (Nov 2026) |

Some projects use synthetic data or public benchmarks, and each README says which. To run a project, go into its folder and follow its README.
