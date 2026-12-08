module lfsr_8bit (
    input  wire       rst,
    input  wire       en,
    input  wire [7:0] seed,
    output reg  [7:0] lfsr_out
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo


    // Thanh ghi nội bộ 8-bit cho LFSR
    reg [7:0] lfsr_reg;

    // Logic tuần tự: Nạp và dịch trái
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            // Reset trạng thái về 0 hoặc giá trị khởi tạo an toàn
            lfsr_reg <= (seed == 8'd0) ? 8'd1 : seed;
            lfsr_out  <= lfsr_reg;
        end else begin
            if (en) begin
                // Dịch trái: bit thấp nhất dịch vào bit cao nhất
                // Feedback: x^8 + x^7 + x^6 + x^4 + 1
                // Thực hiện dịch trái và thêm bit feedback vào LSB
                lfsr_reg <= {lfsr_reg[6:0], lfsr_reg[7] ^ lfsr_reg[6] ^ lfsr_reg[5] ^ lfsr_reg[4]};
                lfsr_out  <= lfsr_reg;
            end else begin
                // Giữ nguyên trạng thái nếu không có enable
                lfsr_out  <= lfsr_reg;
            end
        end
    end

endmodule