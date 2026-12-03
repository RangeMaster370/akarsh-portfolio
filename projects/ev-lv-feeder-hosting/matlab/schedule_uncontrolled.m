function P = schedule_uncontrolled(T, dt, arr, dep, need, pmax)
% Plug in and charge at full power until the energy need is met.
n = numel(arr); P = zeros(n, T);
for i = 1:n
    e = need(i);
    for t = arr(i):min(dep(i), T)
        if e <= 1e-9, break; end
        p = min(pmax, e / dt); P(i, t) = p; e = e - p * dt;
    end
end
end
