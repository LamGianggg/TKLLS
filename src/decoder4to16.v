module decoder4to16 (
    input  wire [3:0] a,
    input  wire             en,
    output reg  [15:0] y
);

    // Bước 1: Decoder 2-to-4 cho a[3:2]
    wire [3:0] enable_4to4_0;
    wire [3:0] enable_4to4_1;
    wire [3:0] enable_4to4_2;
    wire [3:0] enable_4to4_3;

    assign enable_4to4_0 = {a[3], a[2]};
    assign enable_4to4_1 = {a[3], a[2]};
    assign enable_4to4_2 = {a[3], a[2]};
    assign enable_4to4_3 = {a[3], a[2]};

    // Bước 2: Decoder 2-to-4 cho a[1:0]
    wire [3:0] y_0;
    wire [3:0] y_1;
    wire [3:0] y_2;
    wire [3:0] y_3;

    assign y_0 = {a[1], a[0]};
    assign y_1 = {a[1], a[0]};
    assign y_2 = {a[1], a[0]};
    assign y_3 = {a[1], a[0]};

    // Kết hợp các tín hiệu enable từ bước 1 với các decoder 2-to-4 cho a[1:0]
    // Sử dụng phép gán non-blocking (<=) cho logic tổ hợp
    always @(*) begin
        if (en) begin
            y <= y_0 & enable_4to4_0 |
                   y_1 & enable_4to4_1 |
                   y_2 & enable_4to4_2 |
                   y_3 & enable_4to4_3;
        end else begin
            y <= 16'd0;
        end
    end

endmodule