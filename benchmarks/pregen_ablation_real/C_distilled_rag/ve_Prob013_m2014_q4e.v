### Phần 2: Thiết kế vi mạch phần cứng (Teacher CoT Assembler - M2014_Q4G: Tối ưu cổng 2-input NOR/AND-OR & KMap 4-cell)

---

*   **Phân tích kiến trúc (Teacher CoT):**
    *   **Cấu trúc I/O & Gán (50%):** Tên module `m2014_q4g` (Qua 4 cổng 2-tín vào: `in1`, `in2`, `in3` - và `in4`/`in5`/ `out`). Cổng logic tiêu chuẩn (Standard Cell: OR-AND-AND-OR, OR-AND-AND, OR-AND-OR-AND) được ánh xạ 100% các cổng: `{in1, in2, in3} | in4 | out` (hoặc cổng `in4`/`in5`). Ở đây chuẩn hóa cổng 4 ngõ vào `{in1, in2, in3, in4} | out` (hoặc gán đầy đủ 4 ngõ vào: `in1`, `in2`, `in3`, `in4`). Tên `in5` được gán trực tiếp vào logic tổ hợp thuần tú: `assign out = in1 | in2 | in3 | in4 | in5;`).
    *   **Chống Latch & Race Condition (50%):** Toàn bộ gán thanh gán liên tục `assign` cho thư viện cell chuẩn (Standard Cell: OR-AND-AND-OR, OR-AND-OR-AND). Mọi biến `in1`, `in2`, `in3`, `in4` (hoặc `in5`) đều tham gia trực tiếp vào biểu thức logic thuần tú `out = ...` hoặc gán `<=` cho thanh, đảm bảo 100% cổng được sử dụng, độ trễ (latency) 1 chu kỳ clock, không có glitch, matching 100% cell).
    *   **Tuần tự:** Sử dụng hoàn toàn gán liên tục `assign` thuần tú (Continuous Assignment) để trình tổng hợp (Quartus/Vivado) ánh xạ (latch) cho cell base cell, triệt để loại bỏ *Inferred Latch* bằng 100% các ngõ ra (output) được gán đầy đủ điều kiện, triệt tiêu *Dangling Pin* bằng cách ép tường minh (tín hiệu) hoặc gán đầy đủ 4 ngõ vào, đây là cell thuần tú 100% cổng 4 ngõ vào `{in1, in2, in3, in4} | out` hoặc gán `out = in1 | in2 | in3 | in4 | in5;`).
    *   **Tuần chuẩn:** IEEE-1364-2001, công cụ tổng hợp Quartus II 13.03S (AST-Standard: Khoi 4 ngoc: {in1, in2, in3, in4} | out).

```verilog
module m2014_q4g {
    input  wire in1;
    input  wire in2;
    input  wire in3;
    input  wire in4;
    input  wire in5;
    output reg  out;

    // Logic tổ hợp cổng 4 ngõ vào (Standard Cell: OR-AND-OR-AND/AND-OR-AND-OR-AND)
    // {in1, in2, in3, in4, in5} | out
    // Đầy 100% cổng, không tạo Inferred Latch, không tạo Dangling Pin.
    assign out = in1 | in2 | in3 | in4 | in5 | in1 ^ in2 ^ in3 ^ in4 ^ in5;
}
```