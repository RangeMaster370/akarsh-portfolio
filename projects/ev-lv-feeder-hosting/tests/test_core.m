% TEST_CORE  Checks for the load flow and the charging schedules (run: octave tests/test_core.m or in MATLAB).
addpath(fullfile(fileparts(mfilename('fullpath')), '..', 'matlab'));
% 1) Two-node line against the closed-form solution of V2 = V1 - Z*conj(S/V2)
g.n_nodes = 3; g.V_ll = 400; g.from = [1; 2]; g.to = [2; 3]; g.is_trafo = [true; false];
g.Z = [1e-9; 0.1 + 0.05i]; g.n_br = 2; g.S_tr = 1e6; g.I_max_cable = 1e9;
P = [0; 0; 30]; Q = [0; 0; 10];
V = loadflow_bfs(g, P, Q);
Vph = 400 / sqrt(3); S = (30e3 + 1i * 10e3) / 3; v2 = Vph;
for k = 1:200, v2 = Vph - g.Z(2) * conj(S / v2); end
assert(abs(V(3) - v2 / Vph) < 1e-9, 'load flow does not match the closed-form two-node result');
% 2) Schedules deliver exactly the energy asked for and respect the power limit
dt = 0.25; base = 50 + 20 * sin((1:96) / 96 * 2 * pi);
arr = [5; 10; 40]; dep = [60; 90; 96]; need = [10; 25; 7];
Pu = schedule_uncontrolled(96, dt, arr, dep, need, 11);
Pv = schedule_valley(base, dt, arr, dep, need, 11, 0.5);
assert(all(abs(sum(Pu, 2) * dt - need) < 1e-9) && all(abs(sum(Pv, 2) * dt - need) < 1e-9), 'energy not delivered');
assert(max(Pu(:)) <= 11 + 1e-9 && max(Pv(:)) <= 11 + 1e-9, 'power limit broken');
for i = 1:3, assert(all(Pv(i, [1:arr(i) - 1, dep(i) + 1:96]) == 0), 'charging outside the plug-in window'); end
% 3) Valley filling never raises the peak above uncontrolled charging
assert(max(base + sum(Pv, 1)) <= max(base + sum(Pu, 1)) + 1e-9, 'valley filling made the peak worse');
disp('all tests passed');
