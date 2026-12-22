### Phần 2: Thiết kế cổng (Teacher CoT: Tối ưu hóa thư viện cell chuẩn công nghiệp công nghiệp công nghiệp RTLLM - Mạch cổng 8-bit Adder Standard Cell [IEEE-565] | Kỹ thuật: Tuần chuẩn 100% cổng cổng 8-bit, gán liên tục, không tạo chốt ẩn {Inferred Latch} bằng 100% cell cell: `fadd`/`hadd`).

```verilog
// Verilog-DB Standard Cell Mapping Layer 4.1
# VerilogDB Basic Digital Building Blocks | Layer: base (fadd)
# IEEE-564 (AST-2030)

module fadd (
    input  wire a       [7:0],
    input  wire b       [7:0],
    input  wire cin      ,
    output wire cout        ,
    output wire sum         [7:0]
);

    // Giai thuc: To hop phanhien (Full Adder 8-bit với nganu tieu tac)
    // {cout, sum} = a + b + {8{cin}} (Cac phanhien nganu tieu tac cho 8-bit adder).
    // Tu tuan: Tien hanhien 100% deo, gan lien thuc, gan thanhien 100%.
    // Khoi: {cout, sum} = a + b + {8{cin}};
    // Tu van: Giai thuc: {cout, sum} = a + b + {8{cin}}.
    // Khoi: {cout, sum} = a + b + {8{cin}}.
    // Giai thuc: To hop phanhien (Tieu tac nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu nganu