"""Numerical checks of the ngspice stage models against hand calculations and design limits."""
import math
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sfv import design as d, spice, studies  # noqa: E402

HAVE_NGSPICE = shutil.which("ngspice") is not None


class HandCalculations(unittest.TestCase):
    def test_ntc_round_trip(self):
        for t in (-20, 0, 25, 60, 100):
            self.assertAlmostEqual(d.ntc_t(d.ntc_r(t)), t, places=9)

    def test_ntc_is_r25_at_25c(self):
        self.assertAlmostEqual(d.ntc_r(25.0), d.R25, places=6)

    def test_sallen_key_design_targets(self):
        fc, q = d.sk_fc_q()
        self.assertTrue(9.5 < fc < 11.5, fc)
        self.assertTrue(0.70 < q < 0.78, q)

    def test_code_conversion_mid_scale(self):
        # R_ntc = R_fix gives half scale and 25 °C
        self.assertAlmostEqual(d.code_to_temp(512), 25.0, places=6)


@unittest.skipUnless(HAVE_NGSPICE, "ngspice not installed")
class SpiceStages(unittest.TestCase):
    def test_dc_matches_divider_equation(self):
        for t in (0.0, 25.0, 85.0):
            v = spice.op_adc_voltage(d.ntc_r(t))
            self.assertLess(abs(v - d.divider_v(t)), 1e-4, t)  # buffer error < 0.1 mV

    def test_offset_moves_output_by_vos(self):
        v0 = spice.op_adc_voltage(d.R25)
        v1 = spice.op_adc_voltage(d.R25, vos=4.5e-3)
        self.assertAlmostEqual(abs(v1 - v0), 4.5e-3, delta=1e-4)  # sign: Vos in series with + input

    def test_ac_corner_close_to_hand_calc_for_low_source_impedance(self):
        _, m = studies.ac_response(temps=(100.0,))
        fc, _ = d.sk_fc_q()
        self.assertLess(abs(m["100"]["f3db_hz"] - fc) / fc, 0.05)
        self.assertLess(m["100"]["gain_50hz_db"], -25.0)

    def test_corner_falls_as_source_impedance_rises(self):
        _, m = studies.ac_response(temps=(-20.0, 100.0))
        self.assertLess(m["-20"]["f3db_hz"], m["100"]["f3db_hz"])

    def test_supply_regulates_at_usb_minimum_full_load(self):
        _, r = studies.supply_sweep(vins=[4.75], loads=(0.25,))
        self.assertGreater(r["250mA"]["headroom_at_vin_min_v"], 0.0)

    def test_step_settles_and_overshoot_matches_q(self):
        _, m = studies.step_response()
        self.assertLess(m["settle_half_lsb_ms"], 200.0)
        self.assertLess(m["overshoot_pct"], 10.0)

    def test_monte_carlo_ratiometric_beats_fixed_reference(self):
        _, s = studies.monte_carlo(n=60, temps=(0.0, 25.0))
        self.assertLess(s["0.1 % R_fix, ratiometric"]["worst_p95_c"],
                        s["0.1 % R_fix, fixed 3.3 V reference"]["worst_p95_c"])
        self.assertLessEqual(s["0.1 % R_fix, ratiometric, zero offset"]["worst_p95_c"],
                             s["0.1 % R_fix, ratiometric"]["worst_p95_c"] + 1e-9)


if __name__ == "__main__":
    unittest.main()
