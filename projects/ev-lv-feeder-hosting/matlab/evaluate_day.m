function r = evaluate_day(g, P_house, Q_house, P_ev, P_pv)
% EVALUATE_DAY  Run a load flow for every 15-minute step and collect the limit indicators.
T = size(P_house, 2);
r.vmin = inf; r.vmax = -inf; r.tr_load = 0; r.cab_load = 0; r.vmin_t = zeros(1, T); r.tr_t = zeros(1, T);
r.p_tr_kw = zeros(1, T);
for t = 1:T
    P = zeros(g.n_nodes, 1); Q = P;
    P(3:end) = P_house(:, t) + P_ev(:, t) - P_pv(:, t);
    Q(3:end) = Q_house(:, t);
    [V, I] = loadflow_bfs(g, P, Q);
    vl = abs(V(2:end));
    S_tr = sqrt(3) * g.V_ll * abs(V(2)) * abs(I(g.is_trafo));
    r.vmin = min(r.vmin, min(vl)); r.vmax = max(r.vmax, max(vl));
    r.tr_t(t) = S_tr / g.S_tr; r.vmin_t(t) = min(vl);
    r.tr_load = max(r.tr_load, r.tr_t(t));
    r.cab_load = max(r.cab_load, max(abs(I(~g.is_trafo))) / g.I_max_cable);
    r.p_tr_kw(t) = sum(P(3:end));
end
end
