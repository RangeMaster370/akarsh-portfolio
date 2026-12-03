function [V, Ibr, it] = loadflow_bfs(g, P_kw, Q_kvar)
% LOADFLOW_BFS  Backward/forward sweep load flow for a radial network.
%   P_kw, Q_kvar: three-phase load per node (column vectors, node 1 = MV slack, node 2 = LV busbar).
%   Returns V (per unit of 400 V, complex), branch currents Ibr (A), iterations.
%   Balanced load assumed; parent node index is always lower than the child index.
Vph = g.V_ll / sqrt(3);
V = ones(g.n_nodes, 1) * Vph;
S = (P_kw(:) + 1i * Q_kvar(:)) * 1e3 / 3;          % per phase, VA
for it = 1:100
    Inode = conj(S ./ V);
    Ibr = zeros(g.n_br, 1);
    Isum = Inode;
    for k = g.n_br:-1:1                              % backward sweep: children first
        Ibr(k) = Isum(g.to(k));
        Isum(g.from(k)) = Isum(g.from(k)) + Ibr(k);
    end
    Vold = V;
    for k = 1:g.n_br                                 % forward sweep from the slack
        V(g.to(k)) = V(g.from(k)) - g.Z(k) * Ibr(k);
    end
    if max(abs(V - Vold)) / Vph < 1e-9, break; end
end
V = V / Vph;
end
