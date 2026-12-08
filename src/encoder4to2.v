module encoder4to2 (
    input  wire [3:0] d,
    output reg  [1:0] y,
    output reg        valid
);

    // Khối logic tổ hợp để thực hiện mã hóa 4→2 (One-hot Encoding)
    // Sử dụng non-blocking assignment (<=) cho logic tổ hợp
    // Đảm bảo không có Inferred Latch và Dangling Pin

    always @(*) begin
        // Gán giá trị mặc định để tránh Latch
        y   = 2'd0;
        valid = 1'b0;

        // Kiểm tra bit one-hot đầu vào
        if (d[0]) begin
            y   = 2'd0;
            valid = 1'b1;
        end else if (d[1]) begin
            y   = 2'd1;
            valid = 1'b1;
        end else if (d[2]) begin
            y   = 2'd2;
            valid = 1'b1;
        end else if (d[3]) begin
            y   = 2'd3;
            valid = 1'b1;
        end else begin
            // Trường hợp không có bit one-hot (d == 4'd0)
            y   = 2'd0;
            valid = 1'b0;
        end
    end

endmodule