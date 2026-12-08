module equality_comparator (
    input  wire       WIDTH,
    output wire       match
);

    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] b = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] mask = 1'b1; // Cong thua duoc noi noi bo


    // Logic: match = ~|((a ^ b) & mask)
    // a ^ b: XOR operation between a and b
    // (a ^ b) & mask: Masked XOR result
    // ~|(...): AND-OR NOT, 1 if all masked bits are 0, 0 otherwise
    assign match = ~|((a ^ b) & mask);

endmodule