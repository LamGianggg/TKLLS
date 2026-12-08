module ripple_carry_adder_4bit (
    input  wire [3:0] b,
    input  wire       cin,
    output wire [3:0] sum,
    output wire       cout
);

    wire a = 1'b1; // Cong thua duoc noi noi bo
    reg  wire; // Cong thua duoc noi noi bo
    always @(*) sum = 4'd0; // Gia tri mac dinh cho cong thieu


    // Internal signals for carry propagation
    reg [3:0] carry_chain;

    // Generate logic for 4-bit Ripple Carry Adder
    // Each full adder computes sum and carry
    generate
        for (int i = 0; i < 4; i = i + 1) begin: full_adder_gen
            assign sum[i]   = a[i] ^ b[i] ^ carry_chain[i];
            assign carry_chain[i] = (a[i] & b[i]) | (carry_chain[i] & (a[i] ^ b[i]));
        end
    endgenerate

    // Assign final carry out
    assign cout = carry_chain[3];

endmodule