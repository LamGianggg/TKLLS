"""Unit, security, and end-to-end simulation tests for the sandboxed Python Golden Reference & Handshake Oracle."""
import json
from pathlib import Path
import tempfile
import unittest

import design
from design_contract import render_testbench, validate_contract
from eda_finder import find_iverilog
import model_flow as flow
from python_ref_oracle import (
    PYTHON_REF_FOR_HEADER_PLAN,
    PYTHON_REF_PLAN,
    _SafeRefVM,
    reconcile_python_ref_oracle,
    render_handshake_testbench,
)

ROOT = Path(__file__).resolve().parents[1]


class PythonRefOracleTests(unittest.TestCase):
    def test_security_sandbox_blocks_malicious_and_dos_payloads(self):
        bad_payloads = [
            "import os\ndef compute(inp):\n    return {'y': 0}\n",
            "def compute(inp):\n    return {'y': __import__('os').system('echo pwn')}\n",
            "def compute(inp):\n    return {'y': open('secret.txt').read()}\n",
            "def compute(inp):\n    return {'y': (1).__class__.__subclasses__()}\n",
            "def compute(inp):\n    while True:\n        pass\n",
            "def compute(inp):\n    return {'y': 1 << 10000}\n",
            "def compute(inp):\n    return {'y': 2 ** 100000}\n",
            "def compute(inp):\n    a = [0] * 1000000\n    return {'y': len(a)}\n",
            "def compute(inp):\n    return {'y': inp['a'] / 2}\n",
        ]
        for code in bad_payloads:
            with self.assertRaises(ValueError, msg=f"Payload must fail safely: {code}"):
                vm = _SafeRefVM(code)
                vm.call("compute", {"a": 4})

    def test_combinational_python_ref_and_iverilog_sim(self):
        plan = {
            "top": "bcd_to_excess3",
            "behavior": "Chuyen BCD sang ma Du 3 (BCD + 3) khi valid_in=1, bao error_code=1 neu bcd_in > 9",
            "inputs": {"bcd_in": 4, "valid_in": 1},
            "outputs": {"excess3_out": 4, "error_code": 1},
            "clock": None,
            "synchronous_reset": None,
            "asynchronous_reset": None,
            "ref_mode": "combinational",
            "python_ref": (
                "def compute(inp):\n"
                "    if not inp['valid_in']:\n"
                "        return {'excess3_out': 0, 'error_code': 0}\n"
                "    if inp['bcd_in'] > 9:\n"
                "        return {'excess3_out': 0, 'error_code': 1}\n"
                "    return {'excess3_out': inp['bcd_in'] + 3, 'error_code': 0}\n"
            ),
            "stimuli": [
                {"bcd_in": 0, "valid_in": 1},
                {"bcd_in": 5, "valid_in": 1},
                {"bcd_in": 9, "valid_in": 1},
                {"bcd_in": 12, "valid_in": 1},
                {"bcd_in": 4, "valid_in": 0},
            ],
        }
        self.assertTrue(reconcile_python_ref_oracle(plan))
        self.assertNotIn("python_ref", plan)
        self.assertEqual(plan["oracle_source"], "python_ref")
        by_in = {(c["in"]["bcd_in"], c["in"]["valid_in"]): c["out"] for c in plan["cases"]}
        self.assertEqual(by_in[(5, 1)], {"excess3_out": 8, "error_code": 0})
        self.assertEqual(by_in[(12, 1)], {"excess3_out": 0, "error_code": 1})

        if find_iverilog():
            good_rtl = (
                "module bcd_to_excess3(input [3:0] bcd_in, input valid_in, output reg [3:0] excess3_out, output reg error_code);\n"
                "always @(*) begin\n"
                "  if (!valid_in) begin excess3_out = 4'd0; error_code = 1'b0; end\n"
                "  else if (bcd_in > 4'd9) begin excess3_out = 4'd0; error_code = 1'b1; end\n"
                "  else begin excess3_out = bcd_in + 4'd3; error_code = 1'b0; end\n"
                "end\nendmodule\n"
            )
            bad_rtl = good_rtl.replace("+ 4'd3", "+ 4'd2")
            with tempfile.TemporaryDirectory() as d:
                wd = Path(d)
                (wd / "tb.v").write_text(render_testbench(plan), encoding="ascii")
                (wd / "good.v").write_text(good_rtl, encoding="ascii")
                (wd / "bad.v").write_text(bad_rtl, encoding="ascii")
                st_ok, log_ok = flow.simulate(wd, "good.v", "tb.v", "tb_bcd_to_excess3")
                self.assertEqual(st_ok, "passed", log_ok)
                st_bad, _ = flow.simulate(wd, "bad.v", "tb.v", "tb_bcd_to_excess3")
                self.assertEqual(st_bad, "failed")

    def test_sequential_python_ref_shift_reg_and_pulse_detector_sim(self):
        # 1. Universal 4-bit shift register (auto-prepends rst step too)
        sr_plan = {
            "top": "shift_reg_universal",
            "behavior": "Thanh ghi dich van nang 4 bit dong bo",
            "inputs": {"clk": 1, "rst": 1, "mode": 2, "sin_left": 1, "sin_right": 1, "d_in": 4},
            "outputs": {"q_out": 4},
            "clock": {"name": "clk", "edge": "posedge", "mhz": None},
            "synchronous_reset": "rst",
            "ref_mode": "sequential",
            "python_ref": (
                "def step(state, inp):\n"
                "    q = state.get('q', 0)\n"
                "    if inp['rst']:\n"
                "        q = 0\n"
                "    elif inp['mode'] == 3:\n"
                "        q = inp['d_in'] & 0xF\n"
                "    elif inp['mode'] == 1:\n"
                "        q = ((q << 1) | (inp['sin_left'] & 1)) & 0xF\n"
                "    elif inp['mode'] == 2:\n"
                "        q = ((inp['sin_right'] & 1) << 3) | ((q >> 1) & 0x7)\n"
                "    state['q'] = q\n"
                "    return {'q_out': q}\n"
            ),
            "stimuli": [
                {"rst": 0, "mode": 3, "d_in": 0b1010, "sin_left": 0, "sin_right": 0},
                {"rst": 0, "mode": 1, "d_in": 0, "sin_left": 1, "sin_right": 0},
                {"rst": 0, "mode": 2, "d_in": 0, "sin_left": 0, "sin_right": 1},
                {"rst": 0, "mode": 0, "d_in": 15, "sin_left": 0, "sin_right": 0},
                {"rst": 1, "mode": 3, "d_in": 15, "sin_left": 0, "sin_right": 0},
            ],
        }
        self.assertTrue(reconcile_python_ref_oracle(sr_plan))
        self.assertEqual(sr_plan["cases"][0]["in"]["rst"], 1)
        self.assertEqual([c["out"]["q_out"] for c in sr_plan["cases"] if not c.get("stress")], [0, 0b1010, 0b0101, 0b1010, 0b1010, 0])

        # 2. 2-FF rising-edge pulse detector
        pd_plan = {
            "top": "pulse_detector",
            "behavior": "Mach phat hien canh len voi 2 tang Flip-Flop dong bo",
            "inputs": {"clk": 1, "rst": 1, "din": 1},
            "outputs": {"pulse_out": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": None},
            "synchronous_reset": "rst",
            "ref_mode": "sequential",
            "python_ref": (
                "def step(state, inp):\n"
                "    if inp['rst']:\n"
                "        state['ff1'] = 0\n"
                "        state['ff2'] = 0\n"
                "        state['prev'] = 0\n"
                "        state['pulse'] = 0\n"
                "    else:\n"
                "        ff1 = inp['din'] & 1\n"
                "        ff2 = state.get('ff1', 0)\n"
                "        prev = state.get('ff2', 0)\n"
                "        pulse = 1 if (ff2 == 1 and prev == 0) else 0\n"
                "        state['ff1'] = ff1\n"
                "        state['ff2'] = ff2\n"
                "        state['prev'] = prev\n"
                "        state['pulse'] = pulse\n"
                "    return {'pulse_out': state['pulse']}\n"
            ),
            "stimuli": [
                {"rst": 1, "din": 0},
                {"rst": 0, "din": 1},
                {"rst": 0, "din": 1},
                {"rst": 0, "din": 1},
                {"rst": 0, "din": 0},
                {"rst": 0, "din": 1},
                {"rst": 0, "din": 1},
            ],
        }
        self.assertTrue(reconcile_python_ref_oracle(pd_plan))
        self.assertEqual([c["out"]["pulse_out"] for c in pd_plan["cases"] if not c.get("stress")], [0, 0, 1, 0, 0, 0, 1])

        if find_iverilog():
            sr_rtl = (
                "module shift_reg_universal(input clk, rst, input [1:0] mode, input sin_left, sin_right, input [3:0] d_in, output reg [3:0] q_out);\n"
                "always @(posedge clk) if (rst) q_out <= 4'd0; else case (mode)\n"
                "  2'b00: q_out <= q_out; 2'b01: q_out <= {q_out[2:0], sin_left};\n"
                "  2'b10: q_out <= {sin_right, q_out[3:1]}; 2'b11: q_out <= d_in; endcase\nendmodule\n"
            )
            pd_good = (
                "module pulse_detector(input clk, rst, din, output reg pulse_out);\n"
                "reg ff1, ff2;\n"
                "always @(posedge clk) if (rst) begin ff1<=0; ff2<=0; pulse_out<=0; end\n"
                "else begin ff1<=din; ff2<=ff1; pulse_out <= (ff1 & ~ff2); end\nendmodule\n"
            )
            pd_bad = (
                "module pulse_detector(input clk, rst, din, output reg pulse_out);\n"
                "reg d_prev;\n"
                "always @(posedge clk) if (rst) begin d_prev<=0; pulse_out<=0; end\n"
                "else begin d_prev<=din; pulse_out <= (din & ~d_prev); end\nendmodule\n"
            )
            with tempfile.TemporaryDirectory() as d:
                wd = Path(d)
                (wd / "sr_tb.v").write_text(render_testbench(sr_plan), encoding="ascii")
                (wd / "sr.v").write_text(sr_rtl, encoding="ascii")
                st_sr, log_sr = flow.simulate(wd, "sr.v", "sr_tb.v", "tb_shift_reg_universal")
                self.assertEqual(st_sr, "passed", log_sr)

                (wd / "pd_tb.v").write_text(render_testbench(pd_plan), encoding="ascii")
                (wd / "pd_good.v").write_text(pd_good, encoding="ascii")
                (wd / "pd_bad.v").write_text(pd_bad, encoding="ascii")
                st_pg, log_pg = flow.simulate(wd, "pd_good.v", "pd_tb.v", "tb_pulse_detector")
                self.assertEqual(st_pg, "passed", log_pg)
                st_pb, _ = flow.simulate(wd, "pd_bad.v", "pd_tb.v", "tb_pulse_detector")
                self.assertEqual(st_pb, "failed")

    def test_handshake_python_ref_and_iverilog_protocol_verification(self):
        hs_plan = {
            "top": "nhan_cong_dich_phai_4bit",
            "behavior": "Nhan cong dich phai 4-bit trong 4 chu ky start/done",
            "inputs": {"clk": 1, "rst": 1, "start": 1, "a": 4, "b": 4},
            "outputs": {"product": 8, "done": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "ref_mode": "handshake",
            "handshake": {"start": "start", "done": "done", "max_latency": 8},
            "python_ref": "def compute(inp):\n    return {'product': (inp['a'] * inp['b']) & 0xFF}\n",
            "stimuli": [{"a": 0, "b": 9}, {"a": 1, "b": 1}, {"a": 5, "b": 3}, {"a": 7, "b": 6}, {"a": 15, "b": 15}],
        }
        self.assertTrue(reconcile_python_ref_oracle(hs_plan))
        self.assertEqual(hs_plan["verification_mode"], "python_handshake")
        self.assertEqual(hs_plan["cases"], [])
        validate_contract(hs_plan)
        tb_txt = render_handshake_testbench(hs_plan)

        if find_iverilog():
            good_mul = (
                "module nhan_cong_dich_phai_4bit(input clk, rst, start, input [3:0] a, b, output reg [7:0] product, output reg done);\n"
                "reg busy; reg [1:0] cnt; reg [7:0] acc; reg [3:0] m_reg; reg [4:0] sum_v; reg [7:0] next_acc;\n"
                "always @(*) begin\n"
                "  sum_v = acc[0] ? ({1'b0, acc[7:4]} + {1'b0, m_reg}) : {1'b0, acc[7:4]};\n"
                "  next_acc = {sum_v, acc[3:1]};\n"
                "end\n"
                "always @(posedge clk) begin\n"
                "  if (rst) begin busy<=0; cnt<=0; acc<=0; m_reg<=0; product<=0; done<=0; end\n"
                "  else if (!busy) begin done<=0; if (start) begin m_reg<=a; acc<={4'd0, b}; cnt<=0; busy<=1; end end\n"
                "  else begin acc<=next_acc; if (cnt==2'd3) begin busy<=0; product<=next_acc; done<=1; end else cnt<=cnt+2'd1; end\n"
                "end\nendmodule\n"
            )
            buggy_nba = (
                "module nhan_cong_dich_phai_4bit(input clk, rst, start, input [3:0] a, b, output reg [7:0] product, output reg done);\n"
                "reg busy; reg [1:0] cnt; reg [7:0] acc; reg [3:0] m_reg;\n"
                "always @(posedge clk) begin\n"
                "  if (rst) begin busy<=0; cnt<=0; acc<=0; m_reg<=0; product<=0; done<=0; end\n"
                "  else if (!busy) begin done<=0; if (start) begin m_reg<=a; acc<={4'd0, b}; cnt<=0; busy<=1; end end\n"
                "  else begin\n"
                "    if (acc[0]) begin acc <= acc >> 1; acc[7:4] <= acc[7:4] + m_reg; end else acc <= acc >> 1;\n"
                "    if (cnt==2'd3) begin busy<=0; product<=acc; done<=1; end else cnt<=cnt+2'd1;\n"
                "  end\nend\nendmodule\n"
            )
            spurious_done = good_mul.replace("else if (!busy) begin done<=0;", "else if (!busy) begin done<=1;")
            two_pulses = good_mul.replace("done<=0; if (start)", "if (start) done<=1; else done<=0;")
            wrong_async = good_mul.replace("always @(posedge clk)", "always @(posedge clk or posedge rst)")

            with tempfile.TemporaryDirectory() as d:
                wd = Path(d)
                (wd / "tb.v").write_text(tb_txt, encoding="ascii")
                (wd / "good.v").write_text(good_mul, encoding="ascii")
                st_ok, log_ok = flow.simulate(wd, "good.v", "tb.v", "tb_nhan_cong_dich_phai_4bit")
                self.assertEqual(st_ok, "passed", log_ok)

                for tag, bad_src in [
                    ("nba", buggy_nba),
                    ("spurious", spurious_done),
                    ("two_pulses", two_pulses),
                    ("async", wrong_async),
                ]:
                    p_bad = wd / f"bad_{tag}.v"
                    p_bad.write_text(bad_src, encoding="ascii")
                    st_b, _ = flow.simulate(wd, p_bad.name, "tb.v", "tb_nhan_cong_dich_phai_4bit")
                    self.assertEqual(st_b, "failed", f"Expected failure on {tag} bug")

    def test_planner_fastpath_rescue_and_handshake_diagnostic(self):
        mul_spec = (ROOT / "benchmarks/veriprefer/nhan_cong_dich_phai_4bit.md").read_text(encoding="utf-8")
        sr_spec = (ROOT / "benchmarks/verilog_eval/shift_reg_universal.md").read_text(encoding="utf-8")

        # 1. Self-healing retry when attempt 1 python_ref has syntax issue ('/' instead of '//')
        bad_py = {
            "top": "nhan_cong_dich_phai_4bit",
            "behavior": "Nhan 4 bit",
            "inputs": {"clk": 1, "rst": 1, "start": 1, "a": 4, "b": 4},
            "outputs": {"product": 8, "done": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "ref_mode": "handshake",
            "handshake": {"start": "start", "done": "done", "max_latency": 8},
            "python_ref": "def compute(inp):\n    return {'product': inp['a'] / 2}\n",
            "stimuli": [{"a": 5, "b": 3}],
        }
        good_py = dict(bad_py, python_ref="def compute(inp):\n    return {'product': (inp['a'] * inp['b']) & 0xFF}\n",
                       stimuli=[{"a": 5, "b": 3}, {"a": 7, "b": 6}, {"a": 0, "b": 9}, {"a": 15, "b": 15}])
        seen_prompts = []

        def fake_retry(q, ins, obj, temperature=0.0):
            seen_prompts.append((q, ins))
            return json.dumps(bad_py if len(seen_prompts) == 1 else good_py), {}

        with tempfile.TemporaryDirectory() as d:
            report = {"planning_usage": []}
            plan, _ = design.plan_design(mul_spec, fake_retry, Path(d), report)
            self.assertEqual(seen_prompts[0][1], PYTHON_REF_PLAN)
            self.assertIn("python_ref error", seen_prompts[1][0])
            self.assertEqual(plan["verification_mode"], "python_handshake")
            self.assertTrue(report.get("oracle_reconciled"))
            self.assertTrue(report.get("plan_fastpath"))

        # 2. 1-shot fastpath for shift_reg_universal
        sr_reply = json.dumps({
            "top": "shift_reg_universal",
            "behavior": "Universal shift register",
            "inputs": {"clk": 1, "rst": 1, "mode": 2, "sin_left": 1, "sin_right": 1, "d_in": 4},
            "outputs": {"q_out": 4},
            "clock": {"name": "clk", "edge": "posedge", "mhz": None},
            "synchronous_reset": "rst",
            "ref_mode": "sequential",
            "python_ref": (
                "def step(state, inp):\n"
                "    q = 0 if inp['rst'] else (inp['d_in'] if inp['mode']==3 else state.get('q', 0))\n"
                "    state['q'] = q & 0xF\n"
                "    return {'q_out': state['q']}\n"
            ),
            "stimuli": [{"rst": 1, "mode": 0, "sin_left": 0, "sin_right": 0, "d_in": 0},
                        {"rst": 0, "mode": 3, "sin_left": 0, "sin_right": 0, "d_in": 11}],
        })
        seen_sr = []
        with tempfile.TemporaryDirectory() as d:
            rep_sr = {"planning_usage": []}
            plan_sr, _ = design.plan_design(
                sr_spec,
                lambda q, ins, obj, temperature=0.0: (seen_sr.append(ins), (sr_reply, {}))[1],
                Path(d),
                rep_sr,
            )
            self.assertEqual(seen_sr, [PYTHON_REF_PLAN])
            self.assertEqual(plan_sr["cases"][1]["out"]["q_out"], 11)
            self.assertTrue(rep_sr.get("plan_fastpath"))

        # 3. Resilient fallback PYTHON_REF_FOR_HEADER_PLAN rescue before smoke_vectors
        broken_full = json.dumps({
            "top": "weird_div",
            "behavior": "Chia nguyen",
            "inputs": {"clk": 1, "rst": 1, "start": 1, "a": 8, "b": 8},
            "outputs": {"q": 8, "done": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "cases": [{"in": {"rst": 1, "start": 0, "a": 0, "b": 0}, "out": {"q": 0, "done": 0}}] * 4,
        })
        rescue_reply = json.dumps({
            "ref_mode": "handshake",
            "handshake": {"start": "start", "done": "done", "max_latency": 16},
            "python_ref": "def compute(inp):\n    return {'q': 0 if inp['b'] == 0 else inp['a'] // inp['b']}\n",
            "stimuli": [{"a": 15, "b": 3}, {"a": 20, "b": 4}, {"a": 9, "b": 2}, {"a": 12, "b": 5}],
        })
        call_ins = []

        def fake_rescue(q, ins, obj, temperature=0.0):
            call_ins.append(ins)
            if ins == PYTHON_REF_FOR_HEADER_PLAN:
                return rescue_reply, {}
            return broken_full, {}

        with tempfile.TemporaryDirectory() as d:
            rep_res = {"planning_usage": []}
            plan_res, _ = design.plan_design("Mach chia hai so 8 bit", fake_rescue, Path(d), rep_res)
            self.assertIn(PYTHON_REF_FOR_HEADER_PLAN, call_ins)
            self.assertEqual(rep_res.get("plan_fallback"), "python_ref_rescue")
            self.assertEqual(plan_res["verification_mode"], "python_handshake")

        # 4. Handshake reflection diagnostics
        hs_contract = {
            "top": "mul4",
            "verification_mode": "python_handshake",
            "handshake": {
                "start": "start",
                "done": "done",
                "max_latency": 8,
                "transactions": [{"in": {"a": 5, "b": 3}, "out": {"product": 15}}],
            },
        }
        d0 = flow.reflection_diagnostic("", "SPEC2RTL_FAIL tx=1 done_pulses=0 (expected exactly 1 pulse within 8 cycles)", contract=hs_contract)
        d2 = flow.reflection_diagnostic("", "SPEC2RTL_FAIL tx=1 done_pulses=2 (expected exactly 1 pulse within 8 cycles)", contract=hs_contract)
        self.assertIn("HANDSHAKE FIX", d0)
        self.assertIn("{'a': 5, 'b': 3}", d0)
        self.assertIn("SINGLE 1-clock-cycle pulse", d2)


if __name__ == "__main__":
    unittest.main()
