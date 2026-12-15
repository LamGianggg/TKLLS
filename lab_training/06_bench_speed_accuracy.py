#!/usr/bin/env python3
"""06_bench_speed_accuracy.py — Do TOC DO (giay, tok/s) & DO CHINH XAC CHUC NANG (vvp Testbench that)
cho model 14B tren GPU Lab (bcseserver1) tren bo 10 mach thuc te Cap 1 -> Cap 3.

Bao gom:
  - Cap 1: sat_add_7_comb, popcount_8bit, up_down_counter_4bit, gray_counter_4bit, rising_edge_det
  - Cap 2: seq_detect_1011, pwm_4bit, sync_fifo_4x8
  - Cap 3: nhan_cong_dich_phai_4bit (Shift-and-Add 4 chu ky co start/done!), uart_tx_8n1_1clk

So sanh 2 che do:
  1) Pass@1 (1-shot, temp=0, kb4_orpo)
  2) Closed-Loop Pass@3 (neu FAIL tu dua log `SPEC2RTL_FAIL` / `iverilog` sang `kb3_lora_repair` hoac Best-of-N)

Chay tren bcseserver1:
  CUDA_VISIBLE_DEVICES=2 python lab_training/06_bench_speed_accuracy.py \
    --model Qwen/Qwen2.5-Coder-14B-Instruct \
    --rtl-adapter ~/vlgdb/outputs/kb4_orpo/adapter \
    --repair-adapter ~/vlgdb/outputs/kb3_lora_repair/adapter \
    --out ~/vlgdb/outputs/bench_10circuits_14b.json
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "2")
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from eda_verifier import extract_verilog, find_eda_bins, lint_rtl

SYSTEM_RTL = (
    "Write synthesizable IEEE 1364-2001 Verilog for Quartus II. Preserve the exact "
    "module name, port widths, reset type, and cycle behavior. Return only a single RTL module."
)

SYSTEM_REPAIR = (
    "You are an expert Verilog-2001 RTL debugger for Altera Quartus II and Icarus Verilog. "
    "Fix all syntax, lint, and functional bugs using the simulation error log. "
    "Return ONLY the corrected single IEEE 1364-2001 Verilog module."
)

# 10 bai chuan hoa Cap 1 -> Cap 3 kem Self-Checking Testbench (so sanh `!==` bat ca X/Z)
SUITE = [
    {
        "id": "c1_sat_add_7",
        "tier": "Cap1-Comb",
        "top": "sat_add_7",
        "prompt": (
            "Viết module tổ hợp sat_add_7. Ngõ vào a, b không dấu 7 bit (input [6:0] a, b). "
            "Ngõ ra y không dấu 7 bit (output [6:0] y) bằng tổng a + b, nếu tổng vượt quá 127 thì bão hòa tại 127."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg [6:0] a, b; wire [6:0] y; integer i, s, exp, err=0;
  sat_add_7 dut(.a(a), .b(b), .y(y));
  initial begin
    for (i=0; i<40; i=i+1) begin
      if (i==0) begin a=0; b=0; end
      else if (i==1) begin a=127; b=0; end
      else if (i==2) begin a=127; b=1; end
      else if (i==3) begin a=100; b=50; end
      else if (i==4) begin a=127; b=127; end
      else begin a=(i*37+11)&127; b=(i*53+7)&127; end
      #5; s = a + b; exp = (s > 127) ? 127 : s;
      if (y !== exp[6:0]) begin $display("SPEC2RTL_FAIL a=%0d b=%0d exp=%0d got=%0d", a, b, exp, y); err=err+1; $finish; end
    end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c1_popcount_8",
        "tier": "Cap1-Comb",
        "top": "popcount_8",
        "prompt": (
            "Viết module tổ hợp popcount_8 đếm số bit 1 song song trong 1 từ dữ liệu 8 bit. "
            "Ngõ vào din 8 bit (input [7:0] din), ngõ ra count 4 bit (output [3:0] count) là số lượng bit bằng 1 trong din."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg [7:0] din; wire [3:0] count; integer i, k, exp;
  popcount_8 dut(.din(din), .count(count));
  initial begin
    for (i=0; i<256; i=i+5) begin
      din = i[7:0]; #5;
      exp = 0; for (k=0; k<8; k=k+1) exp = exp + din[k];
      if (count !== exp[3:0]) begin $display("SPEC2RTL_FAIL din=%b exp=%0d got=%0d", din, exp, count); $finish; end
    end
    din = 8'hFF; #5; if (count !== 4'd8) begin $display("SPEC2RTL_FAIL din=FF exp=8 got=%0d", count); $finish; end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c1_updown_cnt4",
        "tier": "Cap1-Seq",
        "top": "dem_len_xuong_4bit",
        "prompt": (
            "Viết module dem_len_xuong_4bit tại cạnh lên clk, reset đồng bộ mức cao rst=1 đưa q 4 bit về 0. "
            "Ngõ vào: clk, rst, en, up (đều 1 bit). Ngõ ra: output reg [3:0] q. "
            "Khi rst=0: nếu en=0 giữ nguyên q; nếu en=1 và up=1 tăng q thêm 1 (cuộn 15->0); nếu en=1 và up=0 giảm q đi 1 (cuộn 0->15)."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg clk=0, rst=1, en=0, up=1; wire [3:0] q; reg [3:0] exp=0; integer i;
  dem_len_xuong_4bit dut(.clk(clk),.rst(rst),.en(en),.up(up),.q(q));
  always #5 clk = ~clk;
  initial begin
    @(posedge clk); #1; if (q !== 4'd0) begin $display("SPEC2RTL_FAIL rst got=%0d", q); $finish; end
    rst=0;
    for (i=0; i<30; i=i+1) begin
      @(negedge clk);
      en = (i != 4 && i != 12);
      up = (i < 18);
      if (en) exp = up ? (exp + 4'd1) : (exp - 4'd1);
      @(posedge clk); #1;
      if (q !== exp) begin $display("SPEC2RTL_FAIL cyc=%0d en=%b up=%b exp=%0d got=%0d", i, en, up, exp, q); $finish; end
    end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c1_gray_cnt4",
        "tier": "Cap1-Seq",
        "top": "gray_counter_4bit",
        "prompt": (
            "Viết module gray_counter_4bit đếm mã Gray 4 bit tại cạnh lên clk, reset đồng bộ rst=1 đưa ngõ ra gray 4 bit về 0. "
            "Ngõ vào: clk, rst, en (1 bit). Ngõ ra: output [3:0] gray. "
            "Khi rst=0 và en=1 tăng bộ đếm nhị phân bên trong thêm 1 (0..15) và xuất mã Gray tương ứng (bin ^ (bin >> 1)); khi en=0 giữ nguyên."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg clk=0, rst=1, en=0; wire [3:0] gray; reg [3:0] b=0, exp; integer i;
  gray_counter_4bit dut(.clk(clk),.rst(rst),.en(en),.gray(gray));
  always #5 clk = ~clk;
  initial begin
    @(posedge clk); #1; if (gray !== 4'd0) begin $display("SPEC2RTL_FAIL rst got=%b", gray); $finish; end
    rst=0;
    for (i=0; i<22; i=i+1) begin
      @(negedge clk); en = (i != 5 && i != 11);
      if (en) b = b + 4'd1;
      exp = b ^ (b >> 1);
      @(posedge clk); #1;
      if (gray !== exp) begin $display("SPEC2RTL_FAIL cyc=%0d exp=%b got=%b", i, exp, gray); $finish; end
    end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c1_edge_det",
        "tier": "Cap1-Seq",
        "top": "rising_edge_det",
        "prompt": (
            "Viết module rising_edge_det phát hiện cạnh lên đồng bộ tại posedge clk. "
            "Ngõ vào: clk, rst, din (1 bit). Ngõ ra: output reg pulse (1 bit). "
            "Reset đồng bộ rst=1 đặt pulse=0 và trạng thái trước prev=0. "
            "Khi rst=0 tại mỗi cạnh lên clk: pulse <= din & ~prev; prev <= din."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg clk=0, rst=1, din=0; wire pulse; reg prev=0, exp=0; integer i;
  reg [15:0] pat = 16'b0110_0010_1011_0100;
  rising_edge_det dut(.clk(clk),.rst(rst),.din(din),.pulse(pulse));
  always #5 clk = ~clk;
  initial begin
    @(posedge clk); #1; if (pulse !== 1'b0) begin $display("SPEC2RTL_FAIL rst got=%b", pulse); $finish; end
    rst=0;
    for (i=0; i<16; i=i+1) begin
      @(negedge clk); din = pat[i];
      exp = din & ~prev; prev = din;
      @(posedge clk); #1;
      if (pulse !== exp) begin $display("SPEC2RTL_FAIL cyc=%0d din=%b exp=%b got=%b", i, din, exp, pulse); $finish; end
    end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c2_seq_1011",
        "tier": "Cap2-FSM",
        "top": "seq_detect_1011",
        "prompt": (
            "Viết module FSM Moore seq_detect_1011 phát hiện chuỗi bit '1011' có chồng lấp (overlapping) tại cạnh lên clk, "
            "reset đồng bộ rst=1 đưa về trạng thái ban đầu S0. Ngõ vào: clk, rst, din (1 bit). Ngõ ra: output detected (1 bit). "
            "detected=1 đúng tại trạng thái S4 (khi đã nhận đủ 4 bit gần nhất là 1,0,1,1 theo thứ tự thời gian)."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg clk=0, rst=1, din=0; wire detected; reg [3:0] hist=4'b0; integer i;
  reg [19:0] stream = 20'b1011_0110_1011_1011_0101;
  seq_detect_1011 dut(.clk(clk),.rst(rst),.din(din),.detected(detected));
  always #5 clk = ~clk;
  initial begin
    @(posedge clk); #1; if (detected !== 1'b0) begin $display("SPEC2RTL_FAIL rst got=%b", detected); $finish; end
    rst=0;
    for (i=19; i>=0; i=i-1) begin
      @(negedge clk); din = stream[i];
      hist = {hist[2:0], din};
      @(posedge clk); #1;
      if (detected !== (hist == 4'b1011)) begin
        $display("SPEC2RTL_FAIL i=%0d hist=%b exp=%b got=%b", i, hist, (hist==4'b1011), detected); $finish;
      end
    end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c2_pwm_4bit",
        "tier": "Cap2-Timing",
        "top": "pwm_4bit",
        "prompt": (
            "Viết module pwm_4bit tạo xung PWM chu kỳ 16 xung nhịp tại cạnh lên clk, reset đồng bộ rst=1 đưa bộ đếm cnt=0. "
            "Ngõ vào: clk, rst (1 bit), duty 4 bit (input [3:0] duty). Ngõ ra: output pwm_out (1 bit). "
            "Mỗi cạnh lên clk khi rst=0 bộ đếm cnt 4 bit tăng thêm 1 (0..15). Ngõ ra tổ hợp assign pwm_out = (cnt < duty)."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg clk=0, rst=1; reg [3:0] duty=4'd5; wire pwm_out; reg [3:0] cnt=0; integer i;
  pwm_4bit dut(.clk(clk),.rst(rst),.duty(duty),.pwm_out(pwm_out));
  always #5 clk = ~clk;
  initial begin
    @(posedge clk); #1; cnt=0;
    if (pwm_out !== (cnt < duty)) begin $display("SPEC2RTL_FAIL rst got=%b", pwm_out); $finish; end
    rst=0;
    for (i=0; i<32; i=i+1) begin
      @(negedge clk); if (i==16) duty=4'd11;
      @(posedge clk); #1; cnt = cnt + 4'd1;
      if (pwm_out !== (cnt < duty)) begin $display("SPEC2RTL_FAIL cnt=%0d duty=%0d exp=%b got=%b", cnt, duty, (cnt<duty), pwm_out); $finish; end
    end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c2_alu_8bit",
        "tier": "Cap2-Arith",
        "top": "alu_8bit",
        "prompt": (
            "Viết module tổ hợp alu_8bit. Ngõ vào: a, b không dấu 8 bit (input [7:0] a, b), op 3 bit (input [2:0] op). "
            "Ngõ ra: output reg [7:0] y, output zero (bằng 1 khi y==0). "
            "Bảng phép toán theo op: 000: a+b; 001: a-b; 010: a&b; 011: a|b; 100: a^b; 101: ~a; 110: a<<1; 111: a>>1."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg [7:0] a, b; reg [2:0] op; wire [7:0] y; wire zero; reg [7:0] exp; integer i, o;
  alu_8bit dut(.a(a),.b(b),.op(op),.y(y),.zero(zero));
  initial begin
    for (o=0; o<8; o=o+1) begin
      for (i=0; i<5; i=i+1) begin
        a = (i==0)?8'd0 : (i*43+17)&255;
        b = (i==0)?8'd0 : (i*29+9)&255;
        op = o[2:0]; #5;
        case(op)
          3'd0: exp=a+b; 3'd1: exp=a-b; 3'd2: exp=a&b; 3'd3: exp=a|b;
          3'd4: exp=a^b; 3'd5: exp=~a;  3'd6: exp=a<<1; 3'd7: exp=a>>1;
        endcase
        if (y !== exp || zero !== (exp==0)) begin
          $display("SPEC2RTL_FAIL op=%0d a=%h b=%h exp=%h got=%h z=%b", op, a, b, exp, y, zero); $finish;
        end
      end
    end
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c3_shift_add_mul4",
        "tier": "Cap3-MultiCyc",
        "top": "nhan_cong_dich_phai_4bit",
        "prompt": (
            "Viết module tuần tự nhan_cong_dich_phai_4bit thực hiện phép nhân cộng-dịch phải cho hai số nguyên không dấu 4 bit tại posedge clk, reset đồng bộ rst=1. "
            "Cổng: input clk, rst, start; input [3:0] a, b; output reg [7:0] product; output reg done. "
            "Hoạt động chuẩn có thanh ghi busy (IDLE khi busy=0): "
            "1) Khi rst=1: busy<=0, cnt<=0, acc<=0, m_reg<=0, product<=0, done<=0. "
            "2) Khi busy=0: done<=0; nếu start=1 nạp m_reg<=a, acc<={4'd0, b}, cnt<=0, busy<=1. "
            "3) Khi busy=1 (lặp đúng 4 chu kỳ cnt=0,1,2,3): tính sum = acc[0] ? ({1'b0, acc[7:4]} + {1'b0, m_reg}) : {1'b0, acc[7:4]}; "
            "dịch phải 1 bit next_acc = {sum, acc[3:1]} (8 bit); cập nhật acc <= next_acc; "
            "nếu cnt==2'd3 thì busy<=0, product<=next_acc, done<=1; ngược lại cnt<=cnt+1."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg clk=0, rst=1, start=0; reg [3:0] a=0, b=0;
  wire [7:0] product; wire done;
  nhan_cong_dich_phai_4bit dut(.clk(clk),.rst(rst),.start(start),.a(a),.b(b),.product(product),.done(done));
  always #5 clk = ~clk;
  task check_mul(input [3:0] va, input [3:0] vb);
    integer k, seen; reg [7:0] exp;
    begin
      exp = va * vb;
      @(negedge clk); a=va; b=vb; start=1;
      @(posedge clk); #1;
      @(negedge clk); start=0; a=4'd0; b=4'd0;
      seen = 0;
      for (k=1; k<=6; k=k+1) begin
        @(posedge clk); #1;
        if (done === 1'b1) begin
          seen = seen + 1;
          if (product !== exp) begin
            $display("SPEC2RTL_FAIL mul %0d*%0d cyc=%0d exp=%0d got=%0d", va, vb, k, exp, product); $finish;
          end
        end
      end
      if (seen !== 1) begin
        $display("SPEC2RTL_FAIL mul %0d*%0d done_pulses=%0d (expected exactly 1 pulse, must stay IDLE)", va, vb, seen); $finish;
      end
    end
  endtask
  initial begin
    @(posedge clk); #1; if (done !== 1'b0 || product !== 8'd0) begin $display("SPEC2RTL_FAIL rst"); $finish; end
    rst=0;
    check_mul(4'd0, 4'd9);
    check_mul(4'd1, 4'd1);
    check_mul(4'd5, 4'd3);
    check_mul(4'd7, 4'd6);
    check_mul(4'd15, 4'd15);
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
    {
        "id": "c3_uart_tx_8n1",
        "tier": "Cap3-Protocol",
        "top": "uart_tx_8n1",
        "prompt": (
            "Viết module uart_tx_8n1 phát khung UART 8-N-1 tốc độ 1 bit/chu kỳ tại cạnh lên clk, reset đồng bộ rst=1. "
            "Cổng: input clk, rst, tx_start; input [7:0] tx_data; output reg tx_serial; output reg tx_busy. "
            "Khi rst=1: tx_serial<=1 (mức rảnh), tx_busy<=0. "
            "Khi tx_busy=0 và tx_start=1: nạp khung 10 bit {1'b1, tx_data, 1'b0} (start=0 LSB trước, 8 bit data LSB->MSB, stop=1), "
            "bật tx_busy<=1, và phát lần lượt 10 bit đó ra tx_serial trong 10 chu kỳ kế tiếp; sau bit stop quay về tx_busy<=0, tx_serial<=1."
        ),
        "tb": r"""`timescale 1ns/1ps
module tb;
  reg clk=0, rst=1, tx_start=0; reg [7:0] tx_data=8'h00;
  wire tx_serial, tx_busy;
  uart_tx_8n1 dut(.clk(clk),.rst(rst),.tx_start(tx_start),.tx_data(tx_data),.tx_serial(tx_serial),.tx_busy(tx_busy));
  always #5 clk = ~clk;
  task check_byte(input [7:0] d);
    integer k, started; reg [9:0] rx;
    begin
      @(negedge clk); tx_data=d; tx_start=1;
      @(posedge clk); #1;
      @(negedge clk); tx_start=0;
      started = 0; rx = 10'h3FF;
      // Cho start bit (0) trong toi da 3 chu ky, roi doc du 10 bit khung 8-N-1
      for (k=0; k<15; k=k+1) begin
        if (!started && tx_serial === 1'b0) begin
          started = 1; rx[0] = tx_serial;
        end else if (started && started < 10) begin
          rx[started] = tx_serial;
          started = started + 1;
        end
        @(posedge clk); #1;
      end
      if (started !== 10 || rx !== {1'b1, d, 1'b0}) begin
        $display("SPEC2RTL_FAIL byte=%h rx=%b exp=%b started=%0d", d, rx, {1'b1, d, 1'b0}, started); $finish;
      end
    end
  endtask
  initial begin
    @(posedge clk); #1; if (tx_serial !== 1'b1 || tx_busy !== 1'b0) begin $display("SPEC2RTL_FAIL rst"); $finish; end
    rst=0;
    check_byte(8'hA5);
    check_byte(8'h3C);
    $display("SPEC2RTL_PASS"); $finish;
  end
endmodule""",
    },
]


def run_tb(rtl: str, tb: str, timeout: int = 8) -> tuple[bool, bool, bool, str]:
    """Tra ve (compile_ok, lint_ok, sim_pass, log)."""
    iv, vvp = find_eda_bins()
    if not iv or not vvp:
        return False, False, False, "iverilog/vvp missing"
    lint_ok, lint_issues = lint_rtl(rtl)
    with tempfile.TemporaryDirectory(prefix="bench10_") as td:
        tdir = Path(td)
        (tdir / "dut.v").write_text(rtl, encoding="utf-8")
        (tdir / "tb.v").write_text(tb, encoding="utf-8")
        out_vvp = tdir / "sim.vvp"
        cp = subprocess.run(
            [iv, "-g2005", "-Wall", "-o", str(out_vvp), str(tdir / "dut.v"), str(tdir / "tb.v")],
            capture_output=True, text=True, timeout=timeout,
        )
        if cp.returncode != 0:
            return False, lint_ok, False, "iverilog: " + (cp.stderr or cp.stdout).strip()[:400]
        try:
            rp = subprocess.run([vvp, str(out_vvp)], capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return True, lint_ok, False, "vvp simulation timeout"
        out = (rp.stdout or "") + "\n" + (rp.stderr or "")
        sim_pass = ("SPEC2RTL_PASS" in out) and ("SPEC2RTL_FAIL" not in out) and lint_ok
        if not lint_ok:
            return True, False, False, "lint: " + "; ".join(lint_issues[:2])
        if not sim_pass:
            err_lines = [ln for ln in out.splitlines() if "SPEC2RTL_FAIL" in ln or "error" in ln.lower()]
            return True, lint_ok, False, (err_lines[0] if err_lines else out.strip()[:300])
        return True, True, True, "SPEC2RTL_PASS"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=str, default="Qwen/Qwen2.5-Coder-14B-Instruct")
    ap.add_argument("--rtl-adapter", type=str, default="")
    ap.add_argument("--repair-adapter", type=str, default="")
    ap.add_argument("--precision", choices=["bf16", "nf4"], default="bf16")
    ap.add_argument("--max-repairs", type=int, default=2)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    t_load0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model_kwargs = {"dtype": torch.bfloat16, "device_map": "auto", "trust_remote_code": True}
    if args.precision == "nf4":
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True,
        )
    model = AutoModelForCausalLM.from_pretrained(args.model, **model_kwargs)
    has_rtl = bool(args.rtl_adapter and Path(args.rtl_adapter).exists())
    has_rep = bool(args.repair_adapter and Path(args.repair_adapter).exists())
    if has_rtl:
        model = PeftModel.from_pretrained(model, args.rtl_adapter, adapter_name="rtl")
    if has_rep:
        if has_rtl:
            model.load_adapter(args.repair_adapter, adapter_name="repair")
        else:
            model = PeftModel.from_pretrained(model, args.repair_adapter, adapter_name="repair")
    model.eval()
    load_sec = round(time.perf_counter() - t_load0, 2)
    vram_gb = round(torch.cuda.memory_allocated() / 1e9, 2) if torch.cuda.is_available() else 0.0
    print(f"[LOADED] {args.model} ({args.precision}) in {load_sec}s | VRAM={vram_gb}GB | rtl={has_rtl} | repair={has_rep}\n", flush=True)

    def gen(system_msg: str, user_msg: str, adapter: str, temp: float) -> tuple[str, int, float, float]:
        if adapter == "repair" and has_rep:
            model.set_adapter("repair")
        elif has_rtl:
            model.set_adapter("rtl")
        msgs = [{"role": "system", "content": system_msg}, {"role": "user", "content": user_msg}]
        chat = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inp = tokenizer(chat, return_tensors="pt").to(model.device)
        t0 = time.perf_counter()
        with torch.no_grad():
            out_ids = model.generate(
                **inp,
                max_new_tokens=900,
                do_sample=(temp > 0),
                temperature=temp if temp > 0 else None,
                top_p=0.92 if temp > 0 else None,
                pad_token_id=tokenizer.pad_token_id,
            )
        dt = max(1e-4, time.perf_counter() - t0)
        new_ids = out_ids[0][inp["input_ids"].shape[1] :]
        ntok = int(len(new_ids))
        txt = tokenizer.decode(new_ids, skip_special_tokens=True).strip()
        return txt, ntok, dt, ntok / dt

    records = []
    pass1 = 0
    pass_final = 0
    total_toks = 0
    total_gen_s = 0.0

    print("| Circuit | Tier | Pass@1 | Pass@3 | Attempts | Tokens | Gen(s) | Speed(tok/s) | Note |")
    print("| :--- | :--- | :---: | :---: | :---: | ---: | ---: | ---: | :--- |")

    for item in SUITE:
        raw, ntok, dt, tps = gen(SYSTEM_RTL, item["prompt"], "rtl", temp=0.0)
        rtl, _ = extract_verilog(raw)
        c_ok, l_ok, s_ok, log = run_tb(rtl, item["tb"])
        item_toks = ntok
        item_dt = dt
        attempts = 1
        p1 = s_ok

        # Vong sua loi dong (dung kb3_lora_repair neu co)
        for rep_i in range(1, args.max_repairs + 1):
            if s_ok:
                break
            attempts += 1
            rep_prompt = (
                f"Specification:\n{item['prompt']}\n\n"
                f"Buggy RTL:\n{rtl}\n\n"
                f"EDA Simulation / Lint Error:\n{log}\n\n"
                f"Fix all bugs and return ONLY the corrected IEEE 1364-2001 Verilog module."
            )
            raw2, ntok2, dt2, _ = gen(SYSTEM_REPAIR, rep_prompt, "repair" if has_rep else "rtl", temp=0.25 * rep_i)
            rtl, _ = extract_verilog(raw2)
            c_ok, l_ok, s_ok, log = run_tb(rtl, item["tb"])
            item_toks += ntok2
            item_dt += dt2

        pass1 += int(p1)
        pass_final += int(s_ok)
        total_toks += item_toks
        total_gen_s += item_dt
        avg_tps = item_toks / max(1e-4, item_dt)
        note = "PASS" if s_ok else log[:60]
        print(
            f"| {item['id']} | {item['tier']} | {'PASS' if p1 else 'FAIL'} | {'PASS' if s_ok else 'FAIL'} | "
            f"{attempts} | {item_toks} | {item_dt:.2f} | {avg_tps:.1f} | {note} |",
            flush=True,
        )
        records.append({
            "id": item["id"], "tier": item["tier"], "pass_at_1": p1, "pass_at_3": s_ok,
            "attempts": attempts, "tokens": item_toks, "gen_sec": round(item_dt, 2),
            "tok_per_sec": round(avg_tps, 2), "last_log": log, "final_rtl": rtl,
        })

    summary = {
        "model": args.model,
        "precision": args.precision,
        "rtl_adapter": args.rtl_adapter,
        "repair_adapter": args.repair_adapter,
        "load_sec": load_sec,
        "vram_gb": vram_gb,
        "total_circuits": len(SUITE),
        "pass_at_1": f"{pass1}/{len(SUITE)} ({100.0 * pass1 / len(SUITE):.1f}%)",
        "pass_at_3": f"{pass_final}/{len(SUITE)} ({100.0 * pass_final / len(SUITE):.1f}%)",
        "avg_sec_per_circuit": round(total_gen_s / len(SUITE), 2),
        "avg_decode_tok_per_sec": round(total_toks / max(1e-4, total_gen_s), 2),
        "records": records,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== SUMMARY: Pass@1={summary['pass_at_1']} | Pass@3={summary['pass_at_3']} | "
          f"AvgTime={summary['avg_sec_per_circuit']}s/circuit | Speed={summary['avg_decode_tok_per_sec']} tok/s ===")


if __name__ == "__main__":
    main()
