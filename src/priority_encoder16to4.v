module priority_encoder16to4 (
    input  wire [15:0] d,
    output reg  [3:0]   y,
    output reg                     valid
);

    // Tham số hướng ưu tiên (MSB_FIRST)
    parameter MSB_FIRST = 1;

    // Khối logic tổ hợp thực hiện mã hóa ưu tiên
    always @(*) begin
        // Gán giá trị mặc định để tránh inferred latch
        y   = 4'd0;
        valid = 1'b0;

        // Kiểm tra ưu tiên từ bit cao nhất (MSB) xuống thấp nhất (LSB)
        if (d[MSB_FIRST ? 15 : 0]) begin
            y   = MSB_FIRST ? 4'd15 : 4'd0;
            valid = 1'b1;
        end else if (d[MSB_FIRST ? 14 : 1]) begin
            y   = MSB_FIRST ? 4'd14 : 4'd1;
            valid = 1'b1;
        end else if (d[MSB_FIRST ? 13 : 2]) begin
            y   = MSB_FIRST ? 4'd13 : 4'd2;
            valid = 1'b1;
        end else if (d[MSB_FIRST ? 12 : 3]) begin
            y   = MSB_FIRST ? 4'd12 : 4'd3;
            valid = 1'b1;
        end else if (d[MSB_FIRST ? 11 : 4]) begin
            y   = MSB_FIRST ? 4'd11 : 4'd4;
            valid = 1'b1;
        end else if (d[MSB_FIRST ? 10 : 5]) begin
            y   = MSB_FIRST ? 4'd10 : 4'd5;
            valid = 1'b1;
        end else if (d[MSB_FIRST ? 9 : 6]) begin
            y   = MSB_FIRST ? 4'd9 : 4'd6;
            valid = 1'b1;
        end else if (d[MSB_FIRST ? 8 : 7]) begin
            y   = MSB_FIRST ? 4'd8 : 4'd7;
            valid = 1'b1;
        end else begin
            // Trường hợp không có yêu cầu (d == 16'h0000)
            y   = 4'd0;
            valid = 1'b0;
        end
    end

endmodule