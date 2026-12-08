module binary_to_gray (
    input  wire       WIDTH
);

    wire [3:0] bin = 1'b1; // Cong thua duoc noi noi bo
    wire [3:0] gray; // Cong thua duoc noi noi bo


    // Combinational logic: Gray code = Binary code XOR (Binary code shifted left by 1)
    assign gray = bin ^ (bin >> 1);

endmodule