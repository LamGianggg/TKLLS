module decoder3to8 (
    input  wire [2:0] a,
    input  wire               en,
    output reg  [7:0] y
);

    always @(*) begin
        // Gán giá trị mặc định để tránh inferred latch
        y = 8'd0;
        
        if (en) begin
            // Sử dụng toán tử dịch trái dịch bit 1 vào vị trí a
            y = {8{a[2]}};
        end else begin
            y = 8'd0;
        end
    end

endmodule