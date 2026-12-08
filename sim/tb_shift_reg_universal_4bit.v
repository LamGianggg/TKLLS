//==============================================================================
// Testbench: tb_shift_reg_universal_4bit
// Description: Autonomous Self-Checking Testbench for shift_reg_universal_4bit
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_shift_reg_universal_4bit;

    reg           rst;
    reg  [1:0]    mode;
    reg           sr_in;
    reg  [3:0]    pin;
    wire [3:0]    q;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    shift_reg_universal_4bit dut (
        .rst(rst),
        .mode(mode),
        .sr_in(sr_in),
        .pin(pin),
        .q(q)
    );



    // Watchdog Safety Timer Guard
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit!");
        $finish;
    end

    initial begin
        total_tests  = 0;
        passed_tests = 0;
        failed_tests = 0;

        $dumpfile("shift_reg_universal_4bit.vcd");
        $dumpvars(0, tb_shift_reg_universal_4bit);

        $display("============================================================================");
        $display("  AUTONOMOUS SHIFT REGISTER VERIFICATION: shift_reg_universal_4bit");
        $display("============================================================================");

        rst = 1'b1;
        mode = 2'd0;
        sr_in = 1'd0;
        pin = 4'd0;
        #22;
        rst = 1'b0;
        #2;
        total_tests = total_tests + 1;
        if (q === 4'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Reset shift output == 0 verified");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Reset shift output != 0");
        end
        sr_in = 1'd1;
        #10;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 1 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 1");
        end
        sr_in = 1'd0;
        #10;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 0 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 0");
        end
        sr_in = 1'd1;
        #10;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 1 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 1");
        end
        sr_in = 1'd1;
        #10;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 1 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 1");
        end
        total_tests = total_tests + 1;
        if (q !== 4'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] SIPO captured non-zero shifted pattern");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] SIPO output remained 0 after shifting 1011");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'shift_reg_universal_4bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'shift_reg_universal_4bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
