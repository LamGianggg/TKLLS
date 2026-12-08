`timescale 1ns/1ps

module group2_tb;
    reg clk = 0;
    always #5 clk = ~clk;

    integer total_pass = 0;
    integer total_fail = 0;

    task check_cond;
        input cond;
        input [8*40-1:0] name;
        begin
            if (cond) total_pass = total_pass + 1;
            else begin
                total_fail = total_fail + 1;
                $display("[FAIL] %0s at %0t", name, $time);
            end
        end
    endtask

    reg rst_n;

    // 1. counter_up_8bit
    reg c8_en; wire [7:0] c8_cnt;
    counter_up_8bit u_c8 (.clk(clk), .rst_n(rst_n), .en(c8_en), .count(c8_cnt));

    // 2. gray_counter_4bit
    reg gc_en; wire [3:0] gc_gray;
    gray_counter_4bit u_gc (.clk(clk), .rst_n(rst_n), .en(gc_en), .gray(gc_gray));

    // 3. button_debouncer
    reg btn_in; wire btn_out;
    button_debouncer #(.STABLE_CYCLES(4)) u_db (.clk(clk), .rst_n(rst_n), .btn_in(btn_in), .btn_out(btn_out));

    // 4. pwm_gen
    reg pwm_en; reg [7:0] pwm_duty; wire pwm_out;
    pwm_gen u_pwm (.clk(clk), .rst_n(rst_n), .en(pwm_en), .duty(pwm_duty), .pwm_out(pwm_out));

    // 5. timer_countdown
    reg tm_start; reg [7:0] tm_load; wire [7:0] tm_val; wire tm_act, tm_to;
    timer_countdown u_tm (.clk(clk), .rst_n(rst_n), .start(tm_start), .load_val(tm_load), .current_val(tm_val), .active(tm_act), .timeout(tm_to));

    // 6. edge_detector
    reg ed_in; wire ed_r, ed_f;
    edge_detector u_ed (.clk(clk), .rst_n(rst_n), .sig_in(ed_in), .rising_edge(ed_r), .falling_edge(ed_f));

    // 7. crc8
    reg crc_clr, crc_val; reg [7:0] crc_din; wire [7:0] crc_out;
    crc8 u_crc (.clk(clk), .rst_n(rst_n), .clear(crc_clr), .data_valid(crc_val), .data_in(crc_din), .crc_out(crc_out));

    // 8. up_down_counter
    reg ud_en, ud_dir; wire [3:0] ud_cnt; wire ud_tc;
    up_down_counter #(.WIDTH(4)) u_ud (.clk(clk), .rst_n(rst_n), .en(ud_en), .up_down(ud_dir), .count(ud_cnt), .terminal_count(ud_tc));

    integer i, high_cnt;
    reg [3:0] prev_gray;
    reg [3:0] xor_gray;

    initial begin
        rst_n = 0; c8_en = 0; gc_en = 0; btn_in = 0;
        pwm_en = 0; pwm_duty = 0; tm_start = 0; tm_load = 0;
        ed_in = 0; crc_clr = 0; crc_val = 0; crc_din = 0;
        ud_en = 0; ud_dir = 1;
        @(posedge clk); @(posedge clk);
        rst_n = 1;

        // 1. counter_up_8bit
        c8_en = 1;
        repeat (260) @(posedge clk); #1;
        check_cond(c8_cnt === 8'd4, "counter_up_8bit_wrap");
        c8_en = 0;

        // 2. gray_counter_4bit (verify 1-bit change per step)
        gc_en = 1;
        prev_gray = gc_gray;
        for (i = 0; i < 16; i = i + 1) begin
            @(posedge clk); #1;
            xor_gray = gc_gray ^ prev_gray;
            // Check exactly 1 bit changed
            check_cond((xor_gray != 0) && ((xor_gray & (xor_gray - 1)) == 0), "gray_1bit_diff");
            prev_gray = gc_gray;
        end
        gc_en = 0;

        // 3. button_debouncer (glitch < 4 cycles ignored, stable >= 4 cycles accepted)
        btn_in = 1; @(posedge clk); @(posedge clk);
        btn_in = 0; repeat (4) @(posedge clk); #1;
        check_cond(btn_out === 1'b0, "debounce_glitch_reject");
        btn_in = 1; repeat (7) @(posedge clk); #1; // 2 sync + 4 stable
        check_cond(btn_out === 1'b1, "debounce_stable_accept");

        // 4. pwm_gen (duty = 64/256 = 25%)
        pwm_en = 1; pwm_duty = 8'd64;
        high_cnt = 0;
        for (i = 0; i < 256; i = i + 1) begin
            @(posedge clk); #1;
            if (pwm_out) high_cnt = high_cnt + 1;
        end
        check_cond(high_cnt == 64, "pwm_duty_64");
        pwm_en = 0;

        // 5. timer_countdown (load 3)
        tm_load = 8'd3; tm_start = 1; @(posedge clk);
        tm_start = 0; #1;
        check_cond(tm_act === 1'b1 && tm_val === 8'd3, "timer_loaded");
        @(posedge clk); @(posedge clk); @(posedge clk); #1;
        check_cond(tm_to === 1'b1 && tm_act === 1'b0, "timer_timeout");

        // 6. edge_detector
        ed_in = 0; @(posedge clk);
        ed_in = 1; #1;
        check_cond(ed_r === 1'b1 && ed_f === 1'b0, "edge_rising");
        @(posedge clk); #1;
        check_cond(ed_r === 1'b0 && ed_f === 1'b0, "edge_steady_high");
        ed_in = 0; #1;
        check_cond(ed_r === 1'b0 && ed_f === 1'b1, "edge_falling");

        // 7. crc8 (CRC-8-ATM of 0x31 ('1') = 0x97? Let's test "123456789" -> 0xF4 standard CRC-8-ATM!)
        crc_clr = 1; @(posedge clk); crc_clr = 0;
        crc_val = 1;
        crc_din = "1"; @(posedge clk);
        crc_din = "2"; @(posedge clk);
        crc_din = "3"; @(posedge clk);
        crc_din = "4"; @(posedge clk);
        crc_din = "5"; @(posedge clk);
        crc_din = "6"; @(posedge clk);
        crc_din = "7"; @(posedge clk);
        crc_din = "8"; @(posedge clk);
        crc_din = "9"; @(posedge clk);
        crc_val = 0; #1;
        check_cond(crc_out === 8'hF4, "crc8_123456789");

        // 8. up_down_counter
        ud_en = 1; ud_dir = 1;
        repeat (15) @(posedge clk); #1;
        check_cond(ud_cnt === 4'd15 && ud_tc === 1'b1, "ud_cnt_max_tc");
        ud_dir = 0;
        repeat (15) @(posedge clk); #1;
        check_cond(ud_cnt === 4'd0 && ud_tc === 1'b1, "ud_cnt_min_tc");

        $display("GROUP 2 SUMMARY: PASS=%0d, FAIL=%0d", total_pass, total_fail);
        $finish;
    end
endmodule
