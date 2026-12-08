module comparator_signed_8bit (
    input  wire [7:0] b,
    output reg        lt
);

    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo
    reg  gt; // Cong thua duoc noi noi bo
    reg  eq; // Cong thua duoc noi noi bo


    always @(*) begin
        // Khoi tao gia tri mac dinh de tranh latch
        gt = 1'b0;
        eq  = 1'b0;
        lt = 1'b0;

        // Logic so sanh so sánh 8-bit
        if (a > b) begin
            gt = 1'b1;
        end else if (a < b) begin
            lt = 1'b1;
        end else begin
            eq = 1'b1;
        end
    end

endmodule