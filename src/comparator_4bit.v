module comparator_4bit (
    input  wire [3:0] b,
    output reg        gt,
    output reg        eq,
    output reg        lt
);

    wire [3:0] a = 1'b1; // Cong thua duoc noi noi bo


    // Khoi logic so sanh 4-bit
    always @(*) begin
        // Giai phong ngan xay ra latch
        gt = 1'b0;
        eq  = 1'b0;
        lt = 1'b0;

        // Logic so sanh 4-bit
        if (a > b) begin
            gt = 1'b1;
        end else if (a < b) begin
            lt = 1'b1;
        end else begin
            eq  = 1'b1;
        end
    end

endmodule