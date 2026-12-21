"""Unit tests for agent/rag_adapter.py (offline, lightweight)."""

import os
import subprocess
import sys
import tempfile
import unittest

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from rag_adapter import RAGTemplateAdapter, build_port_mapping
from rtl_generator import RTLPortEnforcer


class _FakeMatcher:
    def __init__(self, entries):
        self._entries = entries

    def search(self, spec_text, top_k=5, mode="hybrid"):
        best = self._entries[0] if self._entries else None
        conf = best.get("score", 0.0) if best else 0.0
        return best, "SIMILAR" if conf >= 0.35 else "CUSTOM", conf, self._entries[:top_k]


SAMPLE_COUNTER_RTL = """module old_counter (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       en,
    output reg  [7:0] q
);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            q <= 8'd0;
        else if (en)
            q <= q + 8'd1;
    end
endmodule
"""


class TestRAGTemplateAdapter(unittest.TestCase):
    def test_build_port_mapping_by_role_and_direction(self):
        src = [
            {"name": "clk", "direction": "input", "width": 1},
            {"name": "rst_n", "direction": "input", "width": 1},
            {"name": "en", "direction": "input", "width": 1},
            {"name": "q", "direction": "output", "width": 8},
        ]
        dst = [
            {"name": "clock", "direction": "input", "width": 1},
            {"name": "reset_n", "direction": "input", "width": 1},
            {"name": "enable", "direction": "input", "width": 1},
            {"name": "count_out", "direction": "output", "width": 8},
        ]
        mapping = build_port_mapping(src, dst)
        self.assertEqual(mapping["clk"], "clock")
        self.assertEqual(mapping["rst_n"], "reset_n")
        self.assertEqual(mapping["en"], "enable")
        self.assertEqual(mapping["q"], "count_out")

    def test_adapt_verilog_renames_and_lints_cleanly(self):
        spec_ports = [
            {"name": "clock", "direction": "input", "width": 1},
            {"name": "reset_n", "direction": "input", "width": 1},
            {"name": "enable", "direction": "input", "width": 1},
            {"name": "count_out", "direction": "output", "width": 8},
        ]
        adapter = RAGTemplateAdapter(matcher=_FakeMatcher([]))
        adapted, meta = adapter.adapt_verilog(
            SAMPLE_COUNTER_RTL,
            target_module="my_custom_cnt",
            spec_ports=spec_ports,
            port_enforcer=RTLPortEnforcer,
        )
        self.assertIsNotNone(adapted, msg=f"Adapt failed: {meta}")
        self.assertIn("module my_custom_cnt", adapted)
        self.assertIn("count_out", adapted)
        self.assertIn("clock", adapted)
        self.assertNotIn("old_counter", adapted)

        # Kiểm tra biên dịch thật bằng iverilog nếu có trên PATH
        with tempfile.TemporaryDirectory() as td:
            v_path = os.path.join(td, "my_custom_cnt.v")
            with open(v_path, "w", encoding="utf-8") as f:
                f.write(adapted)
            try:
                proc = subprocess.run(
                    ["iverilog", "-o", os.path.join(td, "out.vvp"), v_path],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
            except FileNotFoundError:
                pass

    def test_threshold_skips_low_score_entries(self):
        matcher = _FakeMatcher([
            {"name": "low_match", "score": 0.20, "golden_rtl": SAMPLE_COUNTER_RTL}
        ])
        adapter = RAGTemplateAdapter(matcher=matcher, min_score=0.35)
        code, meta = adapter.adapt_from_spec("test low score", "new_mod")
        self.assertIsNone(code)
        self.assertIsNone(meta)

    def test_adapt_from_spec_uses_high_score_entry(self):
        matcher = _FakeMatcher([
            {"name": "counter_ref", "score": 0.72, "golden_rtl": SAMPLE_COUNTER_RTL}
        ])
        adapter = RAGTemplateAdapter(matcher=matcher, min_score=0.35)
        code, meta = adapter.adapt_from_spec(
            "custom counter",
            "custom_cnt_v2",
            spec_ports=[
                {"name": "clk", "direction": "input", "width": 1},
                {"name": "rst_n", "direction": "input", "width": 1},
                {"name": "en", "direction": "input", "width": 1},
                {"name": "val", "direction": "output", "width": 8},
            ],
            port_enforcer=RTLPortEnforcer,
        )
        self.assertIsNotNone(code)
        self.assertEqual(meta["source_name"], "counter_ref")
        self.assertIn("module custom_cnt_v2", code)
        self.assertIn("val", code)


if __name__ == "__main__":
    unittest.main(verbosity=2)
