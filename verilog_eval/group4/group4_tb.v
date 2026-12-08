`timescale 1ns/1ps

module group4_tb;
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

    // 1. Vending Machine
    reg vm_c5, vm_c10; wire vm_disp, vm_chg;
    vending_machine u_vm (.clk(clk), .rst_n(rst_n), .coin_5(vm_c5), .coin_10(vm_c10), .dispense(vm_disp), .change_5(vm_chg));

    // 2. Elevator
    reg [2:0] el_req; wire [1:0] el_flr; wire el_up, el_dn, el_door;
    elevator_controller u_el (.clk(clk), .rst_n(rst_n), .req_floor(el_req), .cur_floor(el_flr), .dir_up(el_up), .dir_down(el_dn), .door_open(el_door));

    // 3. Traffic Light
    wire [2:0] tl_main, tl_side;
    traffic_light #(.GREEN_CYCLES(2), .YELLOW_CYCLES(1)) u_tl (.clk(clk), .rst_n(rst_n), .main_light(tl_main), .side_light(tl_side));

    // 4. Smart Home Alarm
    reg al_arm, al_disarm, al_trip; wire al_armed, al_siren;
    smart_home_alarm u_al (.clk(clk), .rst_n(rst_n), .arm(al_arm), .disarm(al_disarm), .sensor_trip(al_trip), .armed(al_armed), .alarm_siren(al_siren));

    // 5. Digital Lock
    reg dl_val; reg [3:0] dl_key; wire dl_unl, dl_err;
    digital_lock u_dl (.clk(clk), .rst_n(rst_n), .key_valid(dl_val), .key_in(dl_key), .unlock(dl_unl), .error_lock(dl_err));

    // 6. Sequence Detectors
    reg sd_bit; wire sd_10101;
    seq_det_10101 u_sd1 (.clk(clk), .rst_n(rst_n), .in_bit(sd_bit), .detected(sd_10101));

    reg sd_val; reg [3:0] sd_dig; wire sd_0347, sd_12345;
    seq_det_0347  u_sd2 (.clk(clk), .rst_n(rst_n), .valid(sd_val), .digit(sd_dig), .detected(sd_0347));
    seq_det_12345 u_sd3 (.clk(clk), .rst_n(rst_n), .valid(sd_val), .digit(sd_dig), .detected(sd_12345));

    // 7. KMP Sequence Detector ("101101")
    reg kmp_val, kmp_bit; wire kmp_match;
    kmp_sequence_detector u_kmp (.clk(clk), .rst_n(rst_n), .in_valid(kmp_val), .in_bit(kmp_bit), .match(kmp_match));

    integer i;
    reg [0:9] kmp_stream;

    initial begin
        rst_n = 0; vm_c5 = 0; vm_c10 = 0; el_req = 0;
        al_arm = 0; al_disarm = 0; al_trip = 0;
        dl_val = 0; dl_key = 0;
        sd_bit = 0; sd_val = 0; sd_dig = 0;
        kmp_val = 0; kmp_bit = 0;
        @(posedge clk); @(posedge clk);
        rst_n = 1;

        // 3. Traffic Light: check MAIN_G -> MAIN_Y -> SIDE_G right after reset
        #1; check_cond(tl_main === 3'b001 && tl_side === 3'b100, "tl_main_g");
        repeat (2) @(posedge clk); #1;
        check_cond(tl_main === 3'b010 && tl_side === 3'b100, "tl_main_y");
        @(posedge clk); #1;
        check_cond(tl_main === 3'b100 && tl_side === 3'b001, "tl_side_g");

        // 1. Vending Machine: 10 + 10 -> dispense + change_5
        vm_c10 = 1; @(posedge clk);
        vm_c10 = 1; @(posedge clk);
        vm_c10 = 0; #1;
        check_cond(vm_disp === 1'b1 && vm_chg === 1'b1, "vending_20c");

        // 2. Elevator: from 0 to 2
        el_req = 3'b100;
        @(posedge clk); @(posedge clk); @(posedge clk); #1;
        check_cond(el_flr === 2'd2 && el_door === 1'b1, "elevator_to_flr2");
        el_req = 3'b000;

        // 4. Smart Home Alarm
        al_arm = 1; @(posedge clk); al_arm = 0;
        al_trip = 1; @(posedge clk); al_trip = 0; #1;
        check_cond(al_siren === 1'b1, "alarm_triggered");
        al_disarm = 1; @(posedge clk); al_disarm = 0; #1;
        check_cond(al_siren === 1'b0 && al_armed === 1'b0, "alarm_disarmed");

        // 5. Digital Lock: 1-2-3-4
        dl_val = 1;
        dl_key = 4'd1; @(posedge clk);
        dl_key = 4'd2; @(posedge clk);
        dl_key = 4'd3; @(posedge clk);
        dl_key = 4'd4; @(posedge clk);
        dl_val = 0; #1;
        check_cond(dl_unl === 1'b1, "digital_lock_unlock");

        // 6a. seq_det_10101 (overlapping: 1010101 -> 2 detections)
        sd_bit = 1; @(posedge clk);
        sd_bit = 0; @(posedge clk);
        sd_bit = 1; @(posedge clk);
        sd_bit = 0; @(posedge clk);
        sd_bit = 1; @(posedge clk); #1;
        check_cond(sd_10101 === 1'b1, "seq_10101_first");
        sd_bit = 0; @(posedge clk);
        sd_bit = 1; @(posedge clk); #1;
        check_cond(sd_10101 === 1'b1, "seq_10101_overlap");

        // 6b & 6c. seq_det_0347 & seq_det_12345
        sd_val = 1;
        sd_dig = 0; @(posedge clk); sd_dig = 3; @(posedge clk); sd_dig = 4; @(posedge clk); sd_dig = 7; @(posedge clk); #1;
        check_cond(sd_0347 === 1'b1, "seq_0347");
        sd_dig = 1; @(posedge clk); sd_dig = 2; @(posedge clk); sd_dig = 3; @(posedge clk); sd_dig = 4; @(posedge clk); sd_dig = 5; @(posedge clk); #1;
        check_cond(sd_12345 === 1'b1, "seq_12345");
        sd_val = 0;

        // 7. KMP Sequence Detector: stream "1011011101" (matches at index 5 and index 9)
        kmp_stream = 10'b1011011101;
        kmp_val = 1;
        for (i = 0; i < 10; i = i + 1) begin
            kmp_bit = kmp_stream[i];
            @(posedge clk); #1;
            if (i == 5) check_cond(kmp_match === 1'b1, "kmp_match_1");
            if (i == 9) check_cond(kmp_match === 1'b1, "kmp_match_overlap");
        end
        kmp_val = 0;

        $display("GROUP 4 SUMMARY: PASS=%0d, FAIL=%0d", total_pass, total_fail);
        $finish;
    end
endmodule
