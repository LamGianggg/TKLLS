//==============================================================================
// Testbench: tb_half_adder
// Description: Autonomous Self-Checking Testbench for half_adder
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_half_adder;

    reg           a;
    reg           b;
    wire          sum;
    wire          carry;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    half_adder dut (
        .a(a),
        .b(b),
        .sum(sum),
        .carry(carry)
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

        $dumpfile("half_adder.vcd");
        $dumpvars(0, tb_half_adder);

        $display("============================================================================");
        $display("  AUTONOMOUS ADDER VERIFICATION: half_adder");
        $display("============================================================================");

        a = 1'd0;
        b = 1'd0;
        #22;
        a = 1'd0;
        b = 1'd0;
        #10;
        total_tests = total_tests + 1;
        if (sum === 1'd0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 0 + 0 + 0 => sum=0, cout=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 0 + 0 + 0 failed");
        end
        a = 1'd1;
        b = 1'd1;
        #10;
        total_tests = total_tests + 1;
        if (sum === 1'd0 && carry === 1'b1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 1 + 1 + 0 => sum=0, cout=1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 1 + 1 + 0 failed");
        end
        a = 1'd0;
        b = 1'd1;
        #10;
        total_tests = total_tests + 1;
        if (sum === 1'd1 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 0 + 1 + 0 => sum=1, cout=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 0 + 1 + 0 failed");
        end
        a = 1'd1;
        b = 1'd1;
        #10;
        total_tests = total_tests + 1;
        if (sum === 1'd0 && carry === 1'b1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 1 + 1 + 0 => sum=0, cout=1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 1 + 1 + 0 failed");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'half_adder' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'half_adder' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
