function P = schedule_valley(base_kw, dt, arr, dep, need, pmax, chunk_kw)
% Valley filling: each EV puts its energy into the lowest-loaded steps of the transformer
% while it is plugged in (greedy water filling in small power chunks). EVs that leave first go first.
T = numel(base_kw); n = numel(arr); P = zeros(n, T); load = base_kw(:)';
[~, order] = sort(dep);
for i = order(:)'
    e = need(i); win = arr(i):min(dep(i), T);
    while e > 1e-9
        free = win(P(i, win) < pmax - 1e-9);
        if isempty(free), break; end
        [~, k] = min(load(free)); t = free(k);
        p = min([chunk_kw, pmax - P(i, t), e / dt]);
        P(i, t) = P(i, t) + p; load(t) = load(t) + p; e = e - p * dt;
    end
end
end
