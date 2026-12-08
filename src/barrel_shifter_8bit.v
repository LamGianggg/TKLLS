module barrel_shifter_8bit (
    input  wire [7:0] din,
    input  wire [2:0] shamt,
    input  wire             dir,
    output reg  [7:0] dout
);

    // Tầng 1: Dịch 1 bit (Shift 1 bit)
    reg [7:0] shift_1;
    always @(*) begin
        if (dir) begin
            shift_1 = din >> 1;
        end else begin
            shift_1 = din << 1;
        end
    end

    // Tầng 2: Dịch 2 bit (Shift 2 bit)
    reg [7:0] shift_2;
    always @(*) begin
        if (dir) begin
            shift_2 = din >> 2;
        end else begin
            shift_2 = din << 2;
        end
    end

    // Tầng 3: Dịch 4 bit (Shift 4 bit)
    reg [7:0] shift_4;
    always @(*) begin
        if (dir) begin
            shift_4 = din >> 4;
        end else begin
            shift_4 = din << 4;
        end
    end

    // Tầng 4: Thực hiện dịch logic dựa trên shamt
    // Sử dụng toán tử dịch của Verilog: << (dịch trái) và >> (dịch phải)
    // Với bit dịch từ 0 đến 7, ta có thể sử dụng toán tử dịch trực tiếp
    // hoặc sử dụng logic chọn nhánh (case) để tránh lỗi latch.
    // Vì đây là mạch tổ hợp thuần túy, ta sử dụng gán non-blocking <=.

    always @(*) begin
        case (shamt)
            3'd0:  dout = din;
            3'd1:  dout = shift_1;
            3'd2:  dout = shift_2;
            3'd3:  dout = shift_4;
            3'd4:  dout = din >> 4;
            3'd5:  dout = din << 4;
            3'd6:  dout = din >> 5;
            3'd7:  dout = din << 5;
            default:       dout = din;
        endcase
    end

endmodule