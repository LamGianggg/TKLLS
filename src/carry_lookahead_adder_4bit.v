module carry_lookahead_adder_4bit (
    input  wire [3:0] b,
    input  wire       cin,
    output wire [3:0] sum,
    output wire       cout,
    output wire       gg
);

    wire [3:0] a = 1'b1; // Cong thua duoc noi noi bo
    wire pg; // Cong thua duoc noi noi bo


    // Tín hiệu trung gian cho các Generate và Propagate
    wire [3:0] g;
    wire [3:0] p;

    // Tín hiệu Carry (C) song song
    wire c1, c2, c3, c4;

    // Tính toán Generate (G) và Propagate (P)
    assign g = a & b;
    assign p = a ^ b;

    // Tính toán các Carry (C)
    assign c1 = g[0] | (p[0] & cin);
    assign c2 = g[1] | (p[1] & g[0]) | (p[1] & p[0] & cin);
    assign c3 = g[2] | (p[2] & g[1]) | (p[2] & p[1] & g[0]) | (p[2] & p[1] & p[0] & cin);
    assign c4 = g[3] | (p[3] & g[2]) | (p[3] & p[2] & g[1]) | (p[3] & p[2] & p[1] & g[0]) | (p[3] & p[2] & p[1] & p[0] & cin);

    // Tính toán tổng (Sum) và nhớ ra (Cout)
    assign sum  = p ^ {4{c4}};
    assign cout   = c4;
    assign pg     = g;
    assign gg     = g;

endmodule