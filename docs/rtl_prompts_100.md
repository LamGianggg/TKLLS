# Bộ 100 Prompt Thiết Kế Mạch Verilog/SystemVerilog

Phân bổ theo nhóm:

| Nhóm | Số prompt | Prompt # |
|---|---|---|
| Basic Digital Building Blocks | 38 | 1–38 |
| Combinational Logic Designs | 24 | 39–62 |
| Sequential Logic Designs | 14 | 63–76 |
| Memory Components | 6 | 77–82 |
| Peripheral Interfaces | 3 | 83–85 |
| Communication Interfaces | 4 | 86–89 |
| Security and Crypto Blocks | 4 | 90–93 |
| Clock and Power Management Units | 4 | 94–97 |
| Error Handling and Fault Tolerance Modules | 3 | 98–100 |

> Lưu ý: không có prompt nào dùng Analog PLL (bị Domain Guard chặn). Các prompt phần Clock chỉ dùng bộ chia xung số và clock enable.

---

# PHẦN A — BASIC DIGITAL BUILDING BLOCKS (1–38)

## Prompt 1
# Module: half_adder
Thiết kế bộ cộng bán phần 1-bit (Half Adder), mạch tổ hợp thuần.

## 1. Đầu vào (Inputs):
- `a`: Toán hạng thứ nhất (1-bit)
- `b`: Toán hạng thứ hai (1-bit)

## 2. Đầu ra (Outputs):
- `sum`: Tổng (1-bit)
- `carry`: Nhớ (1-bit)

## 3. Hoạt động / Logic mong muốn:
- `sum = a ^ b`.
- `carry = a & b`.

## Prompt 2
# Module: full_adder
Thiết kế bộ cộng đầy đủ 1-bit (Full Adder), mạch tổ hợp.

## 1. Đầu vào (Inputs):
- `a`, `b`: Hai toán hạng (1-bit)
- `cin`: Nhớ vào (1-bit)

## 2. Đầu ra (Outputs):
- `sum`: Tổng (1-bit)
- `cout`: Nhớ ra (1-bit)

## 3. Hoạt động / Logic mong muốn:
- `sum = a ^ b ^ cin`.
- `cout = (a & b) | (cin & (a ^ b))`.

## Prompt 3
# Module: ripple_carry_adder_4bit
Thiết kế bộ cộng 4-bit kiểu nhớ lan truyền (Ripple Carry Adder) bằng cách ghép 4 full adder.

## 1. Đầu vào (Inputs):
- `[3:0] a`, `[3:0] b`: Hai toán hạng 4-bit
- `cin`: Nhớ vào (1-bit)

## 2. Đầu ra (Outputs):
- `[3:0] sum`: Tổng 4-bit
- `cout`: Nhớ ra (1-bit)

## 3. Hoạt động / Logic mong muốn:
- Dùng `generate for` để ghép 4 full adder, nhớ ra của bit i nối vào nhớ vào của bit i+1.
- Kết quả đúng với `{cout, sum} = a + b + cin`.

## Prompt 4
# Module: ripple_carry_adder_8bit
Thiết kế bộ cộng 8-bit tham số hóa độ rộng (Parameterized Adder).

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] a`, `[WIDTH-1:0] b`: Hai toán hạng (WIDTH mặc định 8)
- `cin`: Nhớ vào (1-bit)

## 2. Đầu ra (Outputs):
- `[WIDTH-1:0] sum`: Tổng
- `cout`: Nhớ ra (1-bit)
- `overflow`: Cờ tràn số có dấu (1-bit)

## 3. Hoạt động / Logic mong muốn:
- Khai báo `parameter WIDTH = 8`.
- `{cout, sum} = a + b + cin`.
- `overflow = (a[WIDTH-1] == b[WIDTH-1]) && (sum[WIDTH-1] != a[WIDTH-1])`.

## Prompt 5
# Module: carry_lookahead_adder_4bit
Thiết kế bộ cộng 4-bit nhớ nhìn trước (Carry Lookahead Adder).

## 1. Đầu vào (Inputs):
- `[3:0] a`, `[3:0] b`: Hai toán hạng
- `cin`: Nhớ vào

## 2. Đầu ra (Outputs):
- `[3:0] sum`: Tổng
- `cout`: Nhớ ra
- `pg`, `gg`: Group propagate và group generate (1-bit mỗi tín hiệu)

## 3. Hoạt động / Logic mong muốn:
- Tính `p[i] = a[i] ^ b[i]` và `g[i] = a[i] & b[i]`.
- Tính các nhớ song song: `c1 = g0 | p0&cin`, `c2 = g1 | p1&g0 | p1&p0&cin`, ... không dùng nhớ lan truyền.
- `sum[i] = p[i] ^ c[i]`.

## Prompt 6
# Module: subtractor_8bit
Thiết kế bộ trừ 8-bit không dấu có cờ mượn (borrow).

## 1. Đầu vào (Inputs):
- `[7:0] a`: Số bị trừ
- `[7:0] b`: Số trừ
- `bin`: Mượn vào (1-bit)

## 2. Đầu ra (Outputs):
- `[7:0] diff`: Hiệu
- `bout`: Mượn ra (1-bit)

## 3. Hoạt động / Logic mong muốn:
- `{bout, diff} = {1'b0, a} - {1'b0, b} - bin`.
- `bout = 1` khi `a < b + bin`.

## Prompt 7
# Module: add_sub_8bit
Thiết kế bộ cộng/trừ 8-bit dùng chung phần cứng (bù 2).

## 1. Đầu vào (Inputs):
- `[7:0] a`, `[7:0] b`: Hai toán hạng
- `sub`: 0 = cộng, 1 = trừ (1-bit)

## 2. Đầu ra (Outputs):
- `[7:0] result`: Kết quả
- `cout`: Nhớ ra
- `overflow`: Tràn số có dấu

## 3. Hoạt động / Logic mong muốn:
- `b_x = b ^ {8{sub}}`, `result = a + b_x + sub`.
- Tính `overflow` theo quy tắc số có dấu bù 2.

## Prompt 8
# Module: mux2to1_8bit
Thiết kế bộ dồn kênh 2→1 độ rộng 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] d0`, `[7:0] d1`: Hai ngõ dữ liệu
- `sel`: Chọn kênh (1-bit)

## 2. Đầu ra (Outputs):
- `[7:0] y`: Ngõ ra

## 3. Hoạt động / Logic mong muốn:
- `sel = 0` thì `y = d0`; `sel = 1` thì `y = d1`.
- Viết bằng toán tử `? :` hoặc `always @*` với `case`.

## Prompt 9
# Module: mux4to1
Thiết kế bộ dồn kênh 4→1 tham số hóa độ rộng dữ liệu.

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] d0, d1, d2, d3`: Bốn ngõ dữ liệu (WIDTH mặc định 8)
- `[1:0] sel`: Tín hiệu chọn

## 2. Đầu ra (Outputs):
- `[WIDTH-1:0] y`: Ngõ ra

## 3. Hoạt động / Logic mong muốn:
- Dùng `case (sel)` chọn `d0..d3` tương ứng `2'b00..2'b11`.
- Có `default` để tránh sinh latch.

## Prompt 10
# Module: mux8to1
Thiết kế bộ dồn kênh 8→1 dữ liệu 1-bit, viết dạng vector.

## 1. Đầu vào (Inputs):
- `[7:0] d`: Tám ngõ dữ liệu 1-bit gộp thành vector
- `[2:0] sel`: Tín hiệu chọn

## 2. Đầu ra (Outputs):
- `y`: Ngõ ra (1-bit)

## 3. Hoạt động / Logic mong muốn:
- `y = d[sel]`.
- Đảm bảo tổng hợp thành mạch tổ hợp thuần, không có latch.

## Prompt 11
# Module: mux16to1
Thiết kế bộ dồn kênh 16→1 bằng cách ghép cây các mux 4→1 (kiến trúc phân cấp).

## 1. Đầu vào (Inputs):
- `[15:0] d`: 16 ngõ dữ liệu 1-bit
- `[3:0] sel`: Tín hiệu chọn

## 2. Đầu ra (Outputs):
- `y`: Ngõ ra (1-bit)

## 3. Hoạt động / Logic mong muốn:
- Tầng 1: 4 mux 4→1 dùng `sel[1:0]`.
- Tầng 2: 1 mux 4→1 dùng `sel[3:2]`.
- Instance module `mux4to1` đã có.

## Prompt 12
# Module: demux1to4
Thiết kế bộ phân kênh 1→4 với độ rộng dữ liệu 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] din`: Dữ liệu vào
- `[1:0] sel`: Chọn kênh ra

## 2. Đầu ra (Outputs):
- `[7:0] y0, y1, y2, y3`: Bốn kênh ra

## 3. Hoạt động / Logic mong muốn:
- Kênh được chọn nhận `din`, các kênh còn lại bằng 0.

## Prompt 13
# Module: demux1to8
Thiết kế bộ phân kênh 1→8 dữ liệu 1-bit có tín hiệu cho phép.

## 1. Đầu vào (Inputs):
- `din`: Dữ liệu vào (1-bit)
- `en`: Cho phép (1-bit)
- `[2:0] sel`: Chọn kênh ra

## 2. Đầu ra (Outputs):
- `[7:0] y`: Tám kênh ra

## 3. Hoạt động / Logic mong muốn:
- Khi `en = 0` thì `y = 8'b0`.
- Khi `en = 1` thì `y[sel] = din`, các bit còn lại bằng 0.

## Prompt 14
# Module: decoder2to4
Thiết kế bộ giải mã 2→4 có chân enable.

## 1. Đầu vào (Inputs):
- `[1:0] a`: Mã vào
- `en`: Cho phép (1-bit)

## 2. Đầu ra (Outputs):
- `[3:0] y`: Ngõ ra one-hot

## 3. Hoạt động / Logic mong muốn:
- `en = 0` thì `y = 4'b0000`.
- `en = 1` thì `y = 4'b0001 << a`.

## Prompt 15
# Module: decoder3to8
Thiết kế bộ giải mã 3→8 tích cực mức cao, có enable.

## 1. Đầu vào (Inputs):
- `[2:0] a`: Mã vào
- `en`: Cho phép

## 2. Đầu ra (Outputs):
- `[7:0] y`: Ngõ ra one-hot

## 3. Hoạt động / Logic mong muốn:
- `en = 1` thì `y = 8'b1 << a`; ngược lại `y = 0`.

## Prompt 16
# Module: decoder4to16
Thiết kế bộ giải mã 4→16 bằng cách ghép các decoder 2→4 theo cấu trúc phân cấp.

## 1. Đầu vào (Inputs):
- `[3:0] a`: Mã vào
- `en`: Cho phép

## 2. Đầu ra (Outputs):
- `[15:0] y`: Ngõ ra one-hot

## 3. Hoạt động / Logic mong muốn:
- 1 decoder 2→4 cho `a[3:2]` tạo 4 tín hiệu enable.
- 4 decoder 2→4 cho `a[1:0]`, mỗi cái nhận một enable.

## Prompt 17
# Module: bcd_to_7seg
Thiết kế bộ giải mã BCD sang LED 7 đoạn (anode chung).

## 1. Đầu vào (Inputs):
- `[3:0] bcd`: Mã BCD 0–9

## 2. Đầu ra (Outputs):
- `[6:0] seg`: Các đoạn `{g,f,e,d,c,b,a}`, tích cực mức thấp

## 3. Hoạt động / Logic mong muốn:
- Dùng `case` ánh xạ từng chữ số 0–9 sang mã 7 đoạn.
- Giá trị 10–15 thì tắt hết các đoạn (`7'b1111111`).

## Prompt 18
# Module: encoder4to2
Thiết kế bộ mã hóa 4→2 (đầu vào one-hot).

## 1. Đầu vào (Inputs):
- `[3:0] d`: Đầu vào one-hot

## 2. Đầu ra (Outputs):
- `[1:0] y`: Mã nhị phân
- `valid`: 1 khi có đúng một bit đầu vào bằng 1

## 3. Hoạt động / Logic mong muốn:
- `d = 0001` thì `y = 0`, `0010` thì 1, `0100` thì 2, `1000` thì 3.
- Các trường hợp khác `valid = 0`, `y = 0`.

## Prompt 19
# Module: priority_encoder8to3
Thiết kế bộ mã hóa ưu tiên 8→3, bit cao có ưu tiên cao hơn.

## 1. Đầu vào (Inputs):
- `[7:0] d`: Đầu vào yêu cầu

## 2. Đầu ra (Outputs):
- `[2:0] y`: Chỉ số bit 1 cao nhất
- `valid`: 1 khi có ít nhất một bit bằng 1

## 3. Hoạt động / Logic mong muốn:
- Dùng chuỗi `casez` hoặc `if-else if` từ bit 7 xuống bit 0.
- `d = 0` thì `valid = 0`, `y = 0`.

## Prompt 20
# Module: priority_encoder16to4
Thiết kế bộ mã hóa ưu tiên 16→4 có tham số hướng ưu tiên.

## 1. Đầu vào (Inputs):
- `[15:0] d`: Đầu vào yêu cầu

## 2. Đầu ra (Outputs):
- `[3:0] y`: Chỉ số bit ưu tiên
- `valid`: Có yêu cầu hay không

## 3. Hoạt động / Logic mong muốn:
- `parameter MSB_FIRST = 1`: 1 ưu tiên bit cao, 0 ưu tiên bit thấp.
- Dùng vòng `for` trong `always @*`.

## Prompt 21
# Module: comparator_4bit
Thiết kế bộ so sánh độ lớn 4-bit không dấu.

## 1. Đầu vào (Inputs):
- `[3:0] a`, `[3:0] b`: Hai số cần so sánh

## 2. Đầu ra (Outputs):
- `gt`: a > b
- `eq`: a == b
- `lt`: a < b

## 3. Hoạt động / Logic mong muốn:
- Đúng một trong ba ngõ ra bằng 1 tại mọi thời điểm.

## Prompt 22
# Module: comparator_8bit_cascade
Thiết kế bộ so sánh 8-bit ghép tầng từ hai bộ 4-bit.

## 1. Đầu vào (Inputs):
- `[7:0] a`, `[7:0] b`: Hai số cần so sánh

## 2. Đầu ra (Outputs):
- `gt`, `eq`, `lt`: Kết quả so sánh

## 3. Hoạt động / Logic mong muốn:
- Nếu nibble cao khác nhau thì lấy kết quả nibble cao.
- Nếu nibble cao bằng nhau thì lấy kết quả nibble thấp.
- Instance `comparator_4bit` hai lần.

## Prompt 23
# Module: equality_comparator
Thiết kế bộ so sánh bằng tham số hóa kèm mặt nạ (mask).

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] a`, `[WIDTH-1:0] b`: Hai giá trị
- `[WIDTH-1:0] mask`: Bit 1 nghĩa là bit đó được so sánh

## 2. Đầu ra (Outputs):
- `match`: 1 nếu mọi bit được mask đều bằng nhau

## 3. Hoạt động / Logic mong muốn:
- `match = ~|((a ^ b) & mask)`.

## Prompt 24
# Module: comparator_signed_8bit
Thiết kế bộ so sánh số có dấu bù 2, 8-bit.

## 1. Đầu vào (Inputs):
- `signed [7:0] a`, `signed [7:0] b`: Hai số có dấu

## 2. Đầu ra (Outputs):
- `gt`, `eq`, `lt`: Kết quả so sánh có dấu

## 3. Hoạt động / Logic mong muốn:
- Khai báo cổng `signed` để so sánh đúng, ví dụ `-1 < 1`.

## Prompt 25
# Module: barrel_shifter_8bit
Thiết kế bộ dịch thùng (Barrel Shifter) 8-bit, dịch trong 1 chu kỳ tổ hợp.

## 1. Đầu vào (Inputs):
- `[7:0] din`: Dữ liệu vào
- `[2:0] shamt`: Số bit dịch
- `dir`: 0 = dịch trái, 1 = dịch phải

## 2. Đầu ra (Outputs):
- `[7:0] dout`: Dữ liệu sau dịch

## 3. Hoạt động / Logic mong muốn:
- Dịch logic, bit trống điền 0.
- Cài đặt dạng 3 tầng mux (dịch 1, 2, 4 bit).

## Prompt 26
# Module: barrel_rotator_8bit
Thiết kế bộ xoay vòng (Rotator) 8-bit, có tùy chọn dịch số học.

## 1. Đầu vào (Inputs):
- `[7:0] din`: Dữ liệu vào
- `[2:0] shamt`: Số bit dịch/xoay
- `[1:0] mode`: 00 = dịch logic, 01 = dịch số học phải, 10 = xoay trái, 11 = xoay phải

## 2. Đầu ra (Outputs):
- `[7:0] dout`: Kết quả

## 3. Hoạt động / Logic mong muốn:
- Dịch số học phải giữ nguyên bit dấu `din[7]`.
- Xoay thì bit tràn quay lại đầu kia.

## Prompt 27
# Module: shift_reg_sipo
Thiết kế thanh ghi dịch nối tiếp vào song song ra (SIPO) 8-bit.

## 1. Đầu vào (Inputs):
- `clk`: Xung nhịp
- `rst`: Reset đồng bộ tích cực cao
- `en`: Cho phép dịch
- `sin`: Dữ liệu nối tiếp vào

## 2. Đầu ra (Outputs):
- `[7:0] q`: Dữ liệu song song ra

## 3. Hoạt động / Logic mong muốn:
- `rst = 1` thì `q <= 8'd0`.
- `en = 1` thì `q <= {q[6:0], sin}` mỗi cạnh lên `clk`.

## Prompt 28
# Module: shift_reg_piso
Thiết kế thanh ghi dịch song song vào nối tiếp ra (PISO) 8-bit.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ tích cực cao
- `load`: Nạp song song
- `[7:0] din`: Dữ liệu song song

## 2. Đầu ra (Outputs):
- `sout`: Dữ liệu nối tiếp ra (MSB trước)

## 3. Hoạt động / Logic mong muốn:
- `load = 1` thì nạp `din` vào thanh ghi nội bộ.
- Ngược lại dịch trái 1 bit mỗi chu kỳ, `sout = reg[7]`.

## Prompt 29
# Module: shift_reg_universal_4bit
Thiết kế thanh ghi dịch đa năng 4-bit.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `[1:0] mode`: 00 = giữ, 01 = dịch phải, 10 = dịch trái, 11 = nạp song song
- `sl_in`, `sr_in`: Bit nối tiếp vào khi dịch trái/phải
- `[3:0] pin`: Dữ liệu nạp song song

## 2. Đầu ra (Outputs):
- `[3:0] q`: Giá trị thanh ghi

## 3. Hoạt động / Logic mong muốn:
- Mỗi cạnh lên `clk` thực hiện hành động theo `mode`.

## Prompt 30
# Module: shift_reg_bidirectional_8bit
Thiết kế thanh ghi dịch hai chiều 8-bit có tín hiệu hướng.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `en`: Cho phép dịch
- `dir`: 0 = dịch trái, 1 = dịch phải
- `sin`: Bit nối tiếp vào

## 2. Đầu ra (Outputs):
- `[7:0] q`: Giá trị thanh ghi
- `sout`: Bit bị đẩy ra

## 3. Hoạt động / Logic mong muốn:
- Dịch trái: `q <= {q[6:0], sin}`, `sout = q[7]`.
- Dịch phải: `q <= {sin, q[7:1]}`, `sout = q[0]`.

## Prompt 31
# Module: lfsr_8bit
Thiết kế thanh ghi dịch phản hồi tuyến tính (LFSR) 8-bit tạo chuỗi giả ngẫu nhiên.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `en`: Cho phép dịch
- `[7:0] seed`: Giá trị khởi tạo (khác 0)

## 2. Đầu ra (Outputs):
- `[7:0] lfsr_out`: Trạng thái hiện tại

## 3. Hoạt động / Logic mong muốn:
- Đa thức tối đại `x^8 + x^6 + x^5 + x^4 + 1`.
- `rst = 1` thì nạp `seed`; nếu `seed = 0` thì nạp `8'h01` để tránh bị kẹt.
- Chu kỳ lặp là 255 trạng thái.

## Prompt 32
# Module: gray_to_binary
Thiết kế bộ chuyển mã Gray sang nhị phân, tham số hóa độ rộng.

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] gray`: Mã Gray (WIDTH mặc định 8)

## 2. Đầu ra (Outputs):
- `[WIDTH-1:0] bin`: Mã nhị phân

## 3. Hoạt động / Logic mong muốn:
- `bin[WIDTH-1] = gray[WIDTH-1]`; `bin[i] = bin[i+1] ^ gray[i]`.
- Dùng vòng `for`.

## Prompt 33
# Module: binary_to_gray
Thiết kế bộ chuyển mã nhị phân sang Gray.

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] bin`: Mã nhị phân

## 2. Đầu ra (Outputs):
- `[WIDTH-1:0] gray`: Mã Gray

## 3. Hoạt động / Logic mong muốn:
- `gray = bin ^ (bin >> 1)`.

## Prompt 34
# Module: bin_to_bcd_8bit
Thiết kế bộ đổi nhị phân 8-bit sang BCD 3 chữ số (thuật toán Double Dabble, tổ hợp).

## 1. Đầu vào (Inputs):
- `[7:0] bin`: Số nhị phân 0–255

## 2. Đầu ra (Outputs):
- `[3:0] hundreds`, `[3:0] tens`, `[3:0] ones`: Ba chữ số BCD

## 3. Hoạt động / Logic mong muốn:
- Duyệt 8 lần: nếu nibble BCD ≥ 5 thì cộng 3, sau đó dịch trái 1 bit.
- Ví dụ `bin = 8'd199` thì ra `1, 9, 9`.

## Prompt 35
# Module: bcd_adder_digit
Thiết kế bộ cộng BCD 1 chữ số có hiệu chỉnh +6.

## 1. Đầu vào (Inputs):
- `[3:0] a`, `[3:0] b`: Hai chữ số BCD (0–9)
- `cin`: Nhớ vào

## 2. Đầu ra (Outputs):
- `[3:0] sum`: Chữ số tổng BCD
- `cout`: Nhớ ra

## 3. Hoạt động / Logic mong muốn:
- Cộng nhị phân `a + b + cin`; nếu kết quả > 9 thì cộng thêm 6 và `cout = 1`.

## Prompt 36
# Module: incrementer_8bit
Thiết kế bộ tăng 1 (incrementer) 8-bit, mạch tổ hợp.

## 1. Đầu vào (Inputs):
- `[7:0] din`: Giá trị vào
- `en`: Cho phép tăng

## 2. Đầu ra (Outputs):
- `[7:0] dout`: `din + en`
- `carry`: Cờ tràn khi `din = 8'hFF` và `en = 1`

## 3. Hoạt động / Logic mong muốn:
- `{carry, dout} = din + en`.

## Prompt 37
# Module: twos_complement_8bit
Thiết kế bộ lấy số bù 2 của số 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] din`: Giá trị vào

## 2. Đầu ra (Outputs):
- `[7:0] dout`: Số bù 2 (`-din`)
- `overflow`: 1 khi `din = 8'h80`

## 3. Hoạt động / Logic mong muốn:
- `dout = ~din + 1`.
- `8'h80` không có đối số dương biểu diễn được trong 8-bit nên báo `overflow`.

## Prompt 38
# Module: leading_zero_counter_8bit
Thiết kế bộ đếm số bit 0 đứng đầu (LZC) cho từ 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] din`: Giá trị vào

## 2. Đầu ra (Outputs):
- `[3:0] lzc`: Số bit 0 đứng đầu (0–8)
- `all_zero`: 1 khi `din = 0`

## 3. Hoạt động / Logic mong muốn:
- `din = 0` thì `lzc = 8`, `all_zero = 1`.
- `din = 8'b0001_0000` thì `lzc = 3`.

---

# PHẦN B — COMBINATIONAL LOGIC DESIGNS (39–62)

## Prompt 39
# Module: alu_8bit
Thiết kế ALU 8-bit mạch tổ hợp với 8 phép toán.

## 1. Đầu vào (Inputs):
- `[7:0] a`, `[7:0] b`: Hai toán hạng
- `[2:0] op`: Mã phép toán

## 2. Đầu ra (Outputs):
- `[7:0] result`: Kết quả
- `zero`: 1 khi `result = 0`
- `carry`: Nhớ ra của phép cộng/trừ

## 3. Hoạt động / Logic mong muốn:
- `000` ADD, `001` SUB, `010` AND, `011` OR, `100` XOR, `101` NOT a, `110` SHL a, `111` SHR a.
- `zero = (result == 8'd0)`.

## Prompt 40
# Module: alu_4bit_flags
Thiết kế ALU 4-bit đầy đủ cờ trạng thái (N, Z, C, V).

## 1. Đầu vào (Inputs):
- `[3:0] a`, `[3:0] b`: Hai toán hạng
- `[3:0] op`: Mã phép toán (ADD, SUB, AND, OR, XOR, NAND, NOR, XNOR, INC, DEC, PASS_A, PASS_B, NOT_A, NEG_A, SHL, SHR)

## 2. Đầu ra (Outputs):
- `[3:0] y`: Kết quả
- `n`, `z`, `c`, `v`: Cờ âm, zero, carry, overflow

## 3. Hoạt động / Logic mong muốn:
- Dùng `case (op)`; cờ `c` và `v` chỉ có nghĩa với phép cộng/trừ/INC/DEC.

## Prompt 41
# Module: multiplier_4x4
Thiết kế bộ nhân không dấu 4×4 mạch tổ hợp dạng mảng cộng.

## 1. Đầu vào (Inputs):
- `[3:0] a`, `[3:0] b`: Hai thừa số

## 2. Đầu ra (Outputs):
- `[7:0] p`: Tích

## 3. Hoạt động / Logic mong muốn:
- Tạo 4 tích riêng phần `pp[i] = a & {4{b[i]}}`, dịch i bit rồi cộng lại.
- Kết quả phải bằng `a * b`.

## Prompt 42
# Module: array_multiplier_8x8
Thiết kế bộ nhân mảng (Array Multiplier) 8×8 không dấu.

## 1. Đầu vào (Inputs):
- `[7:0] a`, `[7:0] b`: Hai thừa số

## 2. Đầu ra (Outputs):
- `[15:0] p`: Tích

## 3. Hoạt động / Logic mong muốn:
- Dùng `generate` tạo ma trận half/full adder, không dùng toán tử `*`.

## Prompt 43
# Module: booth_multiplier_8bit
Thiết kế bộ nhân có dấu 8-bit theo mã hóa Booth radix-4 (tổ hợp).

## 1. Đầu vào (Inputs):
- `signed [7:0] a`: Số bị nhân
- `signed [7:0] b`: Số nhân

## 2. Đầu ra (Outputs):
- `signed [15:0] p`: Tích

## 3. Hoạt động / Logic mong muốn:
- Nhóm 3 bit của `b` thành 4 digit Booth ∈ {-2, -1, 0, +1, +2}.
- Tạo 4 tích riêng phần dịch tương ứng rồi cộng lại.

## Prompt 44
# Module: divider_8bit_comb
Thiết kế bộ chia 8-bit không dấu mạch tổ hợp (restoring).

## 1. Đầu vào (Inputs):
- `[7:0] dividend`: Số bị chia
- `[7:0] divisor`: Số chia

## 2. Đầu ra (Outputs):
- `[7:0] quotient`: Thương
- `[7:0] remainder`: Số dư
- `div_by_zero`: Cờ chia cho 0

## 3. Hoạt động / Logic mong muốn:
- Unroll 8 bước restoring trong vòng `for`.
- `divisor = 0` thì `quotient = 8'hFF`, `remainder = dividend`, `div_by_zero = 1`.

## Prompt 45
# Module: abs_value_8bit
Thiết kế bộ lấy giá trị tuyệt đối số có dấu 8-bit.

## 1. Đầu vào (Inputs):
- `signed [7:0] din`: Số có dấu

## 2. Đầu ra (Outputs):
- `[7:0] dout`: Giá trị tuyệt đối
- `sat`: 1 khi `din = -128` (kết quả bị bão hòa)

## 3. Hoạt động / Logic mong muốn:
- `din < 0` thì `dout = -din`; riêng `-128` thì bão hòa về `8'h7F`.

## Prompt 46
# Module: sign_extender
Thiết kế bộ mở rộng bit (sign/zero extend) tham số hóa.

## 1. Đầu vào (Inputs):
- `[IN_W-1:0] din`: Dữ liệu vào (IN_W mặc định 8)
- `is_signed`: 1 = mở rộng dấu, 0 = mở rộng 0

## 2. Đầu ra (Outputs):
- `[OUT_W-1:0] dout`: Dữ liệu sau mở rộng (OUT_W mặc định 16)

## 3. Hoạt động / Logic mong muốn:
- `is_signed = 1` thì lặp bit `din[IN_W-1]` vào các bit cao; ngược lại điền 0.

## Prompt 47
# Module: saturating_adder_8bit
Thiết kế bộ cộng bão hòa 8-bit có dấu.

## 1. Đầu vào (Inputs):
- `signed [7:0] a`, `signed [7:0] b`: Hai toán hạng

## 2. Đầu ra (Outputs):
- `signed [7:0] sum`: Tổng đã bão hòa
- `saturated`: Cờ báo bão hòa

## 3. Hoạt động / Logic mong muốn:
- Tràn dương thì `sum = 8'h7F`; tràn âm thì `sum = 8'h80`; ngược lại `sum = a + b`.

## Prompt 48
# Module: min_max_selector
Thiết kế mạch chọn giá trị nhỏ nhất/lớn nhất trong 4 số 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] a, b, c, d`: Bốn số không dấu

## 2. Đầu ra (Outputs):
- `[7:0] min_val`: Giá trị nhỏ nhất
- `[7:0] max_val`: Giá trị lớn nhất
- `[1:0] min_idx`, `[1:0] max_idx`: Chỉ số của chúng

## 3. Hoạt động / Logic mong muốn:
- Dùng cây so sánh 2 tầng; khi bằng nhau thì ưu tiên chỉ số nhỏ hơn.

## Prompt 49
# Module: majority_voter_3
Thiết kế bộ bỏ phiếu đa số 3 ngõ vào (TMR voter), độ rộng tham số hóa.

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] a, b, c`: Ba bản sao tín hiệu

## 2. Đầu ra (Outputs):
- `[WIDTH-1:0] y`: Giá trị đa số theo từng bit
- `disagree`: 1 nếu ba ngõ vào không giống nhau hoàn toàn

## 3. Hoạt động / Logic mong muốn:
- `y = (a & b) | (b & c) | (a & c)`.
- `disagree = |(a ^ b) | |(b ^ c)`.

## Prompt 50
# Module: popcount_8bit
Thiết kế bộ đếm số bit 1 (population count) của từ 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] din`: Dữ liệu vào

## 2. Đầu ra (Outputs):
- `[3:0] count`: Số bit 1 (0–8)

## 3. Hoạt động / Logic mong muốn:
- Cài đặt bằng cây cộng: cộng cặp bit, rồi cộng cặp kết quả.
- Ví dụ `din = 8'b1011_0110` thì `count = 5`.

## Prompt 51
# Module: bit_reverser
Thiết kế mạch đảo thứ tự bit, tham số hóa độ rộng.

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] din`: Dữ liệu vào

## 2. Đầu ra (Outputs):
- `[WIDTH-1:0] dout`: Dữ liệu sau khi đảo

## 3. Hoạt động / Logic mong muốn:
- `dout[i] = din[WIDTH-1-i]`, dùng `generate for`.

## Prompt 52
# Module: thermometer_encoder
Thiết kế bộ mã hóa nhị phân sang thermometer (3→7 bit).

## 1. Đầu vào (Inputs):
- `[2:0] bin`: Giá trị nhị phân 0–7

## 2. Đầu ra (Outputs):
- `[6:0] thermo`: Mã thermometer

## 3. Hoạt động / Logic mong muốn:
- `bin = 0` thì `0000000`, `bin = 3` thì `0000111`, `bin = 7` thì `1111111`.
- `thermo[i] = (bin > i)`.

## Prompt 53
# Module: onehot_to_binary
Thiết kế bộ đổi one-hot sang nhị phân, 16 ngõ vào, có kiểm tra hợp lệ.

## 1. Đầu vào (Inputs):
- `[15:0] onehot`: Mã one-hot

## 2. Đầu ra (Outputs):
- `[3:0] bin`: Chỉ số bit 1
- `valid`: 1 khi đúng một bit bằng 1
- `error`: 1 khi có nhiều hơn một bit bằng 1

## 3. Hoạt động / Logic mong muốn:
- `onehot = 0` thì `valid = 0`, `error = 0`.
- Nhiều bit bằng 1 thì `error = 1`.

## Prompt 54
# Module: hex_to_7seg
Thiết kế bộ giải mã hex (0–F) sang LED 7 đoạn có điều khiển dấu chấm thập phân.

## 1. Đầu vào (Inputs):
- `[3:0] hex`: Giá trị hex
- `dp_in`: Bật dấu chấm
- `blank`: 1 = tắt toàn bộ LED

## 2. Đầu ra (Outputs):
- `[7:0] seg`: `{dp,g,f,e,d,c,b,a}`, tích cực mức thấp

## 3. Hoạt động / Logic mong muốn:
- `blank = 1` thì `seg = 8'hFF`.
- Ngược lại giải mã đủ 16 ký tự 0–9, A–F.

## Prompt 55
# Module: crossbar_2x2
Thiết kế công tắc chéo (crossbar) 2×2 độ rộng 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] in0`, `[7:0] in1`: Hai cổng vào
- `swap`: 0 = thẳng, 1 = hoán đổi

## 2. Đầu ra (Outputs):
- `[7:0] out0`, `[7:0] out1`: Hai cổng ra

## 3. Hoạt động / Logic mong muốn:
- `swap = 0`: `out0 = in0`, `out1 = in1`.
- `swap = 1`: `out0 = in1`, `out1 = in0`.

## Prompt 56
# Module: alu_16bit_shifter
Thiết kế ALU 16-bit tích hợp bộ dịch, có cờ `zero`, `neg`, `carry`.

## 1. Đầu vào (Inputs):
- `[15:0] a`, `[15:0] b`: Hai toán hạng
- `[3:0] op`: ADD, SUB, AND, OR, XOR, SLL, SRL, SRA, SLT, SLTU, ...
- `[3:0] shamt`: Số bit dịch

## 2. Đầu ra (Outputs):
- `[15:0] result`: Kết quả
- `zero`, `neg`, `carry`: Cờ trạng thái

## 3. Hoạt động / Logic mong muốn:
- `SLT` so sánh có dấu, `SLTU` so sánh không dấu, kết quả 0 hoặc 1.
- `SRA` giữ bit dấu.

## Prompt 57
# Module: mac_unit_comb
Thiết kế khối nhân-cộng (MAC) tổ hợp: `y = a*b + c`.

## 1. Đầu vào (Inputs):
- `[7:0] a`, `[7:0] b`: Hai thừa số không dấu
- `[15:0] c`: Số cộng thêm

## 2. Đầu ra (Outputs):
- `[16:0] y`: Kết quả
- `overflow`: Cờ tràn 16-bit

## 3. Hoạt động / Logic mong muốn:
- `y = a * b + c`; `overflow = y[16]`.

## Prompt 58
# Module: bcd_to_binary
Thiết kế bộ đổi BCD 2 chữ số sang nhị phân.

## 1. Đầu vào (Inputs):
- `[3:0] tens`, `[3:0] ones`: Hai chữ số BCD

## 2. Đầu ra (Outputs):
- `[6:0] bin`: Giá trị nhị phân 0–99
- `invalid`: 1 nếu có chữ số > 9

## 3. Hoạt động / Logic mong muốn:
- `bin = tens*10 + ones`, viết bằng dịch và cộng: `(tens<<3) + (tens<<1) + ones`.

## Prompt 59
# Module: isqrt_8bit
Thiết kế mạch tính căn bậc hai nguyên của số 8-bit (tổ hợp).

## 1. Đầu vào (Inputs):
- `[7:0] din`: Số không dấu

## 2. Đầu ra (Outputs):
- `[3:0] root`: `floor(sqrt(din))`
- `[4:0] rem`: Phần dư `din - root*root`

## 3. Hoạt động / Logic mong muốn:
- Dùng thuật toán digit-by-digit 4 bước.
- Ví dụ `din = 50` thì `root = 7`, `rem = 1`.

## Prompt 60
# Module: logic_unit_configurable
Thiết kế khối logic cấu hình được bằng bảng chân trị 4-bit (LUT2).

## 1. Đầu vào (Inputs):
- `[WIDTH-1:0] a`, `[WIDTH-1:0] b`: Hai toán hạng
- `[3:0] truth`: Bảng chân trị cho hàm 2 biến

## 2. Đầu ra (Outputs):
- `[WIDTH-1:0] y`: Kết quả từng bit

## 3. Hoạt động / Logic mong muốn:
- Với mỗi bit i: `y[i] = truth[{a[i], b[i]}]`.
- `truth = 4'b1000` thì là AND, `4'b0110` thì là XOR.

## Prompt 61
# Module: address_decoder
Thiết kế bộ giải mã địa chỉ cho bản đồ bộ nhớ (memory map) của SoC nhỏ.

## 1. Đầu vào (Inputs):
- `[15:0] addr`: Địa chỉ
- `we`, `re`: Tín hiệu ghi/đọc

## 2. Đầu ra (Outputs):
- `sel_rom`, `sel_ram`, `sel_gpio`, `sel_uart`: Tín hiệu chọn vùng
- `err`: Địa chỉ không hợp lệ hoặc ghi vào ROM

## 3. Hoạt động / Logic mong muốn:
- ROM `0x0000–0x3FFF`, RAM `0x4000–0x7FFF`, GPIO `0x8000–0x80FF`, UART `0x8100–0x81FF`.
- Chỉ một `sel_*` bằng 1; chỉ kích hoạt khi `we | re`.

## Prompt 62
# Module: bit_field_extractor
Thiết kế mạch trích và chèn trường bit (bit-field extract/insert).

## 1. Đầu vào (Inputs):
- `[31:0] word`: Từ dữ liệu
- `[4:0] pos`: Vị trí bit thấp nhất của trường
- `[4:0] len`: Độ dài trường (1–32)
- `[31:0] ins_val`: Giá trị cần chèn
- `op`: 0 = trích, 1 = chèn

## 2. Đầu ra (Outputs):
- `[31:0] result`: Kết quả

## 3. Hoạt động / Logic mong muốn:
- Trích: `(word >> pos) & mask(len)`.
- Chèn: thay các bit của trường trong `word` bằng `ins_val` rồi giữ nguyên phần còn lại.

---

# PHẦN C — SEQUENTIAL LOGIC DESIGNS (63–76)

## Prompt 63
# Module: counter_up_8bit
Thiết kế bộ đếm lên 8-bit đồng bộ.

## 1. Đầu vào (Inputs):
- `clk`: Xung nhịp
- `rst`: Reset đồng bộ tích cực cao
- `en`: Cho phép đếm

## 2. Đầu ra (Outputs):
- `[7:0] count`: Giá trị đếm
- `overflow`: Xung 1 chu kỳ khi đếm từ 255 về 0

## 3. Hoạt động / Logic mong muốn:
- `rst = 1` thì `count <= 0`.
- `en = 1` thì `count <= count + 1`, tràn quay về 0.

## Prompt 64
# Module: counter_updown_load
Thiết kế bộ đếm lên/xuống 8-bit có nạp giá trị.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `en`: Cho phép đếm
- `up`: 1 = đếm lên, 0 = đếm xuống
- `load`: Nạp giá trị
- `[7:0] load_val`: Giá trị nạp

## 2. Đầu ra (Outputs):
- `[7:0] count`: Giá trị đếm
- `max_tick`, `min_tick`: Báo đạt 255 hoặc 0

## 3. Hoạt động / Logic mong muốn:
- Thứ tự ưu tiên: `rst` > `load` > `en`.

## Prompt 65
# Module: counter_mod_n
Thiết kế bộ đếm modulo N tham số hóa.

## 1. Đầu vào (Inputs):
- `clk`, `rst`, `en`: Xung nhịp, reset đồng bộ, cho phép

## 2. Đầu ra (Outputs):
- `[$clog2(N)-1:0] count`: Giá trị đếm 0..N-1
- `tc`: Terminal count, bằng 1 khi `count = N-1`

## 3. Hoạt động / Logic mong muốn:
- `parameter N = 10`.
- Khi `en = 1` và `count = N-1` thì `count <= 0`.

## Prompt 66
# Module: bcd_counter_2digit
Thiết kế bộ đếm BCD 2 chữ số (00–99).

## 1. Đầu vào (Inputs):
- `clk`, `rst`, `en`: Xung nhịp, reset đồng bộ, cho phép

## 2. Đầu ra (Outputs):
- `[3:0] tens`, `[3:0] ones`: Hai chữ số BCD
- `carry`: Xung khi đếm từ 99 về 00

## 3. Hoạt động / Logic mong muốn:
- `ones` đếm 0–9, khi tràn thì `tens` tăng 1; `tens = 9` và `ones = 9` thì quay về `00`.

## Prompt 67
# Module: ring_counter_8bit
Thiết kế bộ đếm vòng (ring counter) 8-bit.

## 1. Đầu vào (Inputs):
- `clk`, `rst`, `en`: Xung nhịp, reset đồng bộ, cho phép

## 2. Đầu ra (Outputs):
- `[7:0] q`: Trạng thái one-hot

## 3. Hoạt động / Logic mong muốn:
- `rst = 1` thì `q <= 8'b0000_0001`.
- `en = 1` thì `q <= {q[6:0], q[7]}`.

## Prompt 68
# Module: johnson_counter_8bit
Thiết kế bộ đếm Johnson 8-bit (twisted ring).

## 1. Đầu vào (Inputs):
- `clk`, `rst`, `en`: Xung nhịp, reset đồng bộ, cho phép

## 2. Đầu ra (Outputs):
- `[7:0] q`: Trạng thái Johnson
- `[3:0] state_idx`: Chỉ số trạng thái 0–15 (giải mã từ `q`)

## 3. Hoạt động / Logic mong muốn:
- `rst = 1` thì `q <= 0`.
- `en = 1` thì `q <= {q[6:0], ~q[7]}`; chu kỳ gồm 16 trạng thái.

## Prompt 69
# Module: programmable_timer
Thiết kế bộ định thời lập trình được, hỗ trợ chế độ one-shot và periodic.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `start`: Xung bắt đầu
- `mode`: 0 = one-shot, 1 = periodic
- `[15:0] period`: Số chu kỳ clock cần đếm

## 2. Đầu ra (Outputs):
- `busy`: Đang chạy
- `timeout`: Xung 1 chu kỳ khi hết thời gian

## 3. Hoạt động / Logic mong muốn:
- Khi `start`, nạp bộ đếm bằng `period` và đếm xuống.
- Về 0 thì phát `timeout`; one-shot thì dừng, periodic thì nạp lại và tiếp tục.

## Prompt 70
# Module: watchdog_timer
Thiết kế watchdog timer đồng bộ.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `en`: Bật watchdog
- `kick`: Xung "đá" để reset bộ đếm
- `[15:0] limit`: Ngưỡng timeout

## 2. Đầu ra (Outputs):
- `wdt_reset`: Giữ ở mức 1 khi hết ngưỡng mà không có `kick`

## 3. Hoạt động / Logic mong muốn:
- Bộ đếm tăng mỗi chu kỳ khi `en = 1`; `kick = 1` thì về 0.
- Khi `count >= limit` thì `wdt_reset <= 1` và chốt đến khi `rst`.

## Prompt 71
# Module: fsm_traffic_light
Thiết kế FSM đèn giao thông ngã tư 2 hướng (Moore).

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `tick`: Xung 1 giây từ bộ chia ngoài

## 2. Đầu ra (Outputs):
- `[2:0] light_ns`, `[2:0] light_ew`: `{R,Y,G}` cho hướng Bắc-Nam và Đông-Tây

## 3. Hoạt động / Logic mong muốn:
- Chu trình: NS xanh 30s, NS vàng 5s, EW xanh 30s, EW vàng 5s.
- Dùng `enum`/`localparam` cho trạng thái và đếm thời gian bằng `tick`.

## Prompt 72
# Module: fsm_seq_detector_1011
Thiết kế FSM phát hiện chuỗi bit `1011` có chồng lấn (overlapping), kiểu Mealy.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `din`: Bit nối tiếp vào

## 2. Đầu ra (Outputs):
- `detected`: Xung 1 khi phát hiện chuỗi

## 3. Hoạt động / Logic mong muốn:
- Các trạng thái: IDLE, S1, S10, S101.
- Ví dụ `1011011` phát hiện hai lần do chồng lấn.

## Prompt 73
# Module: fsm_vending_machine
Thiết kế FSM máy bán hàng tự động (giá 15 đồng, nhận xu 5 và 10).

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `coin5`, `coin10`: Xung khi bỏ xu 5 hoặc 10

## 2. Đầu ra (Outputs):
- `dispense`: Xuất sản phẩm
- `change5`: Trả lại xu 5

## 3. Hoạt động / Logic mong muốn:
- Các trạng thái: 0, 5, 10.
- Đủ 15 thì `dispense = 1`; tổng 20 (10+10 từ trạng thái 10) thì `dispense = 1` và `change5 = 1`.
- Sau đó về trạng thái 0.

## Prompt 74
# Module: debouncer
Thiết kế mạch chống dội phím (debouncer) cho nút nhấn cơ học.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `btn_in`: Tín hiệu nút nhấn thô, bất đồng bộ

## 2. Đầu ra (Outputs):
- `btn_out`: Tín hiệu đã lọc
- `press_pulse`: Xung 1 chu kỳ ở cạnh nhấn

## 3. Hoạt động / Logic mong muốn:
- Đồng bộ `btn_in` qua 2 flip-flop.
- Chỉ đổi `btn_out` khi tín hiệu ổn định liên tục `STABLE_CYCLES` chu kỳ (`parameter`, mặc định 20 ms ở 50 MHz).

## Prompt 75
# Module: pwm_generator_16bit
Thiết kế bộ tạo PWM 16-bit có bộ chia tần (prescaler) và chọn cực tính.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ tích cực cao
- `en`: Cho phép
- `[15:0] duty`: Chu kỳ nhiệm vụ
- `[15:0] period`: Chu kỳ PWM
- `[7:0] prescale`: Hệ số chia xung
- `polarity`: 0 = tích cực cao, 1 = tích cực thấp

## 2. Đầu ra (Outputs):
- `pwm_out`: Tín hiệu PWM

## 3. Hoạt động / Logic mong muốn:
- Bộ đếm tăng mỗi `prescale+1` chu kỳ `clk`, quay về 0 khi đạt `period`.
- `counter < duty` thì `pwm_out = ~polarity`, ngược lại `= polarity`.
- `rst = 1` thì `counter <= 0` và `pwm_out` về mức không tích cực.

## Prompt 76
# Module: pwm_complementary_deadtime
Thiết kế bộ tạo PWM bổ sung (complementary) có thời gian chết (dead-time) cho cầu H.

## 1. Đầu vào (Inputs):
- `clk`, `rst`, `en`: Xung nhịp, reset đồng bộ tích cực cao, cho phép
- `[7:0] duty`: Chu kỳ nhiệm vụ
- `[3:0] dead_time`: Số chu kỳ clock chết

## 2. Đầu ra (Outputs):
- `pwm_high`, `pwm_low`: Hai tín hiệu bổ sung

## 3. Hoạt động / Logic mong muốn:
- Bộ đếm 8-bit đếm 0–255; `pwm_raw = (counter < duty)`.
- `pwm_high` chỉ lên 1 sau `dead_time` chu kỳ kể từ khi `pwm_raw` lên; `pwm_low` chỉ lên 1 sau `dead_time` chu kỳ kể từ khi `pwm_raw` xuống.
- Hai tín hiệu không bao giờ cùng bằng 1.

---

# PHẦN D — MEMORY COMPONENTS (77–82)

## Prompt 77
# Module: sync_fifo
Thiết kế FIFO đồng bộ đơn khối đồng hồ, tham số hóa độ rộng và độ sâu.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `wr_en`, `rd_en`: Cho phép ghi/đọc
- `[DATA_W-1:0] din`: Dữ liệu ghi

## 2. Đầu ra (Outputs):
- `[DATA_W-1:0] dout`: Dữ liệu đọc
- `full`, `empty`: Cờ đầy/rỗng
- `[$clog2(DEPTH):0] level`: Số phần tử hiện có

## 3. Hoạt động / Logic mong muốn:
- `DATA_W = 8`, `DEPTH = 16`; dùng con trỏ ghi/đọc và bộ nhớ nội bộ.
- Không ghi khi `full`, không đọc khi `empty`.
- Ghi và đọc đồng thời khi không đầy/rỗng thì `level` giữ nguyên.

## Prompt 78
# Module: ram_single_port
Thiết kế RAM đồng bộ một cổng 256×8.

## 1. Đầu vào (Inputs):
- `clk`: Xung nhịp
- `we`: Cho phép ghi
- `[7:0] addr`: Địa chỉ
- `[7:0] din`: Dữ liệu ghi

## 2. Đầu ra (Outputs):
- `[7:0] dout`: Dữ liệu đọc (đồng bộ, trễ 1 chu kỳ)

## 3. Hoạt động / Logic mong muốn:
- `we = 1` thì `mem[addr] <= din`.
- `dout <= mem[addr]` mỗi cạnh lên (chế độ read-first).

## Prompt 79
# Module: ram_dual_port
Thiết kế RAM hai cổng thật (one write port, one read port) 256×8.

## 1. Đầu vào (Inputs):
- `clk`: Xung nhịp chung
- `we`: Cho phép ghi
- `[7:0] waddr`, `[7:0] raddr`: Địa chỉ ghi/đọc
- `[7:0] din`: Dữ liệu ghi

## 2. Đầu ra (Outputs):
- `[7:0] dout`: Dữ liệu đọc

## 3. Hoạt động / Logic mong muốn:
- Ghi và đọc độc lập cùng chu kỳ.
- Nếu `waddr == raddr` khi ghi, `dout` trả về dữ liệu mới (write-through).

## Prompt 80
# Module: rom_lookup
Thiết kế ROM đồng bộ 64×8 chứa bảng sin 1/4 chu kỳ, nạp từ file hex.

## 1. Đầu vào (Inputs):
- `clk`: Xung nhịp
- `[5:0] addr`: Địa chỉ

## 2. Đầu ra (Outputs):
- `[7:0] data`: Dữ liệu ROM

## 3. Hoạt động / Logic mong muốn:
- Dùng `$readmemh("sine_table.hex", rom)` trong `initial`.
- `data <= rom[addr]` mỗi cạnh lên `clk`.

## Prompt 81
# Module: register_file_8x8
Thiết kế tập thanh ghi 8 thanh ghi × 8-bit, 2 cổng đọc và 1 cổng ghi.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `we`: Cho phép ghi
- `[2:0] waddr`: Địa chỉ ghi
- `[7:0] wdata`: Dữ liệu ghi
- `[2:0] raddr1`, `[2:0] raddr2`: Địa chỉ đọc

## 2. Đầu ra (Outputs):
- `[7:0] rdata1`, `[7:0] rdata2`: Dữ liệu đọc (tổ hợp)

## 3. Hoạt động / Logic mong muốn:
- `rst = 1` thì xóa tất cả về 0.
- Thanh ghi 0 luôn bằng 0 (hardwired zero, giống RISC-V `x0`).

## Prompt 82
# Module: lifo_stack
Thiết kế ngăn xếp (LIFO) đồng bộ 16×8.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `push`, `pop`: Yêu cầu đẩy/lấy
- `[7:0] din`: Dữ liệu đẩy

## 2. Đầu ra (Outputs):
- `[7:0] dout`: Phần tử trên đỉnh
- `full`, `empty`: Cờ đầy/rỗng
- `overflow`, `underflow`: Xung báo lỗi khi đẩy vào ngăn đầy hoặc lấy từ ngăn rỗng

## 3. Hoạt động / Logic mong muốn:
- Con trỏ ngăn xếp `sp` tăng khi `push`, giảm khi `pop`.
- `push` và `pop` cùng lúc thì thay phần tử đỉnh, `sp` giữ nguyên.

---

# PHẦN E — PERIPHERAL INTERFACES (83–85)

## Prompt 83
# Module: gpio_port_8bit
Thiết kế cổng GPIO 8-bit có thanh ghi hướng, ghi và đọc, truy cập qua bus đơn giản.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `[1:0] addr`: 00 = DIR, 01 = OUT, 10 = IN (chỉ đọc)
- `we`: Cho phép ghi
- `[7:0] wdata`: Dữ liệu ghi
- `[7:0] pin_in`: Giá trị đọc từ chân vật lý

## 2. Đầu ra (Outputs):
- `[7:0] rdata`: Dữ liệu đọc
- `[7:0] pin_out`: Giá trị đưa ra chân
- `[7:0] pin_oe`: Cho phép xuất từng chân (output enable)

## 3. Hoạt động / Logic mong muốn:
- `DIR[i] = 1` thì chân i là ngõ ra: `pin_oe[i] = 1`, `pin_out[i] = OUT[i]`.
- Thanh ghi `IN` lấy mẫu `pin_in` qua 2 flip-flop đồng bộ hóa.

## Prompt 84
# Module: gpio_input_filter
Thiết kế bộ lọc ngõ vào GPIO 8-bit có phát hiện cạnh.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `[7:0] pin_in`: Ngõ vào thô, bất đồng bộ
- `[7:0] rise_en`, `[7:0] fall_en`: Mặt nạ cho phép cạnh lên/xuống

## 2. Đầu ra (Outputs):
- `[7:0] pin_sync`: Ngõ vào đã đồng bộ
- `[7:0] edge_pulse`: Xung 1 chu kỳ khi có cạnh được cho phép

## 3. Hoạt động / Logic mong muốn:
- Đồng bộ qua 2 flip-flop, lưu giá trị trước đó để so sánh.
- `edge_pulse = (rise & rise_en) | (fall & fall_en)`.

## Prompt 85
# Module: interrupt_controller_4
Thiết kế bộ điều khiển ngắt 4 nguồn có mặt nạ và ưu tiên.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `[3:0] irq_in`: Yêu cầu ngắt từ 4 nguồn
- `[3:0] mask`: 1 = cho phép ngắt nguồn đó
- `ack`: Xung xác nhận từ CPU

## 2. Đầu ra (Outputs):
- `irq_out`: Báo ngắt tới CPU
- `[1:0] irq_id`: Nguồn có ưu tiên cao nhất đang chờ
- `[3:0] pending`: Trạng thái ngắt đang chờ

## 3. Hoạt động / Logic mong muốn:
- `pending` chốt lại khi `irq_in` có cạnh lên, chỉ xét các bit được mask.
- Nguồn 0 có ưu tiên cao nhất.
- `ack = 1` thì xóa bit đang phục vụ khỏi `pending`.

---

# PHẦN F — COMMUNICATION INTERFACES (86–89)

## Prompt 86
# Module: uart_tx
Thiết kế bộ phát UART (8N1) có bộ tạo baud rate tích hợp.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ tích cực cao
- `tx_start`: Xung bắt đầu truyền
- `[7:0] tx_data`: Byte cần gửi

## 2. Đầu ra (Outputs):
- `tx`: Đường truyền nối tiếp (idle = 1)
- `busy`: Đang truyền
- `done`: Xung 1 chu kỳ khi gửi xong

## 3. Hoạt động / Logic mong muốn:
- `parameter CLK_FREQ = 50_000_000`, `BAUD = 115200`.
- Khung: 1 start bit (0), 8 data bit (LSB trước), 1 stop bit (1).
- FSM: IDLE, START, DATA, STOP; bỏ qua `tx_start` khi `busy = 1`.

## Prompt 87
# Module: uart_rx
Thiết kế bộ thu UART (8N1) lấy mẫu quá mức 16 lần.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ tích cực cao
- `rx`: Đường nhận nối tiếp (bất đồng bộ)

## 2. Đầu ra (Outputs):
- `[7:0] rx_data`: Byte nhận được
- `rx_valid`: Xung 1 chu kỳ khi nhận xong
- `frame_err`: 1 nếu stop bit không bằng 1

## 3. Hoạt động / Logic mong muốn:
- Đồng bộ `rx` qua 2 flip-flop.
- Phát hiện cạnh xuống của start bit, chờ 8 mẫu để vào giữa bit, sau đó lấy mẫu mỗi 16 mẫu.

## Prompt 88
# Module: spi_master
Thiết kế SPI master chế độ 0 (CPOL = 0, CPHA = 0), 8-bit mỗi giao dịch.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `start`: Xung bắt đầu truyền
- `[7:0] mosi_data`: Byte cần gửi
- `miso`: Dữ liệu từ slave

## 2. Đầu ra (Outputs):
- `sclk`: Xung nhịp SPI
- `mosi`: Dữ liệu tới slave
- `cs_n`: Chọn slave, tích cực thấp
- `[7:0] miso_data`: Byte nhận được
- `busy`, `done`: Trạng thái giao dịch

## 3. Hoạt động / Logic mong muốn:
- `sclk` = `clk` chia theo `parameter CLK_DIV`.
- Gửi MSB trước; `mosi` đổi ở cạnh xuống, `miso` lấy mẫu ở cạnh lên của `sclk`.
- `cs_n = 0` trong suốt giao dịch.

## Prompt 89
# Module: i2c_master_write
Thiết kế I2C master chỉ hỗ trợ ghi 1 byte tới slave 7-bit.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `start`: Xung bắt đầu giao dịch
- `[6:0] slave_addr`: Địa chỉ slave
- `[7:0] wdata`: Byte cần ghi

## 2. Đầu ra (Outputs):
- `scl`: Đường clock I2C (open-drain: ngõ ra `scl_oe`)
- `sda_out`, `sda_oe`, `sda_in`: Điều khiển và đọc đường SDA
- `busy`, `done`
- `ack_err`: 1 nếu slave không ACK

## 3. Hoạt động / Logic mong muốn:
- Trình tự: START, 7 bit địa chỉ + bit W (0), chờ ACK, 8 bit dữ liệu, chờ ACK, STOP.
- Đường truyền chỉ kéo xuống 0 hoặc thả nổi (open-drain), không bao giờ kéo lên 1 trực tiếp.

---

# PHẦN G — SECURITY AND CRYPTO BLOCKS (90–93)

## Prompt 90
# Module: sbox_4bit
Thiết kế S-box 4-bit (bảng thay thế phi tuyến) dạng tổ hợp và bảng nghịch đảo.

## 1. Đầu vào (Inputs):
- `[3:0] din`: Dữ liệu vào
- `inv`: 0 = S-box thuận, 1 = S-box nghịch

## 2. Đầu ra (Outputs):
- `[3:0] dout`: Dữ liệu sau thay thế

## 3. Hoạt động / Logic mong muốn:
- Dùng bảng của PRESENT: `C,5,6,B,9,0,A,D,3,E,F,8,4,7,1,2`.
- Bảng nghịch phải thỏa `inv_sbox(sbox(x)) = x` với mọi x.

## Prompt 91
# Module: key_permutation
Thiết kế khối hoán vị khóa (P-box) 16-bit và khối rút trích khóa con.

## 1. Đầu vào (Inputs):
- `[15:0] key_in`: Khóa vào

## 2. Đầu ra (Outputs):
- `[15:0] key_perm`: Khóa sau hoán vị
- `[7:0] subkey`: Khóa con 8-bit

## 3. Hoạt động / Logic mong muốn:
- Hoán vị cố định: `key_perm[i] = key_in[P[i]]` với bảng P tự chọn (từ phép hoán vị toàn phần của 16 bit).
- `subkey = key_perm[15:8] ^ key_perm[7:0]`.

## Prompt 92
# Module: feistel_round
Thiết kế 1 vòng Feistel 16-bit (khối 8+8) với hàm F dùng S-box và XOR khóa.

## 1. Đầu vào (Inputs):
- `[7:0] left`, `[7:0] right`: Hai nửa khối
- `[7:0] round_key`: Khóa vòng

## 2. Đầu ra (Outputs):
- `[7:0] left_out`, `[7:0] right_out`: Hai nửa sau vòng

## 3. Hoạt động / Logic mong muốn:
- `F(x) = sbox(x ^ round_key)` áp dụng cho từng nibble, rồi xoay trái 1 bit.
- `left_out = right`, `right_out = left ^ F(right)`.

## Prompt 93
# Module: lfsr_stream_cipher
Thiết kế mã dòng (stream cipher) đơn giản dùng LFSR 16-bit XOR với dữ liệu.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `load_key`: Nạp khóa
- `[15:0] key`: Khóa (khác 0)
- `en`: Cho phép mã hóa/giải mã
- `din`: Bit dữ liệu vào

## 2. Đầu ra (Outputs):
- `dout`: Bit sau XOR với keystream
- `valid`: 1 khi `en = 1`

## 3. Hoạt động / Logic mong muốn:
- Đa thức `x^16 + x^14 + x^13 + x^11 + 1`.
- `dout = din ^ lfsr[0]`; mã hóa hai lần với cùng khóa phải khôi phục dữ liệu gốc.

---

# PHẦN H — CLOCK AND POWER MANAGEMENT UNITS (94–97)

## Prompt 94
# Module: clock_divider_even
Thiết kế bộ chia xung số với hệ số chẵn, độ rỗng 50%.

## 1. Đầu vào (Inputs):
- `clk_in`: Xung nhịp vào
- `rst`: Reset đồng bộ tích cực cao
- `[7:0] div`: Hệ số chia chẵn (2, 4, 6, ...)

## 2. Đầu ra (Outputs):
- `clk_out`: Xung nhịp ra, tần số = `f_in / div`

## 3. Hoạt động / Logic mong muốn:
- Bộ đếm đếm đến `div/2 - 1` thì đảo `clk_out`.
- `rst = 1` thì `clk_out <= 0`, bộ đếm về 0.

## Prompt 95
# Module: clock_enable_generator
Thiết kế bộ tạo xung clock enable (tick) thay cho clock chia để tránh đa miền xung.

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `[15:0] div`: Chu kỳ tick tính theo số chu kỳ `clk`

## 2. Đầu ra (Outputs):
- `tick`: Xung rộng 1 chu kỳ `clk`, lặp mỗi `div` chu kỳ

## 3. Hoạt động / Logic mong muốn:
- Bộ đếm đếm đến `div-1` thì phát `tick` và về 0.
- Mọi khối phía sau dùng `if (tick)` trên cùng `clk`.

## Prompt 96
# Module: clock_divider_odd_50duty
Thiết kế bộ chia xung hệ số lẻ N có độ rỗng 50%.

## 1. Đầu vào (Inputs):
- `clk_in`, `rst`: Xung nhịp vào và reset đồng bộ

## 2. Đầu ra (Outputs):
- `clk_out`: Xung nhịp ra, tần số = `f_in / N`

## 3. Hoạt động / Logic mong muốn:
- `parameter N = 5` (số lẻ).
- Tạo hai xung chia lẻ, một xung dùng cạnh lên, một xung dùng cạnh xuống của `clk_in`, rồi `clk_out = clk_pos | clk_neg` (hoặc `&` tùy cấu trúc) để được 50% duty.

## Prompt 97
# Module: clock_gating_cell
Thiết kế khối clock gating dùng latch kiểu ICG để giảm công suất động.

## 1. Đầu vào (Inputs):
- `clk`: Xung nhịp chính
- `rst`: Reset đồng bộ tích cực cao
- `en`: Tín hiệu cho phép hoạt động

## 2. Đầu ra (Outputs):
- `gclk`: Xung nhịp đã qua cổng
- `active`: 1 khi `gclk` đang chạy

## 3. Hoạt động / Logic mong muốn:
- Latch trong suốt khi `clk = 0` để chốt `en`; `gclk = clk & en_latched` nhằm tránh xung rác (glitch).
- Có thêm bộ đếm không hoạt động `IDLE_CYCLES`: nếu `en = 0` liên tục thì chuyển sang chế độ tắt xung.

---

# PHẦN I — ERROR HANDLING AND FAULT TOLERANCE MODULES (98–100)

## Prompt 98
# Module: parity_checker
Thiết kế bộ tạo và kiểm tra bit chẵn lẻ (Parity) cho từ 8-bit.

## 1. Đầu vào (Inputs):
- `[7:0] data`: Dữ liệu
- `parity_in`: Bit parity nhận được
- `mode`: 0 = parity chẵn, 1 = parity lẻ

## 2. Đầu ra (Outputs):
- `parity_gen`: Bit parity cần gắn thêm
- `error`: 1 nếu `parity_in` không khớp với `parity_gen`

## 3. Hoạt động / Logic mong muốn:
- Parity chẵn: `parity_gen = ^data`; parity lẻ: `parity_gen = ~(^data)`.
- `error = (parity_in != parity_gen)`.

## Prompt 99
# Module: crc8_serial
Thiết kế bộ tính CRC-8 nối tiếp theo từng bit, đa thức `x^8 + x^2 + x + 1` (0x07).

## 1. Đầu vào (Inputs):
- `clk`, `rst`: Xung nhịp và reset đồng bộ
- `init`: Xóa CRC về giá trị đầu
- `en`: Cho phép xử lý 1 bit
- `din`: Bit dữ liệu vào

## 2. Đầu ra (Outputs):
- `[7:0] crc`: Giá trị CRC hiện tại

## 3. Hoạt động / Logic mong muốn:
- `rst` hoặc `init` thì `crc <= 8'h00`.
- Khi `en = 1`: `fb = crc[7] ^ din`, `crc <= {crc[6:0], 1'b0} ^ (fb ? 8'h07 : 8'h00)`.
- Chuỗi dữ liệu gồm cả CRC nhận được phải cho kết quả `crc = 0` nếu không có lỗi.

## Prompt 100
# Module: hamming_7_4_codec
Thiết kế bộ mã hóa/giải mã Hamming (7,4) sửa được 1 bit lỗi.

## 1. Đầu vào (Inputs):
- `[3:0] data_in`: Dữ liệu cần mã hóa
- `[6:0] code_in`: Từ mã nhận được (có thể lỗi)

## 2. Đầu ra (Outputs):
- `[6:0] code_out`: Từ mã Hamming
- `[3:0] data_out`: Dữ liệu sau khi sửa lỗi
- `[2:0] syndrome`: Hội chứng lỗi
- `err_detected`, `err_corrected`: Cờ có lỗi / đã sửa

## 3. Hoạt động / Logic mong muốn:
- Bit parity ở vị trí 1, 2, 4; `p1 = d0^d1^d3`, `p2 = d0^d2^d3`, `p3 = d1^d2^d3`.
- `syndrome` khác 0 thì lật bit tại vị trí `syndrome` trong `code_in`, rồi tách `data_out`.
- Lỗi 1 bit bất kỳ phải được sửa đúng.
