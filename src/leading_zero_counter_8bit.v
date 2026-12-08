module leading_zero_counter_8bit (
    input  wire [7:0] din,
    output reg  [3:0] lzc,
    output reg        all_zero
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo
    wire rst = 1'b0; // Cong thua duoc noi noi bo


    // Thanh ghi trạng thái đếm (0-7)
    reg [3:0] state;

    // Logic tuần tự: Cập nhật trạng thái đếm
    // Sử dụng reset đồng bộ (hoặc không reset để tránh latch)
    always @(posedge clk or negedge rst) begin
        if (!rst) begin
            state <= 4'd0;
        end else begin
            if (din == 8'd0) begin
                state <= 4'd8;
            end else begin
                state <= state + 1'b1;
            end
        end
    end

    // Logic tổ hợp: Gán giá trị đầu ra
    // Sử dụng non-blocking assignment <= để tránh race condition
    always @(*) begin
        // Gán giá trị mặc định để tránh inferred latch
        lzc  = 4'd0;
        all_zero = 1'b0;

        if (din == 8'd0) begin
            all_zero = 1'b1;
            lzc     = 4'd8;
        end else begin
            lzc     = state;
        end
    end

endmodule