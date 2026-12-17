# Benchmark: VeriPrefer / Multi-Cycle Arithmetic
## Module: nhan_cong_dich_phai_4bit
Thiết kế mạch tuần tự nhân cộng–dịch phải (Shift-and-Add Multiplier) cho hai số nguyên không dấu 4 bit tại cạnh lên `clk` (50 MHz), reset đồng bộ mức cao `rst=1`.

### 1. Bảng cổng kết nối (Port List)
| Tên cổng | Hướng | Độ rộng | Mô tả |
| :--- | :--- | :--- | :--- |
| `clk` | Input | 1 bit | Xung clock đồng bộ cạnh lên (50 MHz) |
| `rst` | Input | 1 bit | Reset đồng bộ (`rst=1` đặt `busy<=0`, `product<=0`, `done<=0`) |
| `start` | Input | 1 bit | Tín hiệu bắt đầu phép nhân khi đang rảnh (`busy=0`) |
| `a` | Input | 4 bit | Số bị nhân không dấu (`[3:0] a`) |
| `b` | Input | 4 bit | Số nhân không dấu (`[3:0] b`) |
| `product` | Output | 8 bit | Tích đầu ra không dấu (`output reg [7:0] product = a * b`) |
| `done` | Output | 1 bit | Bật mức `1` đúng 1 chu kỳ khi hoàn tất 4 bước cộng–dịch |

### 2. Đặc tả thuật toán Shift-and-Add 4 chu kỳ
1. Khi `rst=1`: xóa `busy<=0`, `cnt<=0`, `acc<=8'd0`, `m_reg<=4'd0`, `product<=8'd0`, `done<=0`.
2. Khi `busy=0` (trạng thái `IDLE`): giữ `done<=0`; nếu `start=1`, chốt `m_reg<=a`, nạp `acc<={4'd0, b}`, đặt `cnt<=2'd0`, bật `busy<=1`.
3. Khi `busy=1` (lặp đúng 4 chu kỳ `cnt = 0, 1, 2, 3`):
   - Tính tổng 5 bit: `sum = acc[0] ? ({1'b0, acc[7:4]} + {1'b0, m_reg}) : {1'b0, acc[7:4]}`
   - Dịch phải 1 bit: `next_acc = {sum, acc[3:1]}` (8 bit) và cập nhật `acc <= next_acc`
   - Nếu `cnt == 2'd3`: hạ `busy<=0`, xuất `product <= next_acc`, bật `done <= 1'b1`; ngược lại tăng `cnt <= cnt + 2'd1`.
