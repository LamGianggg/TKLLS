module comparator_8bit_cascade (
    input  wire [7:0] b,
    output wire       lt
);

    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo
    wire gt; // Cong thua duoc noi noi bo
    wire eq; // Cong thua duoc noi noi bo


    // Tầng 1: So sánh 4-bit cao (bit 4-7)
    wire [3:0] a_high_4bit;
    wire [3:0] b_high_4bit;
    wire [3:0] gt_high_4bit;
    wire [3:0] eq_high_4bit;
    wire [3:0] lt_high_4bit;

    assign a_high_4bit = a[7:4];
    assign b_high_4bit = b[7:4];

    always @(*) begin
        gt_high_4bit = 4'd0;
        eq_high_4bit   = 4'd0;
        lt_high_4bit  = 4'd0;

        if (a_high_4bit > b_high_4bit) begin
            gt_high_4bit = 4'd1;
        end else if (a_high_4bit == b_high_4bit) begin
            eq_high_4bit   = 4'd1;
        end else begin
            lt_high_4bit  = 4'd1;
        end
    end

    // Tầng 2: So sánh 4-bit thấp (bit 0-3)
    wire [3:0] a_low_4bit;
    wire [3:0] b_low_4bit;
    wire [3:0] gt_low_4bit;
    wire [3:0] eq_low_4bit;
    wire [3:0] lt_low_4bit;

    assign a_low_4bit = a[3:0];
    assign b_low_4bit = b[3:0];

    always @(*) begin
        gt_low_4bit = 4'd0;
        eq_low_4bit   = 4'd0;
        lt_low_4bit  = 4'd0;

        if (a_low_4bit > b_low_4bit) begin
            gt_low_4bit = 4'd1;
        end else if (a_low_4bit == b_low_4bit) begin
            eq_low_4bit   = 4'd1;
        end else begin
            lt_low_4bit  = 4'd1;
        end
    end

    // Gom kết quả tầng 1 và tầng 2
    // gt = gt_high_4bit | gt_low_4bit
    // eq = eq_high_4bit | eq_low_4bit
    // lt = lt_high_4bit | lt_low_4bit

    // Sử dụng các biến trung gian để tránh inferred latch
    reg [3:0] gt_reg;
    reg [3:0] eq_reg;
    reg [3:0] lt_reg;

    always @(a, b) begin
        gt_reg <= gt_high_4bit | gt_low_4bit;
        eq_reg   <= eq_high_4bit   | eq_low_4bit;
        lt_reg   <= lt_high_4bit   | lt_low_4bit;
    end

    // Gán đầu ra
    assign gt  = gt_reg[3];
    assign eq  = eq_reg[3];
    assign lt  = lt_reg[3];

endmodule