"""Unit tests for agent/vcd_inspector.py (lightweight, pure Python)."""

import os
import sys
import tempfile
import unittest

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from vcd_inspector import extract_fail_timestamp, inspect_vcd_delta


SAMPLE_VCD = """$timescale 1ns $end
$scope module tb $end
$var wire 1 ! clk $end
$var wire 1 # rst $end
$var reg 4 $ count $end
$upscope $end
$enddefinitions $end
#0
0!
1#
b0000 $
#10
1!
0#
#20
0!
#30
1!
b0001 $
#40
0!
#50
1!
b0010 $
#60
0!
#70
1!
b0011 $
#80
0!
"""


class TestVCDInspector(unittest.TestCase):
    def test_extract_fail_timestamp_variants(self):
        self.assertEqual(extract_fail_timestamp("[FAIL] MISMATCH at 50ns: got 2"), 50)
        self.assertEqual(extract_fail_timestamp("ERROR @30: wrong output"), 30)
        self.assertEqual(extract_fail_timestamp("FAIL time=70 expected 4"), 70)
        self.assertIsNone(extract_fail_timestamp("PASS all tests"))

    def test_inspect_around_t_fail(self):
        with tempfile.TemporaryDirectory() as td:
            vcd = os.path.join(td, "sample.vcd")
            with open(vcd, "w", encoding="utf-8") as f:
                f.write(SAMPLE_VCD)
            res = inspect_vcd_delta(vcd, sim_log="[FAIL] MISMATCH at 50ns", window_steps=4)
            self.assertEqual(res["mode"], "around_t_fail")
            self.assertEqual(res["t_fail"], 50)
            self.assertEqual(res["timescale"], "1ns")
            times = [e["time"] for e in res["events"]]
            self.assertIn(50, times)
            self.assertIn("T_fail=50", res["table_text"])
            self.assertIn("count=b0010", res["table_text"])

    def test_inspect_tail_window_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            vcd = os.path.join(td, "sample.vcd")
            with open(vcd, "w", encoding="utf-8") as f:
                f.write(SAMPLE_VCD)
            res = inspect_vcd_delta(vcd, sim_log="ERROR without timestamp", window_steps=3)
            self.assertEqual(res["mode"], "tail_window")
            self.assertIsNone(res["t_fail"])
            self.assertEqual(len(res["events"]), 3)
            self.assertEqual(res["events"][-1]["time"], 80)


if __name__ == "__main__":
    unittest.main(verbosity=2)
