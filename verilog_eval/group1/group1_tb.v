`timescale 1ns/1ps

module group1_tb;
    integer total_pass = 0;
    integer total_fail = 0;

    task check_cond;
        input cond;
        input [8*40-1:0] name;
        begin
            if (cond) begin
                total_pass = total_pass + 1;
            end else begin
                total_fail = total_fail + 1;
                $display("[FAIL] %0s at %0t", name, $time);
            end
        end
    endtask

    // 1. Half Adder
    reg ha_a, ha_b;
    wire ha_s, ha_c;
    half_adder u_ha (.a(ha_a), .b(ha_b), .sum(ha_s), .carry(ha_c));

    // 2. Full Adder
    reg fa_a, fa_b, fa_cin;
    wire fa_s, fa_cout;
    full_adder u_fa (.a(fa_a), .b(fa_b), .cin(fa_cin), .sum(fa_s), .cout(fa_cout));

    // 3. RCA 4-bit & 8-bit
    reg [3:0] r4_a, r4_b; reg r4_cin; wire [3:0] r4_s; wire r4_cout;
    ripple_carry_adder_4bit u_r4 (.a(r4_a), .b(r4_b), .cin(r4_cin), .sum(r4_s), .cout(r4_cout));

    reg [7:0] r8_a, r8_b; reg r8_cin; wire [7:0] r8_s; wire r8_cout;
    ripple_carry_adder_8bit u_r8 (.a(r8_a), .b(r8_b), .cin(r8_cin), .sum(r8_s), .cout(r8_cout));

    // 4. Decoder 2to4
    reg d2_en; reg [1:0] d2_in; wire [3:0] d2_out;
    decoder2to4 u_d2 (.en(d2_en), .in(d2_in), .out(d2_out));

    // 5. Decoder 3to8
    reg d3_en; reg [2:0] d3_in; wire [7:0] d3_out;
    decoder3to8 u_d3 (.en(d3_en), .in(d3_in), .out(d3_out));

    // 6. BCD to 7seg
    reg [3:0] bcd_in; wire [6:0] seg_out;
    bcd_to_7seg_anode u_bcd (.bcd(bcd_in), .seg(seg_out));

    // 7. Priority Encoder 8to3
    reg pe_en; reg [7:0] pe_in; wire [2:0] pe_out; wire pe_valid;
    priority_encoder8to3 u_pe (.en(pe_en), .in(pe_in), .out(pe_out), .valid(pe_valid));

    // 8. MUX 4to1 & DEMUX 1to4
    reg [3:0] mx_in; reg [1:0] mx_sel; wire mx_out;
    mux4to1 u_mx (.in(mx_in), .sel(mx_sel), .out(mx_out));

    reg dx_en, dx_in; reg [1:0] dx_sel; wire [3:0] dx_out;
    demux1to4 u_dx (.en(dx_en), .in(dx_in), .sel(dx_sel), .out(dx_out));

    // 9. Parity Checker
    reg [7:0] pc_data; reg pc_pbit, pc_odd; wire pc_gen, pc_err;
    parity_checker_8bit u_pc (.data_in(pc_data), .parity_bit(pc_pbit), .odd_mode(pc_odd), .gen_parity(pc_gen), .error(pc_err));

    // 10. SBOX 4-bit
    reg [3:0] sb_in; wire [3:0] sb_out;
    sbox_4bit u_sb (.in(sb_in), .out(sb_out));

    integer i, j;
    reg [4:0] exp5;
    reg [8:0] exp9;
    reg [3:0] sbox_lut [0:15];

    initial begin
        sbox_lut[0]=4'hC; sbox_lut[1]=4'h5; sbox_lut[2]=4'h6; sbox_lut[3]=4'hB;
        sbox_lut[4]=4'h9; sbox_lut[5]=4'h0; sbox_lut[6]=4'hA; sbox_lut[7]=4'hD;
        sbox_lut[8]=4'h3; sbox_lut[9]=4'hE; sbox_lut[10]=4'hF; sbox_lut[11]=4'h8;
        sbox_lut[12]=4'h4; sbox_lut[13]=4'h7; sbox_lut[14]=4'h1; sbox_lut[15]=4'h2;

        // Test 1: Half Adder (all 4 cases)
        for (i = 0; i < 4; i = i + 1) begin
            {ha_a, ha_b} = i[1:0]; #1;
            check_cond({ha_c, ha_s} === (ha_a + ha_b), "half_adder");
        end

        // Test 2: Full Adder (all 8 cases)
        for (i = 0; i < 8; i = i + 1) begin
            {fa_a, fa_b, fa_cin} = i[2:0]; #1;
            check_cond({fa_cout, fa_s} === (fa_a + fa_b + fa_cin), "full_adder");
        end

        // Test 3: RCA 4-bit & 8-bit (edge + random)
        for (i = 0; i < 16; i = i + 1) begin
            r4_a = i[3:0]; r4_b = 4'hF - i[3:0]; r4_cin = i[0]; #1;
            exp5 = r4_a + r4_b + r4_cin;
            check_cond({r4_cout, r4_s} === exp5, "rca_4bit");
        end
        r8_a = 8'hFF; r8_b = 8'h01; r8_cin = 1'b0; #1;
        check_cond({r8_cout, r8_s} === 9'h100, "rca_8bit_overflow");
        r8_a = 8'hA5; r8_b = 8'h5A; r8_cin = 1'b1; #1;
        check_cond({r8_cout, r8_s} === 9'h100, "rca_8bit_cin");

        // Test 4: Decoder 2to4
        d2_en = 0; d2_in = 2'b10; #1; check_cond(d2_out === 4'b0000, "dec2to4_dis");
        d2_en = 1;
        for (i = 0; i < 4; i = i + 1) begin
            d2_in = i[1:0]; #1;
            check_cond(d2_out === (4'b0001 << i), "dec2to4_en");
        end

        // Test 5: Decoder 3to8
        d3_en = 0; d3_in = 3'd5; #1; check_cond(d3_out === 8'h00, "dec3to8_dis");
        d3_en = 1;
        for (i = 0; i < 8; i = i + 1) begin
            d3_in = i[2:0]; #1;
            check_cond(d3_out === (8'h01 << i), "dec3to8_en");
        end

        // Test 6: BCD to 7seg
        bcd_in = 4'd0; #1; check_cond(seg_out === 7'b100_0000, "bcd_0");
        bcd_in = 4'd8; #1; check_cond(seg_out === 7'b000_0000, "bcd_8");
        bcd_in = 4'd10; #1; check_cond(seg_out === 7'b111_1111, "bcd_invalid");

        // Test 7: Priority Encoder 8to3
        pe_en = 0; pe_in = 8'hFF; #1; check_cond(pe_valid === 1'b0, "pe_dis");
        pe_en = 1; pe_in = 8'h00; #1; check_cond(pe_valid === 1'b0, "pe_zero");
        pe_in = 8'b0010_1101; #1; check_cond(pe_valid === 1'b1 && pe_out === 3'd5, "pe_prio5");
        pe_in = 8'b1000_0001; #1; check_cond(pe_valid === 1'b1 && pe_out === 3'd7, "pe_prio7");

        // Test 8: MUX & DEMUX
        mx_in = 4'b1010;
        for (i = 0; i < 4; i = i + 1) begin
            mx_sel = i[1:0]; #1;
            check_cond(mx_out === mx_in[i], "mux4to1");
        end
        dx_en = 1; dx_in = 1;
        for (i = 0; i < 4; i = i + 1) begin
            dx_sel = i[1:0]; #1;
            check_cond(dx_out === (4'b0001 << i), "demux1to4");
        end

        // Test 9: Parity Checker
        pc_data = 8'b1011_0010; pc_odd = 0; pc_pbit = 0; #1; // 4 ones -> even parity = 0
        check_cond(pc_gen === 1'b0 && pc_err === 1'b0, "parity_even_ok");
        pc_pbit = 1; #1;
        check_cond(pc_err === 1'b1, "parity_even_err");
        pc_odd = 1; pc_pbit = 1; #1; // odd parity = 1
        check_cond(pc_gen === 1'b1 && pc_err === 1'b0, "parity_odd_ok");

        // Test 10: SBOX 4-bit (all 16)
        for (i = 0; i < 16; i = i + 1) begin
            sb_in = i[3:0]; #1;
            check_cond(sb_out === sbox_lut[i], "sbox_4bit");
        end

        $display("GROUP 1 SUMMARY: PASS=%0d, FAIL=%0d", total_pass, total_fail);
        $finish;
    end
endmodule
