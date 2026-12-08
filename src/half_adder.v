module half_adder (
    input  wire a,
    input  wire b,
    output wire sum,
    output wire carry
);

    // Half Adder logic implementation
    // Sum = A XOR B
    // Carry = A AND B
    // Using non-blocking assignment for sequential logic
    assign sum   = a ^ b;
    assign carry  = a & b;

endmodule