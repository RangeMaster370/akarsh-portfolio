"""Host unit tests of firmware/convert.c, compiled with gcc and loaded through ctypes."""
import ctypes
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import bringup as bu  # noqa: E402


@unittest.skipUnless(shutil.which("gcc"), "gcc not installed")
class Convert(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = bu.host_library()

    def test_ntc_conversion_matches_python_reference(self):
        for code in range(8, 1017):
            self.assertAlmostEqual(self.lib.ntc_code_to_centideg(code) / 100, bu.ref_code_to_temp(code), delta=0.006)

    def test_mid_scale_is_25c(self):
        self.assertEqual(self.lib.ntc_code_to_centideg(512), 2500)

    def test_open_and_short_codes_rejected(self):
        for code in (0, 7, 1017, 1023):
            self.assertEqual(self.lib.ntc_code_to_centideg(code), -32768)

    def test_vmon_scaling(self):
        self.assertEqual(self.lib.vmon_code_to_mv(517, 3300, 3), 4998)   # 517 * 3300 * 3 / 1024 = 4998.2
        self.assertEqual(self.lib.vmon_code_to_mv(0, 3300, 3), 0)

    def test_tmp102_register_decoding(self):
        # datasheet examples: 0x190 -> 25 degC, 0xE70 -> -25 degC, 0x7FF -> 127.9375 degC
        self.assertEqual(self.lib.tmp102_raw_to_centideg(0x19, 0x00), 2500)
        self.assertEqual(self.lib.tmp102_raw_to_centideg(0xE7, 0x00), -2500)
        self.assertEqual(self.lib.tmp102_raw_to_centideg(0x7F, 0xF0), 12793)

    def test_crc8_check_value(self):
        self.assertEqual(self.lib.crc8(b"123456789", 9), 0xF4)          # CRC-8 (poly 0x07) check value

    def test_calibration_record(self):
        rec = bytearray([0x5A, 50, 0])
        rec.append(self.lib.crc8(bytes(rec), 3))
        out = ctypes.create_string_buffer(8)
        self.assertEqual(self.lib.cal_decode(bytes(rec), out), 1)
        rec[3] ^= 0x01
        self.assertEqual(self.lib.cal_decode(bytes(rec), out), 0)
        rec[3] ^= 0x01
        rec[0] = 0x00
        self.assertEqual(self.lib.cal_decode(bytes(rec), out), 0)


if __name__ == "__main__":
    unittest.main()
