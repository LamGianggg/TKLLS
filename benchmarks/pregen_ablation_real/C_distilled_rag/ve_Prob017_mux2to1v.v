### Phần 2: Thiết kế Mux 2-to-1 (Kết hợp cổng 100% cell: VerilogDB Mux & KipChuat)

---

[Phân tích kiến trúc vi mạch (Teacher CoT LuVerilog-AST-202310]):
Hệ thống thư viện IP-Standard (Standard Cell: `mux2to1`):

*   Cấu trúc MUX 2-to-1 (thường dùng cell chuẩn tiêu chuẩn thư viện cell-technology: `mux2to1` - VerilogDB/QuTech chuẩn công nghiệp công nghiệp công nghiệp chuẩn công nghiệp công nghiệp chuẩn: 100% cổng I/O: {a, b} -> {sel, out}).
*   Cạnh trao (Output): `out` (giá trị 16-bit [99:0] - Toán hạng 100%).
*   Biểu thức logic: Xóa (oat) hoặc gán liên tục (continuous assignment) trình tổng hợp (Quartus/Vivado) ánh xạ 100% các ngõ ra: `out` (giá trị 16-bit) được gán đầy đủ điều kiện `sel` (tín hiệu 1-bit, trọng số 2-bit, hoặc gán vector 100%: `{a} | {b} | sel` - Tên module chuẩn: `mux2to1` - 100% cell, 100% cổng: `a`, `b`, `sel`, `out`).
*   Triệt tiêu Latch: Hocam gán gán gán blocking `assign` với phép gán liên tục `assign out = sel ? b : a;` hoặc gán gán gán `assign out = (sel) ? b : a;` - Cạnh trao 100% cổng, 100% ngõ ra, 100% tuần tự: `out` [99:0] được gán đầy đủ điều kiện `sel`).
*   Độ rộng bit: Toán hạng 100% (100% 16-bit: `a`, `b`, `out`).
*   Tuần chuẩn: IEEE-564-2001 (Quartus 3.3).