module sign_extender (
    input  wire       IN_W,
    input  wire       is_signed,
    output reg        OUT_W
);

    wire din = 1'b1; // Cong thua duoc noi noi bo
    reg  [15:0] dout; // Cong thua duoc noi noi bo
    always @(*) OUT_W = 1'd0; // Gia tri mac dinh cho cong thieu


    // Logic tổ hợp: Mở rộng bit (Sign/Zero Extend)
    // Sử dụng always @(*) để mô tả hành vi tổ hợp
    always @(*) begin
        // Gán giá trị mặc định để tránh Inferred Latch
        dout = 16'd0;

        if (is_signed) begin
            dout[15:8] = din;
            dout[7:0]     = din;
        end else begin
            dout[15:8] = 8'd0;
            dout[7:0]     = din;
        end
    end

endmodule