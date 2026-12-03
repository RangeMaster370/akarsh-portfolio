import pathlib, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = pathlib.Path(__file__).resolve().parents[1] / "results"
w = pd.read_csv(R / "winter_hosting.csv")
lab = {"uncontrolled": "Uncontrolled", "valley_filling": "Smart charging (valley filling)", "dimming_14a": "§14a EnWG dimming to 4.2 kW", "v2g_peak_shaving": "V2G peak shaving"}
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for s, d in w.groupby("strategy", sort=False):
    ax[0].plot(d.ev_share_pct, d.trafo_max_pct, marker="o", label=lab[s]); ax[1].plot(d.ev_share_pct, d.v_min_pu, marker="o", label=lab[s])
ax[0].axhline(100, color="k", ls="--", lw=1); ax[1].axhline(0.90, color="k", ls="--", lw=1)
ax[0].set(xlabel="Households with an EV (%)", ylabel="Peak transformer loading (%)", title="400 kVA transformer, winter workday")
ax[1].set(xlabel="Households with an EV (%)", ylabel="Lowest voltage in the network (p.u.)", title="Voltage limit EN 50160: 0.90 p.u.")
ax[0].legend(fontsize=8); fig.tight_layout(); fig.savefig(R / "winter_hosting.png", dpi=150)
