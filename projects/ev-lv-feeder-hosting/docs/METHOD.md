# Method, assumptions and limits

## Network
- Slack: 20 kV busbar at 1.00 p.u. Transformer 20/0.4 kV, 400 kVA, uk = 4 %, uk,r = 1 %, no-load losses neglected, neutral tap.
- Four radial feeders, NAYY 4x150 SE (R' = 0.208 ohm/km, X' = 0.080 ohm/km, thermal limit 270 A), lengths 300, 450, 600 and 750 m, 32 equally spaced house connections each. Service cables are not modelled.
- Balanced three-phase load flow (positive sequence). Real LV networks are unbalanced; single-phase loads and chargers would lower the hosting capacity.

## Load flow
- Backward/forward sweep with constant-power loads, tolerance 1e-9 p.u. Node numbering guarantees parent before child, so one backward and one forward pass per iteration.
- Cross-checked against pandapower 3.5 (Newton-Raphson) on the same network: see README.

## Profiles (synthetic, seeded, `python/make_inputs.py`)
- Households: hand-built daily shapes resembling the H0 standard load profile (winter workday, summer weekend), scaled to 3,500 kWh per year, with a random +/- 1 h shift, log-normal noise and a size factor per house; cos phi = 0.95 inductive. Not the official BDEW tables.
- EVs: one car per household at most; which households get a car at each EV share is fixed by a seeded random order. Winter: arrival N(18:00, 1.5 h), departure N(07:00, 0.75 h), daily distance log-normal around 38 km, 0.22 kWh/km including charging losses (mean need 9.8 kWh). 11 kW wallboxes at cos phi = 1.
- Summer: 8 kWp PV on every second house, clear-sky curve peaking at 70 % of kWp; EV need log-normal around 10 kWh.

## Strategies
- Valley filling: greedy water filling in 0.5 kW steps on the transformer load, cars that leave first are scheduled first. Perfect forecast and central coordination: an upper bound for smart charging.
- §14a EnWG: the minimum of 4.2 kW per controllable device follows the BNetzA rules in force since 2024; the trigger here is any limit violation in the step, decided with a full load flow.
- V2G: up to 7 kW and 8 kWh per car during 17:00 to 22:00, only while the step is above the day's mean transformer load; the energy given back is recharged outside the peak window. Battery wear, charger efficiency and the current German rules for feeding back from cars are not modelled.

## Limits
- One synthetic network and one day per season: the numbers show the effect of each strategy, not the hosting capacity of a real network.
- 15-minute averages: EN 50160 is assessed on 10-minute means, so short voltage dips are not captured.
