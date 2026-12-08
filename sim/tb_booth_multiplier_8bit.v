//==============================================================================
// Testbench: tb_booth_multiplier_8bit
// Description: Autonomous Self-Checking Testbench for booth_multiplier_8bit
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_booth_multiplier_8bit;

    reg  [7:0]    a;
    reg  [7:0]    b;
    wire [15:0]   p;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    booth_multiplier_8bit dut (
        .a(a),
        .b(b),
        .p(p)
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

        $dumpfile("booth_multiplier_8bit.vcd");
        $dumpvars(0, tb_booth_multiplier_8bit);

        $display("============================================================================");
        $display("  AUTONOMOUS MULTIPLIER VERIFICATION: booth_multiplier_8bit");
        $display("============================================================================");

        a = 8'd0;
        b = 8'd0;
        #22;
        a = 8'd0;
        b = 8'd5;
        #10;
        total_tests = total_tests + 1;
        if (p === 16'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Multiplier 0 * 5 == 0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Multiplier 0 * 5 expected 0");
        end
        a = 8'd1;
        b = 8'd9;
        #10;
        total_tests = total_tests + 1;
        if (p === 16'd9) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Multiplier 1 * 9 == 9");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Multiplier 1 * 9 expected 9");
        end
        a = 8'd6;
        b = 8'd7;
        #10;
        total_tests = total_tests + 1;
        if (p === 16'd42) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Multiplier 6 * 7 == 42");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Multiplier 6 * 7 expected 42");
        end
        a = 8'd255;
        b = 8'd255;
        #10;
        total_tests = total_tests + 1;
        if (p === 16'd65025) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Multiplier 255 * 255 == 65025");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Multiplier 255 * 255 expected 65025");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'booth_multiplier_8bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'booth_multiplier_8bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
