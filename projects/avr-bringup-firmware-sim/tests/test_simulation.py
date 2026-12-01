"""Run the bring-up firmware in simavr against the board models and check every self-test outcome."""
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import bringup as bu  # noqa: E402
from run_all import FAULTS  # noqa: E402

HAVE_TOOLS = all(shutil.which(t) for t in ("avr-gcc", "make"))


@unittest.skipUnless(HAVE_TOOLS, "avr-gcc toolchain not installed")
class Simulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bu.build()

    def test_nominal_board_passes_and_lights_led(self):
        r = bu.simulate()
        self.assertEqual(r.state, "done")
        self.assertTrue(all(r.results.values()), r.lines)
        self.assertEqual(len(r.results), 5)
        self.assertEqual(r.led, 1)
        self.assertEqual(r.ee_page, "55AA0FF000FF3CC3")

    def test_each_fault_fails_exactly_the_expected_tests(self):
        for name, args, expect in FAULTS[1:]:
            with self.subTest(name):
                r = bu.simulate(*args)
                failed = sorted(k for k, ok in r.results.items() if not ok)
                self.assertEqual(failed, sorted(expect), r.lines)
                self.assertEqual(r.led, 0 if expect else 1)

    def test_temperature_reading_within_0_3c_over_0_85c(self):
        for t in range(0, 86, 5):
            r = bu.simulate("--ntc-mv", bu.ntc_mv(t), "--tmp102-cdeg", t * 100)
            self.assertAlmostEqual(float(r.values["NTC.T"]), t, delta=0.3)
            self.assertAlmostEqual(float(r.values["TMP102.T"]), t, delta=0.07)

    def test_calibration_offset_applied(self):
        base = float(bu.simulate().values["NTC.T"])
        shifted = float(bu.simulate("--cal-offset-cdeg", "-120").values["NTC.T"])
        self.assertAlmostEqual(shifted - base, -1.20, places=2)

    def test_self_test_finishes_quickly(self):
        self.assertLess(bu.simulate().time_ms, 200.0)


if __name__ == "__main__":
    unittest.main()
