`timescale 1ns/1ps

// 1. Half Adder
module half_adder (
    input  wire a,
    input  wire b,
    output wire sum,
    output wire carry
);
    assign sum   = a ^ b;
    assign carry = a & b;
endmodule

// 2. Full Adder
module full_adder (
    input  wire a,
    input  wire b,
    input  wire cin,
    output wire sum,
    output wire cout
);
    assign sum  = a ^ b ^ cin;
    assign cout = (a & b) | (b & cin) | (a & cin);
endmodule

// 3a. Ripple Carry Adder 4-bit
module ripple_carry_adder_4bit (
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire       cin,
    output wire [3:0] sum,
    output wire       cout
);
    wire [3:0] c;
    full_adder fa0 (.a(a[0]), .b(b[0]), .cin(cin),  .sum(sum[0]), .cout(c[0]));
    full_adder fa1 (.a(a[1]), .b(b[1]), .cin(c[0]), .sum(sum[1]), .cout(c[1]));
    full_adder fa2 (.a(a[2]), .b(b[2]), .cin(c[1]), .sum(sum[2]), .cout(c[2]));
    full_adder fa3 (.a(a[3]), .b(b[3]), .cin(c[2]), .sum(sum[3]), .cout(cout));
endmodule

// 3b. Ripple Carry Adder 8-bit
module ripple_carry_adder_8bit (
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire       cin,
    output wire [7:0] sum,
    output wire       cout
);
    wire c_mid;
    ripple_carry_adder_4bit rca_low  (.a(a[3:0]), .b(b[3:0]), .cin(cin),   .sum(sum[3:0]), .cout(c_mid));
    ripple_carry_adder_4bit rca_high (.a(a[7:4]), .b(b[7:4]), .cin(c_mid), .sum(sum[7:4]), .cout(cout));
endmodule

// 4. Decoder 2-to-4 with active-high enable
module decoder2to4 (
    input  wire       en,
    input  wire [1:0] in,
    output reg  [3:0] out
);
    always @(*) begin
        if (!en)
            out = 4'b0000;
        else begin
            case (in)
                2'b00: out = 4'b0001;
                2'b01: out = 4'b0010;
                2'b10: out = 4'b0100;
                2'b11: out = 4'b1000;
                default: out = 4'b0000;
            endcase
        end
    end
endmodule

// 5. Decoder 3-to-8 with active-high enable
module decoder3to8 (
    input  wire       en,
    input  wire [2:0] in,
    output reg  [7:0] out
);
    always @(*) begin
        if (!en)
            out = 8'b0000_0000;
        else
            out = 8'b0000_0001 << in;
    end
endmodule

// 6. BCD to 7-Segment (Common Anode: active-low, seg = {g,f,e,d,c,b,a})
module bcd_to_7seg_anode (
    input  wire [3:0] bcd,
    output reg  [6:0] seg
);
    always @(*) begin
        case (bcd)
            4'd0: seg = 7'b100_0000; // 0
            4'd1: seg = 7'b111_1001; // 1
            4'd2: seg = 7'b010_0100; // 2
            4'd3: seg = 7'b011_0000; // 3
            4'd4: seg = 7'b001_1001; // 4
            4'd5: seg = 7'b001_0010; // 5
            4'd6: seg = 7'b000_0010; // 6
            4'd7: seg = 7'b111_1000; // 7
            4'd8: seg = 7'b000_0000; // 8
            4'd9: seg = 7'b001_0000; // 9
            default: seg = 7'b111_1111; // Blank for invalid BCD (10..15)
        endcase
    end
endmodule

// 7. Priority Encoder 8-to-3 (MSB in[7] highest priority, active-high enable)
module priority_encoder8to3 (
    input  wire       en,
    input  wire [7:0] in,
    output reg  [2:0] out,
    output reg        valid
);
    always @(*) begin
        if (!en) begin
            out   = 3'b000;
            valid = 1'b0;
        end else begin
            valid = 1'b1;
            if      (in[7]) out = 3'd7;
            else if (in[6]) out = 3'd6;
            else if (in[5]) out = 3'd5;
            else if (in[4]) out = 3'd4;
            else if (in[3]) out = 3'd3;
            else if (in[2]) out = 3'd2;
            else if (in[1]) out = 3'd1;
            else if (in[0]) out = 3'd0;
            else begin
                out   = 3'd0;
                valid = 1'b0;
            end
        end
    end
endmodule

// 8a. MUX 4-to-1
module mux4to1 (
    input  wire [3:0] in,
    input  wire [1:0] sel,
    output wire       out
);
    assign out = in[sel];
endmodule

// 8b. DEMUX 1-to-4 with active-high enable
module demux1to4 (
    input  wire       en,
    input  wire       in,
    input  wire [1:0] sel,
    output reg  [3:0] out
);
    always @(*) begin
        out = 4'b0000;
        if (en)
            out[sel] = in;
    end
endmodule

// 9. Parity Checker 8-bit (odd_mode=0: even parity, odd_mode=1: odd parity)
module parity_checker_8bit (
    input  wire [7:0] data_in,
    input  wire       parity_bit,
    input  wire       odd_mode,
    output wire       gen_parity,
    output wire       error
);
    wire xor_all = ^data_in;
    assign gen_parity = odd_mode ? ~xor_all : xor_all;
    assign error      = (gen_parity != parity_bit);
endmodule

// 10. SBOX 4-bit (PRESENT cipher 4-bit S-box)
module sbox_4bit (
    input  wire [3:0] in,
    output reg  [3:0] out
);
    always @(*) begin
        case (in)
            4'h0: out = 4'hC;
            4'h1: out = 4'h5;
            4'h2: out = 4'h6;
            4'h3: out = 4'hB;
            4'h4: out = 4'h9;
            4'h5: out = 4'h0;
            4'h6: out = 4'hA;
            4'h7: out = 4'hD;
            4'h8: out = 4'h3;
            4'h9: out = 4'hE;
            4'hA: out = 4'hF;
            4'hB: out = 4'h8;
            4'hC: out = 4'h4;
            4'hD: out = 4'h7;
            4'hE: out = 4'h1;
            4'hF: out = 4'h2;
            default: out = 4'h0;
        endcase
    end
endmodule
