module priority_encoder8to3 (
    input  wire [7:0] d,
    output reg  [2:0] y,
    output reg        valid
);

    // Khối logic tổ hợp để thực hiện mã hóa ưu tiên
    always @(*) begin
        // Gán giá trị mặc định để tránh Inferred Latch
        y   = 3'd0;
        valid = 1'b0;

        // Kiểm tra ưu tiên từ bit cao nhất (7) xuống thấp nhất (0)
        if (d[7]) begin
            y   = 3'd7;
            valid = 1'b1;
        end else if (d[6]) begin
            y   = 3'd6;
            valid = 1'b1;
        end else if (d[5]) begin
            y   = 3'd5;
            valid = 1'b1;
        end else if (d[4]) begin
            y   = 3'd4;
            valid = 1'b1;
        end else if (d[3]) begin
            y   = 3'd3;
            valid = 1'b1;
        end else if (d[2]) begin
            y   = 3'd2;
            valid = 1'b1;
        end else if (d[1]) begin
            y   = 3'd1;
            valid = 1'b1;
        end else if (d[0]) begin
            y   = 3'd0;
            valid = 1'b1;
        end else begin
            // Trường hợp d == 8'b00000000
            y   = 3'd0;
            valid = 1'b0;
        end
    end

endmodule