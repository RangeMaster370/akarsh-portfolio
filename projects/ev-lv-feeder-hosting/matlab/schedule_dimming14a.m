function [P, unmet] = schedule_dimming14a(g, P_house, Q_house, dt, arr, dep, need, pmax, pmin, idx)
% Section 14a EnWG style control: EVs charge at full power; in any step where the grid would
% break a limit, the operator dims every charging EV to the guaranteed minimum (4.2 kW).
T = size(P_house, 2); n = numel(arr); P = zeros(n, T); e = need(:);
for t = 1:T
    on = (arr <= t) & (dep >= t) & (e > 1e-9);
    p = zeros(n, 1); p(on) = min(pmax, e(on) / dt);
    if any(on) && violates(g, P_house(:, t), Q_house(:, t), p, idx)
        p(on) = min(pmin, e(on) / dt);
    end
    P(:, t) = p; e = e - p * dt;
end
unmet = sum(max(e, 0));
end

function bad = violates(g, ph, qh, p, idx)
Pn = zeros(g.n_nodes, 1); Qn = Pn;
pe = zeros(size(ph)); pe(idx) = p;
Pn(3:end) = ph + pe; Qn(3:end) = qh;
[V, I] = loadflow_bfs(g, Pn, Qn);
S_tr = sqrt(3) * g.V_ll * abs(V(2)) * abs(I(g.is_trafo));
bad = min(abs(V(2:end))) < 0.90 || S_tr > g.S_tr || max(abs(I(~g.is_trafo))) > g.I_max_cable;
end
