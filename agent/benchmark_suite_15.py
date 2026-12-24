#!/usr/bin/env python3
"""15-circuit standardized Spec-to-RTL & Quartus II PPA Benchmark Suite (Tiers 1 -> 3).

Usage:
  # Verify all 15 Deterministic Oracles against Golden RTL with iverilog + real Quartus II Cyclone II PPA
  python agent/benchmark_suite_15.py --mode oracle-golden

  # Benchmark any live backend (cloud_api, remote_vllm, local_gguf) on the same 15 circuits
  python agent/benchmark_suite_15.py --mode live --backend remote_vllm --remote-url http://127.0.0.1:18080
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CAMUNDA_DIR = ROOT / "camunda_web"
for _p in (str(ROOT), str(HERE), str(CAMUNDA_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import design_contract as dc
import model_flow as mf
from synthesis_profiler import SynthesisProfiler
import diagram_gen

QUARTUS_DEVICE = "EP2C35F672C6"
QUARTUS_FAMILY = "Cyclone II"

CIRCUITS_15: List[Dict[str, Any]] = [
    # === TIER 1: Combinational & Basic Sequential (5) ===
    {
        "tier": "Tier1-Comb",
        "top": "bcd_to_excess3",
        "prompt": "Thiết kế mạch tổ hợp chuyển đổi mã bcd_to_excess3 nhận đầu vào 4-bit bcd [3:0] và xuất excess3 [3:0] = bcd + 3 với mã BCD 0..9 (10..15 xuất 0).",
        "contract": {
            "top": "bcd_to_excess3",
            "behavior": "excess3 = (bcd <= 9) ? (bcd + 3) : 0",
            "inputs": {"bcd": 4},
            "outputs": {"excess3": 4},
            "clock": None,
            "synchronous_reset": None,
            "asynchronous_reset": None,
            "cases": [
                {"in": {"bcd": i}, "out": {"excess3": (i + 3) if i <= 9 else 0}}
                for i in range(16)
            ],
        },
        "golden_rtl": """module bcd_to_excess3(input wire [3:0] bcd, output wire [3:0] excess3);
    assign excess3 = (bcd <= 4'd9) ? (bcd + 4'd3) : 4'd0;
endmodule
""",
    },
    {
        "tier": "Tier1-Comb",
        "top": "popcount_8bit",
        "prompt": "Thiết kế mạch tổ hợp popcount_8bit đếm số bit 1 trong ngõ vào 8-bit d_in [7:0], xuất ra count [3:0].",
        "contract": {
            "top": "popcount_8bit",
            "behavior": "Đếm số bit 1 trong d_in[7:0]",
            "inputs": {"d_in": 8},
            "outputs": {"count": 4},
            "clock": None,
            "synchronous_reset": None,
            "asynchronous_reset": None,
            "cases": [
                {"in": {"d_in": v}, "out": {"count": bin(v).count("1")}}
                for v in (0x00, 0x01, 0x03, 0x0F, 0x55, 0xAA, 0x7F, 0xFF)
            ],
        },
        "golden_rtl": """module popcount_8bit(input wire [7:0] d_in, output reg [3:0] count);
    integer i;
    always @(*) begin
        count = 4'd0;
        for (i = 0; i < 8; i = i + 1)
            count = count + {3'd0, d_in[i]};
    end
endmodule
""",
    },
    {
        "tier": "Tier1-Seq",
        "top": "dem_len_xuong_4bit",
        "prompt": "Thiết kế module dem_len_xuong_4bit tại cạnh lên clk 50 MHz, reset đồng bộ rst=1 đưa q 4 bit về 0, en=0 giữ nguyên, en=1 đếm tăng khi up=1 và giảm khi up=0.",
        "contract": {
            "top": "dem_len_xuong_4bit",
            "behavior": "Up/Down 4-bit counter",
            "inputs": {"clk": 1, "rst": 1, "en": 1, "up": 1},
            "outputs": {"q": 4},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module dem_len_xuong_4bit(input wire clk, input wire rst, input wire en, input wire up, output reg [3:0] q);
    always @(posedge clk) begin
        if (rst) q <= 4'd0;
        else if (en) q <= up ? (q + 4'd1) : (q - 4'd1);
    end
endmodule
""",
    },
    {
        "tier": "Tier1-Seq",
        "top": "gray_counter_4bit",
        "prompt": "Thiết kế bộ đếm Gray 4-bit (gray_counter_4bit) tại cạnh lên clk, reset đồng bộ rst=1 đưa q về 0, en=1 tăng theo mã Gray.",
        "contract": {
            "top": "gray_counter_4bit",
            "behavior": "4-bit Gray counter",
            "inputs": {"clk": 1, "rst": 1, "en": 1},
            "outputs": {"q": 4},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module gray_counter_4bit(input wire clk, input wire rst, input wire en, output reg [3:0] q);
    reg [3:0] cnt;
    reg [3:0] next_cnt;
    always @(posedge clk) begin
        if (rst) begin
            cnt <= 4'd0;
            q <= 4'd0;
        end else if (en) begin
            next_cnt = cnt + 4'd1;
            cnt <= next_cnt;
            q <= next_cnt ^ (next_cnt >> 1);
        end
    end
endmodule
""",
    },
    {
        "tier": "Tier1-Seq",
        "top": "pulse_detector",
        "prompt": "Thiết kế mạch phát hiện cạnh lên (pulse_detector) đồng bộ tại cạnh lên clk, reset đồng bộ rst=1 đưa pulse_out về 0. Đầu vào: clk, rst, din; đầu ra: pulse_out.",
        "contract": {
            "top": "pulse_detector",
            "behavior": "Rising-edge pulse detector",
            "inputs": {"clk": 1, "rst": 1, "din": 1},
            "outputs": {"pulse_out": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module pulse_detector(input wire clk, input wire rst, input wire din, output reg pulse_out);
    reg prev_d;
    always @(posedge clk) begin
        if (rst) begin
            prev_d <= 1'b0;
            pulse_out <= 1'b0;
        end else begin
            prev_d <= din;
            pulse_out <= din & (~prev_d);
        end
    end
endmodule
""",
    },
    # === TIER 2: ALU & FSM Control (5) ===
    {
        "tier": "Tier2-Arith",
        "top": "alu_4bit",
        "prompt": "Thiết kế module alu_4bit tại cạnh lên clk, reset đồng bộ rst=1 đưa alu_out 4-bit về 0. Đầu vào: clk, rst, [3:0] a, b, [2:0] opcode. Đầu ra: [3:0] alu_out, output wire zero (assign zero = (alu_out == 4'd0)). Opcode: 3'b000: a+b, 3'b001: a-b, 3'b010: a&b, 3'b011: a|b, 3'b100: a^b, 3'b101: ~a, 3'b110: a<<1, 3'b111: (a==b).",
        "contract": {
            "top": "alu_4bit",
            "behavior": "8-op synchronous ALU 4-bit",
            "inputs": {"clk": 1, "rst": 1, "a": 4, "b": 4, "opcode": 3},
            "outputs": {"alu_out": 4, "zero": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module alu_4bit(
    input wire clk, input wire rst,
    input wire [3:0] a, input wire [3:0] b, input wire [2:0] opcode,
    output reg [3:0] alu_out, output wire zero
);
    assign zero = (alu_out == 4'd0);
    always @(posedge clk) begin
        if (rst) alu_out <= 4'd0;
        else case (opcode)
            3'b000: alu_out <= a + b;
            3'b001: alu_out <= a - b;
            3'b010: alu_out <= a & b;
            3'b011: alu_out <= a | b;
            3'b100: alu_out <= a ^ b;
            3'b101: alu_out <= ~a;
            3'b110: alu_out <= a << 1;
            3'b111: alu_out <= (a == b) ? 4'd1 : 4'd0;
            default: alu_out <= 4'd0;
        endcase
    end
endmodule
""",
    },
    {
        "tier": "Tier2-FSM",
        "is_fsm": True,
        "top": "sequence_detector_1011",
        "prompt": "Thiết kế mạch phát hiện chuỗi bit nối tiếp 1011 (sequence_detector_1011) dùng FSM Moore chồng lấp, reset đồng bộ rst=1.",
        "contract": {
            "top": "sequence_detector_1011",
            "behavior": "Moore FSM sequence detector 1011 overlapping",
            "inputs": {"clk": 1, "rst": 1, "din": 1},
            "outputs": {"detected": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module sequence_detector_1011(input wire clk, input wire rst, input wire din, output wire detected);
    localparam [2:0] S0 = 3'd0, S1 = 3'd1, S2 = 3'd2, S3 = 3'd3, S4 = 3'd4;
    reg [2:0] state;
    assign detected = (state == S4);
    always @(posedge clk) begin
        if (rst) state <= S0;
        else case (state)
            S0: state <= din ? S1 : S0;
            S1: state <= din ? S1 : S2;
            S2: state <= din ? S3 : S0;
            S3: state <= din ? S4 : S2;
            S4: state <= din ? S1 : S2;
            default: state <= S0;
        endcase
    end
endmodule
""",
    },
    {
        "tier": "Tier2-FSM",
        "is_fsm": True,
        "top": "vending_machine",
        "prompt": "Thiết kế máy bán nước tự động (module vending_machine) dùng FSM 3 trạng thái case(state): S0 (0k), S5 (5k), S10 (10k); giá 15k (coin: 2'b00=0, 2'b01=5k, 2'b10=10k). Reset đồng bộ rst=1.",
        "contract": {
            "top": "vending_machine",
            "behavior": "Vending machine 15k FSM",
            "inputs": {"clk": 1, "rst": 1, "coin": 2},
            "outputs": {"dispense": 1, "change": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module vending_machine(
    input wire clk, input wire rst, input wire [1:0] coin,
    output reg dispense, output reg change
);
    localparam [1:0] S0 = 2'd0, S5 = 2'd1, S10 = 2'd2;
    reg [1:0] state;
    always @(posedge clk) begin
        if (rst) begin
            state <= S0; dispense <= 1'b0; change <= 1'b0;
        end else begin
            dispense <= 1'b0; change <= 1'b0;
            case (state)
                S0: case (coin) 2'b01: state <= S5; 2'b10: state <= S10; default: state <= S0; endcase
                S5: case (coin) 2'b01: state <= S10; 2'b10: begin state <= S0; dispense <= 1'b1; end default: state <= S5; endcase
                S10: case (coin)
                    2'b01: begin state <= S0; dispense <= 1'b1; end
                    2'b10: begin state <= S0; dispense <= 1'b1; change <= 1'b1; end
                    default: state <= S10;
                endcase
                default: state <= S0;
            endcase
        end
    end
endmodule
""",
    },
    {
        "tier": "Tier2-FSM",
        "is_fsm": True,
        "top": "traffic_light",
        "prompt": "Thiết kế bộ điều khiển đèn giao thông 1 chiều (module traffic_light) dùng FSM case(state), reset đồng bộ rst=1 về trạng thái ĐỎ. Chu trình: 3 chu kỳ XANH -> 1 chu kỳ VÀNG -> 2 chu kỳ ĐỎ.",
        "contract": {
            "top": "traffic_light",
            "behavior": "Traffic light FSM",
            "inputs": {"clk": 1, "rst": 1},
            "outputs": {"red": 1, "yellow": 1, "green": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module traffic_light(input wire clk, input wire rst, output wire red, output wire yellow, output wire green);
    localparam [1:0] S_XANH = 2'd0, S_VANG = 2'd1, S_DO = 2'd2;
    reg [1:0] state;
    reg [1:0] cnt;
    assign green = (state == S_XANH);
    assign yellow = (state == S_VANG);
    assign red = (state == S_DO);
    always @(posedge clk) begin
        if (rst) begin
            state <= S_DO;
            cnt <= 2'd0;
        end else case (state)
            S_DO: if (cnt == 2'd1) begin state <= S_XANH; cnt <= 2'd0; end else cnt <= cnt + 2'd1;
            S_XANH: if (cnt == 2'd2) begin state <= S_VANG; cnt <= 2'd0; end else cnt <= cnt + 2'd1;
            S_VANG: begin state <= S_DO; cnt <= 2'd0; end
            default: begin state <= S_DO; cnt <= 2'd0; end
        endcase
    end
endmodule
""",
    },
    {
        "tier": "Tier2-FSM",
        "is_fsm": True,
        "top": "khoa_cua_4bit",
        "prompt": "Thiết kế mạch khóa cửa mật khẩu 4-bit (khoa_cua_4bit) dùng FSM case(state), clk, reset đồng bộ rst=1 đưa unlock=0, enter, key_in[3:0]. Mật khẩu đúng là chuỗi 3 -> 7 -> 2 -> 9.",
        "contract": {
            "top": "khoa_cua_4bit",
            "behavior": "4-digit password door lock FSM",
            "inputs": {"clk": 1, "rst": 1, "enter": 1, "key_in": 4},
            "outputs": {"unlock": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module khoa_cua_4bit(input wire clk, input wire rst, input wire enter, input wire [3:0] key_in, output reg unlock);
    localparam [2:0] S0 = 3'd0, S1 = 3'd1, S2 = 3'd2, S3 = 3'd3, S_OK = 3'd4;
    reg [2:0] state;
    always @(posedge clk) begin
        if (rst) begin
            state <= S0;
            unlock <= 1'b0;
        end else if (state == S_OK) begin
            state <= S_OK;
            unlock <= 1'b1;
        end else if (enter) begin
            case (state)
                S0: state <= (key_in == 4'd3) ? S1 : S0;
                S1: state <= (key_in == 4'd7) ? S2 : S0;
                S2: state <= (key_in == 4'd2) ? S3 : S0;
                S3: if (key_in == 4'd9) begin state <= S_OK; unlock <= 1'b1; end else state <= S0;
                default: state <= S0;
            endcase
        end
    end
endmodule
""",
    },
    # === TIER 3: Datapath, Memory & Protocols (5) ===
    {
        "tier": "Tier3-Periph",
        "top": "pwm_4bit",
        "prompt": "Thiết kế mạch PWM 4-bit (pwm_4bit) tại cạnh lên clk, reset đồng bộ rst=1 đưa bộ đếm và pwm_out về 0; xuất pwm_out=1 khi cnt < duty[3:0].",
        "contract": {
            "top": "pwm_4bit",
            "behavior": "4-bit PWM generator",
            "inputs": {"clk": 1, "rst": 1, "duty": 4},
            "outputs": {"pwm_out": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module pwm_4bit(input wire clk, input wire rst, input wire [3:0] duty, output reg pwm_out);
    reg [3:0] cnt;
    always @(posedge clk) begin
        if (rst) begin
            cnt <= 4'd0;
            pwm_out <= 1'b0;
        end else begin
            pwm_out <= (cnt < duty);
            cnt <= cnt + 4'd1;
        end
    end
endmodule
""",
    },
    {
        "tier": "Tier3-Datapath",
        "top": "shift_reg_universal",
        "prompt": "Thiết kế thanh ghi dịch đa năng 4-bit (shift_reg_universal) tại cạnh lên clk, reset đồng bộ rst=1. mode[1:0]: 00 giữ, 01 dịch phải sin_r, 10 dịch trái sin_l, 11 nạp song song data_in.",
        "contract": {
            "top": "shift_reg_universal",
            "behavior": "4-bit universal shift register",
            "inputs": {"clk": 1, "rst": 1, "mode": 2, "sin_r": 1, "sin_l": 1, "data_in": 4},
            "outputs": {"q": 4},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module shift_reg_universal(
    input wire clk, input wire rst, input wire [1:0] mode,
    input wire sin_r, input wire sin_l, input wire [3:0] data_in,
    output reg [3:0] q
);
    always @(posedge clk) begin
        if (rst) q <= 4'd0;
        else case (mode)
            2'b00: q <= q;
            2'b01: q <= {sin_r, q[3:1]};
            2'b10: q <= {q[2:0], sin_l};
            2'b11: q <= data_in;
            default: q <= q;
        endcase
    end
endmodule
""",
    },
    {
        "tier": "Tier3-Memory",
        "top": "single_port_ram",
        "prompt": "Thiết kế RAM đơn cổng đồng bộ 16 x 8-bit (single_port_ram) tại cạnh lên clk, reset đồng bộ rst=1 đưa dout về 0; we=1 ghi và xuất dout<=din, we=0 đọc dout<=mem[addr].",
        "contract": {
            "top": "single_port_ram",
            "behavior": "16x8 synchronous single-port RAM write-first",
            "inputs": {"clk": 1, "rst": 1, "we": 1, "addr": 4, "din": 8},
            "outputs": {"dout": 8},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module single_port_ram(
    input wire clk, input wire rst, input wire we,
    input wire [3:0] addr, input wire [7:0] din, output reg [7:0] dout
);
    reg [7:0] mem [0:15];
    always @(posedge clk) begin
        if (rst) dout <= 8'd0;
        else if (we) begin
            mem[addr] <= din;
            dout <= din;
        end else begin
            dout <= mem[addr];
        end
    end
endmodule
""",
    },
    {
        "tier": "Tier3-Memory",
        "top": "fifo_syn",
        "prompt": "Thiết kế bộ nhớ đệm FIFO đồng bộ fifo_syn độ sâu 8 (8 phần tử 8-bit) tại cạnh lên clk, reset đồng bộ rst=1 làm rỗng FIFO.",
        "contract": {
            "top": "fifo_syn",
            "behavior": "8x8 synchronous FIFO",
            "inputs": {"clk": 1, "rst": 1, "wr_en": 1, "rd_en": 1, "data_in": 8},
            "outputs": {"data_out": 8, "full": 1, "empty": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module fifo_syn(
    input wire clk, input wire rst, input wire wr_en, input wire rd_en,
    input wire [7:0] data_in, output reg [7:0] data_out,
    output wire full, output wire empty
);
    reg [7:0] mem [0:7];
    reg [2:0] wr_ptr, rd_ptr;
    reg [3:0] count;
    wire do_wr = wr_en && (!full || rd_en);
    wire do_rd = rd_en && !empty;
    assign full = (count == 4'd8);
    assign empty = (count == 4'd0);
    always @(posedge clk) begin
        if (rst) begin
            wr_ptr <= 3'd0; rd_ptr <= 3'd0; count <= 4'd0; data_out <= 8'd0;
        end else begin
            if (do_wr) begin mem[wr_ptr] <= data_in; wr_ptr <= wr_ptr + 3'd1; end
            if (do_rd) begin data_out <= mem[rd_ptr]; rd_ptr <= rd_ptr + 3'd1; end
            case ({do_wr, do_rd})
                2'b10: count <= count + 4'd1;
                2'b01: count <= count - 4'd1;
                default: count <= count;
            endcase
        end
    end
endmodule
""",
    },
    {
        "tier": "Tier3-Protocol",
        "is_fsm": True,
        "top": "uart_tx_8n1",
        "prompt": "Thiết kế bộ phát UART TX 8N1 (uart_tx_8n1) theo clk (1 clock/bit), reset đồng bộ rst=1 giữ tx=1, busy=0; khi start=1 truyền data_in[7:0] LSB trước.",
        "contract": {
            "top": "uart_tx_8n1",
            "behavior": "UART TX 8N1 1 clock/bit",
            "inputs": {"clk": 1, "rst": 1, "start": 1, "data_in": 8},
            "outputs": {"tx": 1, "busy": 1},
            "clock": {"name": "clk", "edge": "posedge", "mhz": 50},
            "synchronous_reset": "rst",
            "asynchronous_reset": None,
            "cases": [],
        },
        "golden_rtl": """module uart_tx_8n1(
    input wire clk, input wire rst, input wire start, input wire [7:0] data_in,
    output reg tx, output reg busy
);
    localparam [1:0] IDLE = 2'd0, START = 2'd1, DATA = 2'd2, STOP = 2'd3;
    reg [1:0] state;
    reg [2:0] bit_idx;
    reg [7:0] shift_reg;
    always @(posedge clk) begin
        if (rst) begin
            state <= IDLE; tx <= 1'b1; busy <= 1'b0; bit_idx <= 3'd0; shift_reg <= 8'd0;
        end else case (state)
            IDLE: begin
                tx <= 1'b1;
                if (start) begin shift_reg <= data_in; busy <= 1'b1; tx <= 1'b0; bit_idx <= 3'd0; state <= DATA; end
                else busy <= 1'b0;
            end
            DATA: begin
                tx <= shift_reg[bit_idx];
                busy <= 1'b1;
                if (bit_idx == 3'd7) state <= STOP;
                else bit_idx <= bit_idx + 3'd1;
            end
            STOP: begin tx <= 1'b1; busy <= 1'b1; state <= IDLE; end
            default: begin state <= IDLE; tx <= 1'b1; busy <= 1'b0; end
        endcase
    end
endmodule
""",
    },
]


def _find_quartus_bin(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    for base in (r"C:\altera\13.0sp1\quartus\bin64", r"D:\altera\13.0sp1\quartus\bin64"):
        cand = Path(base) / (name + ".exe")
        if cand.is_file():
            return str(cand)
    return None


def _run_quartus_ppa(top: str, rtl: str, is_seq: bool, workdir: Path) -> Dict[str, Any]:
    qmap = _find_quartus_bin("quartus_map")
    qfit = _find_quartus_bin("quartus_fit")
    qsta = _find_quartus_bin("quartus_sta")
    rtl_path = workdir / f"{top}.v"
    rtl_path.write_text(rtl, encoding="utf-8")
    if not (qmap and qfit and qsta):
        est = SynthesisProfiler.profile_module(str(workdir), top, str(rtl_path))
        return {
            "source": "static_estimation",
            "les": est.get("logic_elements"),
            "ffs": est.get("total_registers"),
            "pins": est.get("total_pins"),
            "fmax_mhz": None,
            "slack_ns": None,
        }

    qsf = workdir / f"{top}.qsf"
    sdc = workdir / f"{top}.sdc"
    (workdir / f"{top}.qpf").write_text(f"PROJECT_REVISION = \"{top}\"\n", encoding="utf-8")
    qsf_lines = [
        f"set_global_assignment -name FAMILY \"{QUARTUS_FAMILY}\"",
        f"set_global_assignment -name DEVICE {QUARTUS_DEVICE}",
        f"set_global_assignment -name TOP_LEVEL_ENTITY {top}",
        f"set_global_assignment -name VERILOG_FILE {top}.v",
    ]
    if is_seq:
        sdc.write_text("create_clock -name clk -period 20.000 [get_ports clk]\n", encoding="utf-8")
        qsf_lines.append(f"set_global_assignment -name SDC_FILE {top}.sdc")
    qsf.write_text("\n".join(qsf_lines) + "\n", encoding="utf-8")

    try:
        r1 = subprocess.run([qmap, top], cwd=str(workdir), capture_output=True, text=True, timeout=120)
        if r1.returncode != 0:
            return {"source": "quartus_map_failed", "les": None, "ffs": None, "pins": None, "fmax_mhz": None, "slack_ns": None}
        r2 = subprocess.run([qfit, top], cwd=str(workdir), capture_output=True, text=True, timeout=180)
        fit_rpt = workdir / f"{top}.fit.summary"
        les = ffs = pins = None
        if fit_rpt.is_file():
            txt = fit_rpt.read_text(encoding="utf-8", errors="replace")
            m_le = re.search(r"Total logic elements\s*:\s*([\d,]+)", txt)
            m_ff = re.search(r"Total registers\s*:\s*([\d,]+)", txt)
            m_pn = re.search(r"Total pins\s*:\s*([\d,]+)", txt)
            if m_le:
                les = int(m_le.group(1).replace(",", ""))
            if m_ff:
                ffs = int(m_ff.group(1).replace(",", ""))
            if m_pn:
                pins = int(m_pn.group(1).replace(",", ""))
        fmax = slack = None
        if is_seq and r2.returncode == 0:
            subprocess.run([qsta, top], cwd=str(workdir), capture_output=True, text=True, timeout=120)
            sta_rpt = workdir / f"{top}.sta.rpt"
            if sta_rpt.is_file():
                stxt = sta_rpt.read_text(encoding="utf-8", errors="replace")
                m_fm = re.search(r";\s*([\d.]+)\s+MHz\s*;\s*[\d.]+\s+MHz\s*;\s*clk\s*;", stxt)
                if not m_fm:
                    m_fm = re.search(r"([\d.]+)\s+MHz\s*;\s*clk", stxt)
                if m_fm:
                    fmax = float(m_fm.group(1))
                m_sl = re.search(r";\s*clk\s*;\s*(-?[\d.]+)\s*;", stxt)
                if m_sl:
                    slack = float(m_sl.group(1))
        return {
            "source": "quartus_ii_13.0sp1",
            "les": les,
            "ffs": ffs,
            "pins": pins,
            "fmax_mhz": fmax,
            "slack_ns": slack,
        }
    except Exception as exc:
        return {"source": f"quartus_error:{type(exc).__name__}", "les": None, "ffs": None, "pins": None, "fmax_mhz": None, "slack_ns": None}


def run_oracle_golden(skip_quartus: bool = False) -> Tuple[List[Dict[str, Any]], str]:
    rows: List[Dict[str, Any]] = []
    for idx, item in enumerate(CIRCUITS_15, 1):
        t0 = time.perf_counter()
        plan = json.loads(json.dumps(item["contract"]))
        if plan.get("clock") is not None:
            reconciled = dc.reconcile_sequential_oracle(plan, item["prompt"])
        else:
            reconciled = True
        dc.validate_contract(plan)
        tb_code = dc.render_testbench(plan)
        fsm_ok = True
        if item.get("is_fsm"):
            mmd = diagram_gen.generate_mermaid_fsm(item["golden_rtl"])
            fsm_ok = mmd.startswith("stateDiagram-v2") and ("-->" in mmd)

        with tempfile.TemporaryDirectory() as td:
            wd = Path(td)
            (wd / "dut.v").write_text(item["golden_rtl"], encoding="utf-8")
            (wd / "tb.v").write_text(tb_code, encoding="ascii")
            sim_status, sim_log = mf.simulate(wd, "dut.v", "tb.v", f"tb_{item['top']}")
            if skip_quartus:
                ppa = {"source": "skipped", "les": None, "ffs": None, "pins": None, "fmax_mhz": None, "slack_ns": None}
            else:
                q_dir = wd / "quartus"
                q_dir.mkdir()
                ppa = _run_quartus_ppa(item["top"], item["golden_rtl"], plan.get("clock") is not None, q_dir)

        dt = round(time.perf_counter() - t0, 2)
        rows.append({
            "index": idx,
            "tier": item["tier"],
            "top": item["top"],
            "oracle_reconciled": reconciled,
            "sim_status": sim_status,
            "fsm_mermaid_ok": fsm_ok,
            "les": ppa["les"],
            "ffs": ppa["ffs"],
            "pins": ppa["pins"],
            "fmax_mhz": ppa["fmax_mhz"],
            "slack_ns": ppa["slack_ns"],
            "ppa_source": ppa["source"],
            "seconds": dt,
            "note": "" if sim_status == "passed" else sim_log.splitlines()[-1][:100],
        })
        print(
            f"[{idx:02d}/15] {item['top']:24s} | {item['tier']:14s} | sim={sim_status:6s} "
            f"| fsm={'OK' if fsm_ok else 'MISS'} | LE={ppa['les']} FF={ppa['ffs']} Fmax={ppa['fmax_mhz']} | {dt:.2f}s"
        )

    passed = sum(1 for r in rows if r["sim_status"] == "passed")
    fsm_total = sum(1 for item in CIRCUITS_15 if item.get("is_fsm"))
    fsm_pass = sum(1 for item, r in zip(CIRCUITS_15, rows) if item.get("is_fsm") and r["fsm_mermaid_ok"])

    md_lines = [
        "# Benchmark 15 Mạch Chuẩn (Cấp 1 → Cấp 3) — Oracle & Quartus II Cyclone II PPA",
        "",
        f"- **Thiết bị FPGA:** Altera {QUARTUS_FAMILY} `{QUARTUS_DEVICE}`",
        f"- **Tỷ lệ PASS mô phỏng (`iverilog` + `!==`):** **{passed}/15 ({passed * 100.0 / 15:.1f}%)**",
        f"- **Tỷ lệ trích xuất Sơ đồ FSM (Mermaid):** **{fsm_pass}/{fsm_total}**",
        "",
        "| # | Cấp độ | Module | Sim | FSM | LE | FF | Pins | Fmax (MHz) | Slack (ns) | Nguồn PPA | Giây |",
        "| :---: | :--- | :--- | :---: | :---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: |",
    ]
    for r in rows:
        fm = f"{r['fmax_mhz']:.2f}" if r["fmax_mhz"] is not None else "—"
        sl = f"{r['slack_ns']:+.3f}" if r["slack_ns"] is not None else "—"
        md_lines.append(
            f"| {r['index']} | {r['tier']} | `{r['top']}` | {r['sim_status']} | "
            f"{'OK' if r['fsm_mermaid_ok'] else 'MISS'} | {r['les'] if r['les'] is not None else '—'} | "
            f"{r['ffs'] if r['ffs'] is not None else '—'} | {r['pins'] if r['pins'] is not None else '—'} | "
            f"{fm} | {sl} | {r['ppa_source']} | {r['seconds']:.2f} |"
        )
    return rows, "\n".join(md_lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["oracle-golden", "live"], default="oracle-golden")
    ap.add_argument("--skip-quartus", action="store_true")
    ap.add_argument("--out-json", type=Path, default=ROOT / "reports" / "benchmark_15_ppa_report.json")
    ap.add_argument("--out-md", type=Path, default=ROOT / "reports" / "benchmark_15_ppa_report.md")
    ap.add_argument("--backend", type=str, default="auto")
    ap.add_argument("--remote-url", type=str, default="")
    args = ap.parse_args()

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "oracle-golden":
        rows, md = run_oracle_golden(skip_quartus=args.skip_quartus)
        args.out_json.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        args.out_md.write_text(md, encoding="utf-8")
        print(f"\nSaved JSON: {args.out_json}")
        print(f"Saved MD:   {args.out_md}")
        if any(r["sim_status"] != "passed" for r in rows):
            sys.exit(1)
    else:
        import worker
        label, gen_fn = worker.resolve_backend(backend_mode=args.backend, remote_url=args.remote_url)
        print(f"Running live 15-circuit benchmark on backend: {label}")
        rows = []
        for idx, item in enumerate(CIRCUITS_15, 1):
            t0 = time.perf_counter()
            res = worker.run_embedded_workflow(
                f"bench15-{idx:02d}-{int(t0)}",
                item["prompt"],
                backend_mode=args.backend,
                remote_url=args.remote_url,
            )
            dt = round(time.perf_counter() - t0, 2)
            rows.append({
                "index": idx,
                "tier": item["tier"],
                "top": item["top"],
                "passed": bool(res.get("passed")),
                "retries": res.get("retry_count", 0),
                "seconds": dt,
            })
            print(f"[{idx:02d}/15] {item['top']:24s} | passed={res.get('passed')} | retries={res.get('retry_count', 0)} | {dt:.2f}s")
        args.out_json.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Saved live JSON: {args.out_json}")


if __name__ == "__main__":
    main()
