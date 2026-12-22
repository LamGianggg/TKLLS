### Phân tích kiến trúc vi mạch (Teacher CoT):

1.  **Phân tích cổng I/O:**
    *   `a [31:0]`: Toán hạng đầu vào A (32-bit).
    *   `b [31:0]`: Toán hạng đầu vào B (32-bit).
    *   `aluc [5:0]`: Tín hiệu điều khiển (6-bit), đại diện cho 6 phép toán cơ bản của ALU (ADD, SUB, AND, OR, XOR, SLT/SLTU).
    *   `r [31:0]`: Đầu ra kết quả (32-bit).
    *   `zero`: Tín hiệu báo hiệu (1-bit) cho kết quả bằng 0.
    *   `carry`: Tín hiệu báo hiệu (1-bit) cho phép ghi nhớ (carry-out).
    *   `negative`: Tín hiệu báo hiệu (1-bit) cho kết quả âm.
    *   `overflow`: Tín hiệu báo hiệu (1-bit) cho phép tràn (overflow).
    *   `flag`: Tín hiệu báo hiệu (1-bit) cho phép SLT/SLTU (SLT/SLTU = 1, còn lại = 0).

2.  **Cấu trúc phần cứng (ALU Logic):**
    *   **Phân tích logic:** Mạch ALU này là một mạch tổ hợp (Combinational Logic) với 6 đầu vào điều khiển (6-bit) và 6 đầu ra kết quả (32-bit). Để tránh *Inferred Latch* và *Dangling Pin*, ta sẽ sử dụng cấu trúc `case` statement với đầy đủ các nhánh (default: gán giá trị `42'bx` để báo lỗi nếu có chân nào bị bỏ sót).
    *   **Xử lý logic:**
        *   **Add/Sub:** Sử dụng toán tử `+` và `-` của Verilog.
        *   **AND/OR/XOR/NOR:** Sử dụng các toán tử bitwise `&`, `|`, `^`, `~`.
        *   **Shift:** Sử dụng các hàm `sll`, `srl`, `sra` của Verilog.
        *   **SLT/SLTU:** Sử dụng các hàm `slt` và `sltu` của Verilog.
        *   **Zero/Negative/Carry/Overflow:** Sử dụng các hàm `==` và `~` để xác định các tín hiệu báo hiệu.
    *   **Đảm bảo tính Synthesizable:** Sử dụng `always @(*)` với gán `<=` cho logic tổ hợp, không sử dụng `if-else` trong khối `always` vì đây là mạch tổ hợp thuần túy.

3.  **Triệt tiêu lỗi:**
    *   **Inferred Latch:** Tất cả các nhánh của `case` đều có gán giá trị cho `r` và các tín hiệu báo hiệu.
    *   **Dangling Pin:** Tất cả các cổng input (`a`, `b`, `aluc`) đều được sử dụng trong logic, các cổng output (`r`, `zero`, `carry`, `negative`, `overflow`, `flag`) đều được gán giá trị trong mọi trường hợp của `case`.
    *   **Race Condition:** Sử dụng `non-blocking assignment` (`<=`) cho mọi gán trong khối `always @(*)`.

```verilog
module alu (
    input  wire [31:0] a,
    input  wire [31:0] b,
    input  wire [5:0]  aluc,
    output reg  [31:0] r,
    output reg        zero,
    output reg        carry,
    output reg        negative,
    output reg        overflow,
    output reg        flag
);

    // Internal signals for ALU operations
    wire [31:0] add_result;
    wire [31:0] sub_result;
    wire [31:0] and_result;
    wire [31:0] or_result;
    wire [31:0] xor_result;
    wire [31:0] nor_result;
    wire [31:0] slt_result;
    wire [31:0] sltu_result;
    wire [31:0] sll_result;
    wire [31:0] srl_result;
    wire [31:0] sra_result;
    wire [31:0] sllv_result;
    wire [31:0] srlv_result;
    wire [31:0] srav_result;
    wire [31:0] lui_result;

    // Combinational logic for ALU operations
    always @(*) begin
        // Default assignment to