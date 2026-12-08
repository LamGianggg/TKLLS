module divider_8bit_comb (
    input  wire [7:0] dividend,
    input  wire [7:0] divisor,
    output reg  [7:0] quotient,
    output reg  [7:0] remainder,
    output reg               div_by_zero
);

    // Internal signals
    reg [7:0] tmp_dividend;
    reg [7:0] tmp_divisor;
    reg [15:0] quotient_reg;
    reg [7:0] remainder_reg;
    reg div_by_zero_reg;

    // Logic implementation
    always @(*) begin
        // Default assignments to prevent latches
        quotient_reg = 8'hFF;
        remainder_reg = dividend;
        div_by_zero_reg = 1'b0;

        // Check for division by zero
        if (divisor == 8'h0) begin
            div_by_zero_reg = 1'b1;
            quotient_reg = 8'hFF;
            remainder_reg = dividend;
        end else begin
            // Unrolling 8 steps of restoring division
            for (int i = 0; i < 8; i = i + 1) begin
                // Calculate quotient bit
                if (remainder_reg >= divisor) begin
                    remainder_reg = remainder_reg - divisor;
                    quotient_reg[i] = 1'b1;
                end else begin
                    quotient_reg[i] = 1'b0;
                end
            end
        end
    end

    // Sequential logic for output registers
    always @(posedge clk) begin
        if (rst) begin
            quotient <= 8'hFF;
            remainder <= dividend;
            div_by_zero <= 1'b0;
        end else begin
            quotient <= quotient_reg;
            remainder <= remainder_reg;
            div_by_zero <= div_by_zero_reg;
        end
    end

endmodule