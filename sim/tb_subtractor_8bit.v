//==============================================================================
// Testbench: tb_subtractor_8bit
// Description: Autonomous Self-Checking Testbench for subtractor_8bit
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_subtractor_8bit;

    reg  [7:0]    a;
    reg  [7:0]    b;
    reg           bin;
    wire [7:0]    diff;
    wire          bout;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    subtractor_8bit dut (
        .a(a),
        .b(b),
        .bin(bin),
        .diff(diff),
        .bout(bout)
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

        $dumpfile("subtractor_8bit.vcd");
        $dumpvars(0, tb_subtractor_8bit);

        $display("============================================================================");
        $display("  AUTONOMOUS SUBTRACTOR VERIFICATION: subtractor_8bit");
        $display("============================================================================");

        a = 8'd0;
        b = 8'd0;
        bin = 1'd0;
        #22;
        a = 8'd9;
        b = 8'd4;
        #10;
        total_tests = total_tests + 1;
        if (diff === 8'd5 && bout === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Subtractor 9 - 4 => diff=5, borrow=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Subtractor 9 - 4 failed");
        end
        a = 8'd7;
        b = 8'd7;
        #10;
        total_tests = total_tests + 1;
        if (diff === 8'd0 && bout === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Subtractor 7 - 7 => diff=0, borrow=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Subtractor 7 - 7 failed");
        end
        a = 8'd3;
        b = 8'd6;
        #10;
        total_tests = total_tests + 1;
        if (diff === 8'd253 && bout === 1'b1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Subtractor 3 - 6 => diff=253, borrow=1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Subtractor 3 - 6 failed");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'subtractor_8bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'subtractor_8bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
