function g = grid_params(datadir)
% GRID_PARAMS  Network data for the low-voltage study (balanced, per-phase positive sequence).
nodes = csvread(fullfile(datadir, 'nodes.csv'), 1, 0);      % node, feeder, pos
br    = readtable_compat(fullfile(datadir, 'branches.csv'));  % from, to, type, length_km
g.n_nodes = size(nodes, 1);
g.feeder  = nodes(:, 2);
g.V_ll    = 400;                       % V, LV nominal line-to-line
g.S_tr    = 400e3;                     % VA, transformer rating (400 kVA)
uk = 0.04; ukr = 0.01;                 % short-circuit voltage and its resistive part
Zb = g.V_ll^2 / g.S_tr;
Rt = ukr * Zb; Xt = sqrt((uk * Zb)^2 - Rt^2);
r_km = 0.208; x_km = 0.080;            % NAYY 4x150 SE, ohm/km
g.I_max_cable = 270;                   % A, thermal limit NAYY 4x150 SE
g.from = br.from + 1; g.to = br.to + 1;                 % 1-based indices
g.is_trafo = strcmp(br.type, 'trafo');
g.Z = (r_km + 1i * x_km) .* br.length_km;
g.Z(g.is_trafo) = Rt + 1i * Xt;
g.n_br = numel(g.from);
end

function t = readtable_compat(f)
% Minimal CSV reader that works in MATLAB and Octave (columns: from,to,type,length_km).
fid = fopen(f); fgetl(fid); c = textscan(fid, '%f %f %s %f', 'Delimiter', ','); fclose(fid);
t.from = c{1}; t.to = c{2}; t.type = c{3}; t.length_km = c{4};
end
