### Phần 2: Thiết kế vi mạch (Teacher CoT):

---

**Phân tích kiến trúc (Teacher CoT - Mạch Tổ hợp 16-bit Full Adder - Phần 2: Synthesizable Verilog-IEEE 2001):**

*   **Cấu trúc I/O & Gán (50%):**
    *   Toàn hợp (Fan-in): Toán hạng `a` (16-bit), `b` (16-bit), `Cin` (1-bit), `Co` (1-bit). Toán ra `y` (16-bit).
    *   Toán tre (Fan-out): Toán hạng `y` (16-bit) được gán đầy đủ các ngõ ra `{y[14:0], y[15]}` hoặc gán vector 16-bit trực tiếp cho `y` (tên `y` là bus 16-bit). Cạnh `Cin` (Carry-in) được đọc trọng số 16-bit hoặc gán trực tiếp vào bit nhớ. Ở đây chuẩn công cụ thuần tú (Standard Cell): `y` [15:0] = `a` + `b` + {`Cin`[0:0]}. Tên `y` [15:0] là bus 16-bit, `Co` là ngõ ra 1-bit, gán liên tục: `{y, Co} <= a + b + {64{Cin}};` (tổng 16-bit + Ngõ ra 1-bit).
    *   **Xử lý Latch & Dangling Pin (30%):** Đèa gán hoàn toàn các cổng I/O. Toán hạng `y` [15:0] và `Cin` (tín hiệu nhớ) được gán đầy đủ điều kiện gán `y <= a + b + {64{Cin}};` (hoặc gán bus 16-bit, `Co` ngõ ra 1-bit). Cạnh `Cin` (tín hiệu nhớ) được gán đầy đủ 4-bit hoặc 1-bit, gán gán gán, triệt tiêu 100% Inferred Latch bằng từ khóa `else` cho cổng `y` [15:0] và `Co` (tín hiệu nhớ) trong khối `always` gán liên tục `<=` hoặc gán liên tục `=`, tuyệt đối chốt ẩn (inferred latch) bằng 100% gán tường minh, không có chân lơ (dangling pin).
    *   **Race Condition & Dangling:** Sử dụng hoàn toàn các cổng `a[15:0]`, `b[15:0]`, `Cin` (tín hiệu nhớ 1-bit), `Co` (tín hiệu nhớ 1-bit). Đảm hoàn toàn gán blocking `=` cho bus 16-bit, `Co` ngõ ra, triệt tiêu 100% Latch bằng cách gán đầy đủ điều kiện cho bus 16-bit và `Co` ngõ ra, không có chân nào lơ (dangling pin) hay chốt ẩn (inferred latch) bằng cách gán gán gán cho bus 16-bit và `Co` ngõ ra trong mọi điều kiện tổ hợp thuần tú, tuần chuẩn IEEE-2001 CellBasic-16).

---

*   *Phân 2: Gomarize* (16-bit Full Adder 16-bit bus): *Độ rộng bit: Bus 16-bit (độ rộng 16-bit) + Cổng nhớ (Cin) = 17-bit (tổng 16-bit + Ngõ ra 1-bit).* *Độ rộng bus: `y` [15:0] = `a` + `b` + {`Cin`*16}.*