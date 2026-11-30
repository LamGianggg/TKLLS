//==============================================================================
// Testbench: tb_digital_lock_fsm
// Description: Autonomous Self-Checking Testbench for digital_lock_fsm
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_digital_lock_fsm;

    reg           clk;
    reg           rst;
    reg  [3:0]    key_code;
    reg           enter_btn;
    wire          unlocked;
    wire          alarm;
    wire [1:0]    attempts_left;
    wire [2:0]    state_out;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    digital_lock_fsm dut (
        .clk(clk),
        .rst(rst),
        .key_code(key_code),
        .enter_btn(enter_btn),
        .unlocked(unlocked),
        .alarm(alarm),
        .attempts_left(attempts_left),
        .state_out(state_out)
    );

    always #10 clk = ~clk;

    // Watchdog Safety Timer Guard
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit!");
        $finish;
    end

    task press_key;
        input [3:0] k;
        begin
            @(posedge clk);
            key_code   <= k;
            enter_btn <= 1'b1;
            @(posedge clk);
            enter_btn <= 1'b0;
            #1;
        end
    endtask

    initial begin
        total_tests  = 0;
        passed_tests = 0;
        failed_tests = 0;

        $dumpfile("digital_lock_fsm.vcd");
        $dumpvars(0, tb_digital_lock_fsm);

        $display("============================================================================");
        $display("  AUTONOMOUS SECURITY LOCK VERIFICATION: digital_lock_fsm");
        $display("============================================================================");

        clk = 0;
        rst = 1;
        key_code = 0;
        enter_btn = 0;
        #25;
        rst = 0;
        press_key(4'd1);
        press_key(4'd2);
        press_key(4'd3);
        total_tests = total_tests + 1;
        if (unlocked === 1'b1 && alarm === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Correct password unlocked (unlocked=1, alarm=0)");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Correct password failed to unlock");
        end
        rst = 1; #20; rst = 0; #20;
        press_key(4'd9);
        total_tests = total_tests + 1;
        if (alarm === 1'b0 && attempts_left === 2'd2) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Wrong attempt 1: alarm=0, attempts_left=2");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Wrong attempt 1 mismatch");
        end
        press_key(4'd9);
        total_tests = total_tests + 1;
        if (alarm === 1'b0 && attempts_left === 2'd1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Wrong attempt 2: alarm=0, attempts_left=1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Wrong attempt 2 mismatch");
        end
        press_key(4'd9);
        total_tests = total_tests + 1;
        if (alarm === 1'b1 && attempts_left === 2'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Wrong attempt 3: alarm=1, attempts_left=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Wrong attempt 3 mismatch");
        end

        #20;
        $display("============================================================================");
        $display("       VERIFICATION SCOREBOARD (VeriPrefer Benchmark Standard)");
        $display("============================================================================");
        $display("  Total Test Scenarios : %0d", total_tests);
        $display("  Passed Assertions    : %0d", passed_tests);
        $display("  Failed Assertions    : %0d", failed_tests);
        $display("============================================================================");
        if (failed_tests == 0 && passed_tests == total_tests && total_tests > 0) begin
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'digital_lock_fsm' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'digital_lock_fsm' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
