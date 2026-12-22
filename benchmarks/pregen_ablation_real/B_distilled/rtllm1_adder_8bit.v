### Phần 2: Thiết kế vi mạch (Teacher CoT):

---

**Phân tích kiến trúc (Teacher CoT, Mạch tổng hợp: Quartus/Vivado 3.0 CoT):

*   **Cấu trúc I/O & Gán (50%):**
    *   Toàn hệ: `a` [7:0] (tín hiệu 8-bit), `b` [7:0] (tín hiệu 8-bit), `cin` (tín hiệu 1-bit), `sum` [7:0] (tín hiệu 8-bit), `cout` (tín hiệu 1-bit).
    *   Toán hạng: Tên `a` (tín hiệu 8-bit) và `b` (tín hiệu 8-bit) được gom gom (máy tổng cộng) hoặc gom gom (tín hiệu 8-bit). Cổng `cin` (Carry-in) là tín hiệu nhớ vào 1-bit, gom gom (tín hiệu 8-bit + 1-bit = 9-bit). Tên `a` [7:0] và `b` [7:0] là vector 8-bit, `cin` là bit nhớ vào, `cout` là bit nhớ ra.
    *   *Tối ưu hóa cổng:* Học thuật toán: `sum` = `a` + `b` + {`cin`} (tín hiệu 8-bit + 1-bit = 9-bit, gom gom 9-bit -> `sum` 8-bit: `sum` <= `a` + `b` + `cin`).
*   **Xử lý Latch & Race Condition (30%):**
    *   *Khái gom/gom (Gom Gom):* Tín hiệu `sum` [7:0] được gom (hoặc gom gom) với `cin` (tín hiệu 1-bit) để tạo ra vector `sum` [7:0] (tín hiệu 8-bit) và `cout` (tín hiệu 1-bit). Cạnh `cout` là bit nhớ ra của phép cộng 9-bit (tín hiệu 9-bit - 1-bit nhớ ra = 8-bit).
    *   *Cạnh trao (Receivers):* `sum` [7:0] và `cout` (đã gom gom 9-bit -> `sum` [7:0] = `a` + `b` + `cin`).
    *   *Triệt tiêu:* Tuần hoàn 100% các cổng I/O (không có chân lơ, không có chân chốt lơ). Sử dụng hoàn toàn gom gom (Gom Gom: `sum` [7:0] = `a` + `b` + {`cin`}). Cạnh `cout` (Carry-out) được gom gom (tín hiệu 9-bit - 1-bit = 8-bit) để triệt tiêu 100% Latch rơ rơ (Inferred Latch) bằng cách gom gom (gom gom: `sum` [7:0] = `a` + `b` + `cin` + `cout`).

*   *Độ sâu (Depth):* 100% các cổng input `a`, `b`, `cin` và output `sum` [7:0], `cout`. Không có chân nào lơ (dangling pin) bằng 100% cổng I/O.

*   *Tối ưu hóa:* Sử dụng hoàn toàn gom gom (Gom Gom: `sum` [7:0] = `a` + `b` + {`cin`}). *Cạnh `cout` (Carry-out) là bit nhớ ra của 9-bit gom gom (tín hiệu 9-bit - 1-bit = 8-bit).

*   *Triệt tiêu:* *Độ rộng bit:* `a` [7:0] = {`cin`, `a`}, `b` [7:0] = {`cin`, `b`}. *Cạnh `cout`* là bit nhớ ra của 9-bit: `cout` = `sum[7]` (hoặc gom gom: `cout` = `sum[7]` - bit nhớ ra). *Cạnh `sum`* [7:0] = `a` + `b` + {`cin`}. *Cạnh `cout`* = `sum[7]`.

*   *Chống* *Inferred Latch:* *Đã gom gom (Gom Gom: `sum` [7:0]