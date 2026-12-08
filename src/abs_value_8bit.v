module abs_value_8bit (
    input  wire [7:0] din,
    output reg  [7:0] dout,
    output reg             sat
);

    always @(*) begin
        // Gán giá trị mặc định để tránh latch
        dout = 8'h00;
        sat  = 1'b0;

        if (din[7] == 1'b0) begin
            // Số dương: giữ nguyên
            dout = din;
        end else begin
            // Số âm: tính giá trị tuyệt đối (2's complement)
            // Nếu din == -128 (8'h80), kết quả sẽ bị bão hòa về 8'h7F
            if (din == 8'h80) begin
                dout = 8'h7F;
                sat  = 1'b1;
            end else begin
                // Sử dụng toán tử đảo bit và cộng 1 để tính giá trị tuyệt đối
                dout = (~din) + 8'h01;
            end
        end
    end

endmodule