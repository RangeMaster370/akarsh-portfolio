"""Cross-check the MATLAB backward/forward sweep load flow against pandapower (Newton-Raphson)
on the worst 15-minute step of the 'uncontrolled, 50 % EVs' winter case."""
import pathlib, numpy as np, pandas as pd, pandapower as pp
ROOT = pathlib.Path(__file__).resolve().parents[1]
nodes = pd.read_csv(ROOT / "data/nodes.csv"); br = pd.read_csv(ROOT / "data/branches.csv")
snap = np.loadtxt(ROOT / "results/snapshot_nodes.csv", delimiter=",")       # node, P kW, Q kvar, |V| pu, angle deg
ibr = np.loadtxt(ROOT / "results/snapshot_branches.csv", delimiter=",")       # from, to, |I| A
net = pp.create_empty_network()
b = {0: pp.create_bus(net, vn_kv=20.0, name="MV")}
for n in nodes.node[1:]:
    b[n] = pp.create_bus(net, vn_kv=0.4, name=f"n{n}")
pp.create_ext_grid(net, b[0], vm_pu=1.0)
line_of = {}
for r in br.itertuples():
    if r.type == "trafo":
        pp.create_transformer_from_parameters(net, b[r._1], b[r.to], sn_mva=0.4, vn_hv_kv=20.0, vn_lv_kv=0.4,
                                              vk_percent=4.0, vkr_percent=1.0, pfe_kw=0.0, i0_percent=0.0)
    else:
        line_of[(r._1, r.to)] = pp.create_line(net, b[r._1], b[r.to], length_km=r.length_km, std_type="NAYY 4x150 SE")
for node, p, q, *_ in snap:
    if p or q:
        pp.create_load(net, b[int(node)], p_mw=p / 1000, q_mvar=q / 1000)
pp.runpp(net, tolerance_mva=1e-9)
vm_pp = np.array([net.res_bus.vm_pu.at[b[int(n)]] for n in snap[1:, 0]])
dv = np.abs(vm_pp - snap[1:, 3])
i_pp = np.array([net.res_line.i_ka.at[line_of[(int(f), int(t))]] * 1000 for f, t, _ in ibr if (int(f), int(t)) in line_of])
i_ml = np.array([i for f, t, i in ibr if (int(f), int(t)) in line_of])
di = np.abs(i_pp - i_ml)
out = pd.DataFrame({"check": ["max |dV| (pu)", "max |dI| on cables (A)", "lowest voltage MATLAB (pu)", "lowest voltage pandapower (pu)"],
                    "value": [dv.max(), di.max(), snap[1:, 3].min(), vm_pp.min()]})
out.to_csv(ROOT / "results/validation_pandapower.csv", index=False)
print(out.to_string(index=False))
assert dv.max() < 1e-4 and di.max() < 0.5, "MATLAB load flow and pandapower disagree"
print("PASS: MATLAB load flow matches pandapower")
