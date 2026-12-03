% RUN_ALL  EV charging in a low-voltage network: hosting capacity for four charging strategies
% (winter workday) and PV-following charging on a summer day. Runs in MATLAB and GNU Octave.
clear; here = fileparts(mfilename('fullpath'));
data = fullfile(here, '..', 'data'); res = fullfile(here, '..', 'results');
if ~exist(res, 'dir'), mkdir(res); end
g = grid_params(data);
dt = 0.25; pmax = 11; pmin = 4.2; tanphi = tan(acos(0.95));
Pw = csvread(fullfile(data, 'p_house_winter_kw.csv')); Qw = Pw * tanphi;
Ps = csvread(fullfile(data, 'p_house_summer_kw.csv')); Qs = Ps * tanphi;
pv = csvread(fullfile(data, 'pv_per_kwp.csv'));
F = csvread(fullfile(data, 'fleet.csv'), 1, 0);  % house, rank, has_pv, arr, dep, need, s_need, s_arr
N = size(Pw, 1); T = size(Pw, 2);
peak_win = find(((12 + ((1:T) - 1) * dt) >= 17) & ((12 + ((1:T) - 1) * dt) < 22));
shares = 0:10:100; names = {'uncontrolled', 'valley_filling', 'dimming_14a', 'v2g_peak_shaving'};
out = fopen(fullfile(res, 'winter_hosting.csv'), 'w');
fprintf(out, 'strategy,ev_share_pct,n_ev,v_min_pu,trafo_max_pct,cable_max_pct,unmet_kwh,v2g_kwh,within_limits\n');
for s = 1:numel(names)
    for sh = shares
        n_ev = round(N * sh / 100); idx = find(F(:, 2) <= n_ev);
        arr = F(idx, 4); dep = F(idx, 5); need = F(idx, 6); unmet = 0; v2g = 0;
        Pev_i = zeros(numel(idx), T);
        switch names{s}
            case 'uncontrolled', Pev_i = schedule_uncontrolled(T, dt, arr, dep, need, pmax);
            case 'valley_filling', Pev_i = schedule_valley(sum(Pw, 1), dt, arr, dep, need, pmax, 0.5);
            case 'dimming_14a', [Pev_i, unmet] = schedule_dimming14a(g, Pw, Qw, dt, arr, dep, need, pmax, pmin, idx);
            case 'v2g_peak_shaving', [Pev_i, ev2g] = schedule_v2g(sum(Pw, 1), dt, arr, dep, need, pmax, 7, 8, peak_win, 0.5); v2g = sum(ev2g);
        end
        if ~strcmp(names{s}, 'dimming_14a')
            unmet = sum(max(need - sum(max(Pev_i, 0), 2) * dt + sum(min(Pev_i, 0), 2) * -dt * 0, 0)) - 0;
            unmet = sum(max(need - (sum(Pev_i, 2) * dt), 0));
        end
        Pev = zeros(N, T); Pev(idx, :) = Pev_i;
        r = evaluate_day(g, Pw, Qw, Pev, zeros(N, T));
        ok = r.vmin >= 0.90 && r.tr_load <= 1.0 && r.cab_load <= 1.0 && unmet < 0.01;
        fprintf(out, '%s,%d,%d,%.4f,%.1f,%.1f,%.2f,%.1f,%d\n', names{s}, sh, n_ev, r.vmin, 100 * r.tr_load, 100 * r.cab_load, unmet, v2g, ok);
        if strcmp(names{s}, 'uncontrolled') && sh == 50              % snapshot for the pandapower cross-check
            [~, tw] = max(r.tr_t);
            Pn = [0; 0; Pw(:, tw) + Pev(:, tw)]; Qn = [0; 0; Qw(:, tw)];
            [V, I] = loadflow_bfs(g, Pn, Qn);
            M = [(0:g.n_nodes - 1)', Pn, Qn, abs(V), angle(V) * 180 / pi];
            dlmwrite(fullfile(res, 'snapshot_nodes.csv'), M, 'precision', '%.8f');
            dlmwrite(fullfile(res, 'snapshot_branches.csv'), [g.from - 1, g.to - 1, abs(I)], 'precision', '%.6f');
        end
    end
end
fclose(out);
% ---- summer weekend: half the houses with 8 kWp PV; evening charging vs PV-following charging (10:00-16:00)
Ppv = zeros(N, T); has = F(:, 3) == 1; Ppv(has, :) = repmat(8 * pv, sum(has), 1);
out = fopen(fullfile(res, 'summer_pv.csv'), 'w');
fprintf(out, 'strategy,ev_share_pct,v_max_pu,v_min_pu,trafo_max_pct,reverse_flow_kwh,pv_used_in_network_pct\n');
midday = find(((1:T) - 1) * dt >= 10 & ((1:T) - 1) * dt < 16);
for sh = [0 50 100]
    n_ev = round(N * sh / 100); idx = find(F(:, 2) <= n_ev); need = F(idx, 7);
    for mode = {'evening', 'pv_following'}
        if strcmp(mode{1}, 'evening')
            Pi = schedule_uncontrolled(T, dt, F(idx, 8), T * ones(numel(idx), 1), need, pmax);
        else
            Pi = schedule_valley(sum(Ps, 1) - sum(Ppv, 1), dt, midday(1) * ones(numel(idx), 1), midday(end) * ones(numel(idx), 1), need, pmax, 0.5);
        end
        Pev = zeros(N, T); Pev(idx, :) = Pi;
        r = evaluate_day(g, Ps, Qs, Pev, Ppv);
        rev = -sum(min(r.p_tr_kw, 0)) * dt; gen = sum(Ppv(:)) * dt;
        fprintf(out, '%s,%d,%.4f,%.4f,%.1f,%.1f,%.1f\n', mode{1}, sh, r.vmax, r.vmin, 100 * r.tr_load, rev, 100 * (gen - rev) / gen);
    end
end
fclose(out);
disp('done');
