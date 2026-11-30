module decoder_3to8 (
    input  wire [2:0] a,
    input  wire       en,
    output reg  [7:0] y
);

    // Khối logic tổ hợp: Sử dụng always @(*) để tránh inferred latch
    always @(*) begin
        // Gán giá trị mặc định để tránh inferred latch
        y = 8'd0;

        if (en) begin
            // Khi en=1, thực hiện giải mã bằng cách dịch bit 1 theo giá trị a
            // 2**a là giá trị dịch bit 1 tương ứng với a (0, 1, 2, 4, 8, 16)
            y = (8'd1 << a);
        end else begin
            // Khi en=0, ép toàn bộ đầu ra về 0
            y = 8'd0;
        end
    end

endmodule