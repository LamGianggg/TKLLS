module shift_reg_piso (
    input  wire       rst,
    input  wire       load,
    input  wire [7:0] din,
    output reg        sout
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo


    // Thanh ghi nội bộ 8-bit
    reg [7:0] shift_reg;

    // Logic tuần tự: Nạp song song hoặc dịch nối tiếp
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            // Reset thanh ghi về 0
            shift_reg <= 8'd0;
            sout      <= 8'd0;
        end else begin
            if (load) begin
                // Chế độ nạp song song
                shift_reg <= din;
                sout      <= din;
            end else begin
                // Chế độ dịch trái nối tiếp
                // Dịch trái 1 bit, bit thấp nhất điền 0
                shift_reg <= {shift_reg[6:0], 1'b0};
                sout      <= shift_reg[7];
            end
        end
    end

endmodule