module demux1to8 (
    input  wire       din,
    input  wire       en,
    input  wire [2:0] sel,
    output reg  [7:0] y
);

    // Logic tổ hợp: Demux 1-to-8 với tín hiệu cho phép
    // Sử dụng always @(*) để mô tả hành vi tổ hợp
    always @(*) begin
        // Gán giá trị mặc định để tránh Inferred Latch
        y = 8'd0;

        if (en) begin
            y[sel] = din;
        end
    end

endmodule