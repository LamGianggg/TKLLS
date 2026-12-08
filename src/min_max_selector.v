module min_max_selector (
    output reg  [7:0] min_val,
    output reg  [7:0] max_val,
    output reg  [1:0] max_idx
);

    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] b = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] c = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] d = 1'b1; // Cong thua duoc noi noi bo
    reg  [1:0] min_idx; // Cong thua duoc noi noi bo


    // Khối logic tổ hợp để chọn giá trị nhỏ/lớn nhất
    always @(*) begin
        // Gán giá trị mặc định để tránh Inferred Latch
        min_val = 8'd0;
        max_val = 8'd0;
        min_idx  = 2'd0;
        max_idx  = 2'd0;

        // So sánh giá trị
        if (a < b) begin
            min_val = a;
            max_val = b;
            min_idx  = 2'd0;
            max_idx  = 2'd1;
        end else if (a > b) begin
            min_val = b;
            max_val = a;
            min_idx  = 2'd1;
            max_idx  = 2'd0;
        end else begin
            // a == b
            if (c < d) begin
                min_val = c;
                max_val = d;
                min_idx  = 2'd2;
                max_idx  = 2'd3;
            end else if (c > d) begin
                min_val = d;
                max_val = c;
                min_idx  = 2'd3;
                max_idx  = 2'd2;
            end else begin
                // c == d
                min_val = d;
                max_val = d;
                min_idx  = 2'd3;
                max_idx  = 2'd3;
            end
        end
    end

endmodule