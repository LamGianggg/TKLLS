### Phân tích kiến trúc vi mạch (Teacher CoT):

1.  **Phân tích cổng I/O:**
    *   `clk` (input): Xung nhịp hệ thống, kích hoạt phép gán non-blocking `<=` trong khối `always @(posedge clk)`.
    *   `rst_n` (input): Reset tích cực thấp (Active-low), kích hoạt phép gán non-blocking `<=` trong khối `always @(negedge rst_n)`.
    *   `wave` (output, 5-bit): Tín hiệu ra wave [4:0] được điều khiển bởi mạch tuần tự.

2.  **Cấu trúc phần cứng (Sequential Logic):**
    *   **Mục tiêu:** Tạo một bộ sinh sóng (Waveform Generator) dạng Triangle Wave (tăng từ 0 -> 31 và giảm từ 31 -> 0).
    *   **Cấu trúc:** Sử dụng một thanh ghi (Register) `wave_reg` (5-bit) để lưu trữ trạng thái của tín hiệu wave. Sử dụng một trạng thái (State) `state` (1-bit) để điều khiển chuyển trạng thái của wave.
    *   **Xử lý trạng thái:**
        *   **State 0 (Wave = 0):** Tăng lên 1. Nếu wave đạt 31, chuyển sang State 1 và giữ nguyên wave = 31.
        *   **State 1 (Wave = 31):** Giảm xuống 1. Nếu wave đạt 0, chuyển sang State 0 và giữ nguyên wave = 0.
    *   **Triệt tiêu Latch và Dangling Pin:**
        *   Mọi nhánh `case` đều có `default` gán giá trị cho `wave_reg` và `state`.
        *   Mọi tín hiệu input (`clk`, `rst_n`) đều được sử dụng trong logic điều khiển.
        *   Không có tín hiệu output nào bị lơ lửng (dangling).

3.  **Tuần tự hóa (Sequential Logic):**
    *   Sử dụng khối `always @(posedge clk or negedge rst_n)` để cập nhật trạng thái đồng bộ (synchronous reset).
    *   Sử dụng `non-blocking assignment` (`<=`) cho mọi thanh ghi trong khối `always` để đảm bảo tính đồng bộ và tránh Race Condition.

```verilog
module signal_generator (
    input  wire clk,
    input  wire rst_n,
    output reg  [4:0] wave
);

    // Internal state definitions
    reg state;

    // Sequential logic block for state and waveform generation
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= 1'b0;
            wave   <= 5'd0;
        end else begin
            case (state)
                1'b0: begin
                    // State 0: Wave = 0 -> 31
                    if (wave == 5'd31) begin
                        state <= 1'b1;
                        wave   <= 5'd31;
                    end else begin
                        state <= 1'b0;
                        wave   <= wave + 5'd1;
                    end
                end
                1'b1: begin
                    // State 1: Wave = 31 -> 0
                    if (wave == 5'd0) begin
                        state <= 1'b0;
                        wave   <= 5'd0;
                    end else begin
                        state <= 1'b1;
                        wave   <= wave - 5'd1;
                    end
                end
                default: begin
                    state <= 1'b0;
                    wave   <= 5'd0;
                end
            endcase
        end
    end

endmodule
```