function [P, e_v2g] = schedule_v2g(base_kw, dt, arr, dep, need, pmax, pdis, emax_dis, peak_win, chunk_kw)
% V2G peak shaving: plugged-in EVs feed back during the evening peak (up to pdis and emax_dis each),
% always taking the highest-loaded step first; the energy given back is recharged by valley filling.
T = numel(base_kw); n = numel(arr); P = zeros(n, T); load = base_kw(:)'; e_v2g = zeros(n, 1);
target = mean(base_kw);
for i = 1:n
    win = intersect(arr(i):min(dep(i), T), peak_win);
    while e_v2g(i) < emax_dis - 1e-9 && ~isempty(win)
        cand = win(P(i, win) > -pdis + 1e-9 & load(win) > target);
        if isempty(cand), break; end
        [~, k] = max(load(cand)); t = cand(k);
        p = min([chunk_kw, pdis + P(i, t), (emax_dis - e_v2g(i)) / dt]);
        P(i, t) = P(i, t) - p; load(t) = load(t) - p; e_v2g(i) = e_v2g(i) + p * dt;
    end
end
for i = 1:n                                          % recharge need + energy given back
    e = need(i) + e_v2g(i); win = arr(i):min(dep(i), T);
    while e > 1e-9
        free = win(P(i, win) >= 0 & P(i, win) < pmax - 1e-9 & ~ismember(win, peak_win));
        if isempty(free), break; end
        [~, k] = min(load(free)); t = free(k);
        p = min([chunk_kw, pmax - P(i, t), e / dt]);
        P(i, t) = P(i, t) + p; load(t) = load(t) + p; e = e - p * dt;
    end
end
end
