module barrel_rotator_8bit (
    input  wire [7:0] din,
    input  wire [2:0] shamt,
    input  wire [1:0] mode,
    output reg  [7:0] dout
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo
    wire rst_n = 1'b0; // Cong thua duoc noi noi bo


    // Khai báo các tín hiệu trung gian cho các trường hợp dịch
    reg [7:0] shift_reg;

    // Khối tuần tự: Cập nhật thanh ghi
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            shift_reg <= 8'd0;
            dout      <= 8'd0;
        end else begin
            case (mode)
                2'b00: begin
                    // Dịch logic: bit mới là din[7] và các bit cũ dịch sang phải
                    shift_reg <= {dout[6:0], din[7]};
                end
                2'b01: begin
                    // Dịch số học phải: bit mới là din[7] và các bit cũ dịch sang phải
                    shift_reg <= {dout[6:0], din[7]};
                end
                2'b10: begin
                    // Xoay trái: bit mới là din[7] và các bit cũ xoay trái
                    shift_reg <= {din[7], dout[7:1]};
                end
                2'b11: begin
                    // Xoay phải: bit mới là din[7] và các bit cũ xoay phải
                    shift_reg <= {dout[6:0], din[7]};
                end
                default: begin
                    shift_reg <= dout;
                end
            endcase
            dout <= shift_reg;
        end
    end

endmodule