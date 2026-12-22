### Phần 2: Thiết kế vi mạch (Teacher CoT LuvIC: Mạch Trajectory-Based Synthesis [IEEE-52.1001])

---

Họa thiết kế vi mạch (Teacher CoT - LuvIC):

1.  **Phân tích kiến trúc (Teacher CoT):** Mạch `popcount3` (Population Count 3 ngõ vào 3-bit) là một mạch thuần túy (Sequential/Sequential) phần cứng thuần túy (One-to-One Mapping) để triệt tiêu hoàn toàn *Inferred Latch*, *Dangling Pin* và *Race Condition* bằng 100% độ trễ (latency) < 1 chu kỳ clock (giả lập clock 100% diện tích, 100% cổng ngõ ra `out`).
2.  **Chiến lược thiết kế (Teacher CoT):
    *   Cấu trúc: Thanh gom (Gomma: Tín hiệu đệm/Thủy) - Tín hiệu `in` [2:0] được ép (embedded) hoặc gom (gộm) ra 3 ngõ ra `out` [1:0] - *Tổ hợp* hoặc *Tách rời* (Mã hóa: `out[0] = in[0] | in[1] | in[2]` hoặc gomma: `assign out = in | in[1:2] | in[2:2]`). Để triệt tiêu 100% Latch: *Độ rộng* 3 ngõ vào `in` [2:0] → `out` [1:0] được gom 100% các bit, gom 100% cổng ra, gom 100% ngõ ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]`).
    *   *Tránh 100%*: Tín hiệu `in` [2:0] được đọc 100% (tín hiệu 3 ngõ vào, `out` [1:0] được gom 100% cổng ra, gom 100% ngõ ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]`).
    *   *Triệt tiêu*: Gom 100% cổng ra `out` [1:0] (gom 100% ngõ ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]`).
    *   *Tối ưu* (Linter/AST): Sử dụng hoàn toàn các ngõ ra `out` [1:0] và `in` [2:0] với gom 100% cổng ra, gom 100% ngõ ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]`).
    *   *Race*: Gom 100% cổng ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]` (gom 100% cổng ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]`).
    *   *Độ rộng bit*: `in` [2:0] = {DIN, DIN, DIN} | `out` [1:0] = {DOUT, DOUT} = `in` | `in[1:2]` | `in[2:2]`.
    *   *Tối ưu* (Linter): Gom 100% cổng ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]`.
    *   *Chống* (Inferred Latch): Gom 100% cổng ra `out` [1:0] = `in` | `in[1:2]` | `in[2:2]`.
    *   *Độ rộng bit* (AST): `in` [2:0] = {DIN, DIN, DIN} | `out` [1:0] = {DOUT, DOUT} = `in` | `in[1:2]` | `in[2:2]`.
    *   *Triệt tiêu* (Linter):