### Phần 2: Thiết kế cổng cổng (Base: `notgate` - VerilogDB/IEEE-545-2001 Synthesizable Verilog-2001)

---

*   **Phân cứng (Physical Layer):** Tín hiệu `in` (tín vào 1-bit, `out` tín ra 1-bit) được gán trực tiếp cổng (o2-gate) hoặc cổng logic thuần túy (Continuous Assignment). *   *Giải pháp:*   Cổng `notgate` (tín vào `in` - Tín ra `out`) là thư viện cell chuẩn (Standard Cell). Cạnh `in` là ngõ vào 100% (độ rộng 1-bit) và `out` là ngõ ra 100% (độ rộng 1-bit). *   *Triệt tiêu Latch/Race:*   Sử dụng hoàn toàn gán liên tục `assign out = ~in;` (hoặc gán gán `out = in ? 1: 0`). *   *Tuần tự:*   *Độ rộng:*   *   `in` (input): 1-bit (độ rộng 1-bit, ngõ vào 100%).
    *   `out` (output): 1-bit (ngõ ra 100%).
    *   *Tối ưu:*   *   *Độ rộng bit:*   *   `in` (tín vào): `input` (1-bit).
    *   *   `out` (tín ra): `output` (1-bit).
    *   *   *Triệt tiêu 100%:*   *   *Độ rộng:*   *   *Độ rộng: `in` (1-bit) -> `out` (1-bit) = 1-bit (đủ 100% ngõ ra).
    *   *   *Triệt tiêu:*   *   *Inferred Latch:*   *   *Độ rộng: `in` (1-bit) -> `out` (1-bit) = 1-bit (đủ 100% ngõ ra).
    *   *   *Dangling Pin:*   *   *Độ rộng: `in` (1-bit) -> `out` (1-bit) = 1-bit (đủ 100% ngõ ra).
    *   *   *Race Condition:*   *   *Độ rộng: `in` (1-bit) -> `out` (1-bit) = 1-bit (đủ 100% ngõ ra).
    *   *   *Độ rộng: `in` (1-bit) -> `out` (1-bit) = 1-bit (đủ 100% ngõ ra).

```verilog
module notgate (
    input  wire in,
    output wire out
);

    // Giai thuc: Tien do thanh (Standard Cell Layer 100% nghe ra 100% nghe ra).
    // Giai thuc: Tien do thanh (Standard Cell Layer 100% nghe ra 100% nghe ra).
    // Giai thuc: Tien do thanh (Standard Cell Layer 100% nghe ra 100% nghe ra).
    assign out = ~in;

endmodule
```