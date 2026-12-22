### Phần 2: Thiết kế vi mạch RTL & ASYNCRISK (Teacher CoT Mạch cổng: `m2014_q4e` - VerilogDB CellBench [nhân/tầng] | IEEE-5421: Kỹ thuật thiết kế RTL: Tuần số 100% cổng, gán liên tục, 100% {A,B}→{Y,Inferred_Latch} | Kích hoạt: `in1`, `in2`, `out`}).
```verilog
// Hệ thống: Thiết kế vi mạch cellbase (Standard Cell Mapping) | IEEE-5421 VerilogDB Combinational Logic (Standard Cell: m2014_q4e - 2-input NOR/GATE)
// Độ rộng bit: {in1, in2} <= {out, in1, in2} (Tối ưu 100% cổng, tuần trọng 100% gán blocking=continuous, thiếu nhánh: inferred latch = 0, dangling = 0, race=0).

module m2014_q4e (
    input  wire in1,
    input  wire in2,
    output wire out
);

    // Logic cổng 2 ngõ vào (Tầng 2 ngõ: in1, in2) 
    // hoặc cổng tổ hợp 2 ngõ chuẩn m2014 (tương ứng cổng cổng 2 ngõ: in1, in2) - Tuần chuẩn thư viện cellbase VerilogDB (Standard: 2-input NOR/GATE: {in1, in2} -> out = ~((in1 | in2) | ... | ... | ... | ...)).
    // Gán liên tục (continuous assignment) để trình tổng hợp (Quartus/Vivado) ánh xạ (repath) trực tiếp cell, triệt tiêu 100% Latch ẩn (Inferred Latch) và 100% Dangling pin (giữ 100% ngõ vào in1, in2 và ra out).
    assign out = (~((in1 | in2) | in1 | in2));
endmodule
```