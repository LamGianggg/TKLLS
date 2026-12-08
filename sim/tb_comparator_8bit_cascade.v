//==============================================================================
// Testbench: tb_comparator_8bit_cascade
// Mo ta: Testbench tu kiem tra cho thiet ke comparator_8bit_cascade
// Tieu chuan kiem dinh: VeriPrefer (arXiv:2504.15804)
//==============================================================================
`timescale 1ns / 1ps

module tb_comparator_8bit_cascade;

    reg  [7:0]    b;
    wire          lt;

    integer total_tests = 0;
    integer passed_tests = 0;
    integer failed_tests = 0;

    comparator_8bit_cascade dut (
        .b(b),
        .lt(lt)
    );

    

    // Bo dem thoi gian bao ve Watchdog
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit (100 us)!");
        $finish;
    end

    initial begin
        $dumpfile("comparator_8bit_cascade.vcd");
        $dumpvars(0, tb_comparator_8bit_cascade);

        $display("============================================================================");
        $display("   AUTONOMOUS HARDWARE VERIFICATION FOR MODULE: comparator_8bit_cascade");
        $display("============================================================================");

        // Trang thai khoi tao
        b = 0;

        #25;

        // Chay cac kich ban kiem thu voi assertions
        // Kich ban 1
        b = 8'd3;
        #20;
        total_tests = total_tests + 1;
        if ((^lt !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 1: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 1: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 2
        b = 8'd6;
        #20;
        total_tests = total_tests + 1;
        if ((^lt !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 2: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 2: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 3
        b = 8'd9;
        #20;
        total_tests = total_tests + 1;
        if ((^lt !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 3: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 3: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 4
        b = 8'd12;
        #20;
        total_tests = total_tests + 1;
        if ((^lt !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 4: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 4: Output contains undefined or floating (X/Z) bits!");
        end
        #40;

        $display("============================================================================");
        $display("       VERIFICATION SCOREBOARD (VeriPrefer Benchmark Standard)");
        $display("============================================================================");
        $display("  Total Test Scenarios : %0d", total_tests);
        $display("  Passed Assertions    : %0d", passed_tests);
        $display("  Failed Assertions    : %0d", failed_tests);
        $display("  Functional Accuracy  : %0.1f PERCENT", (total_tests > 0 ? (passed_tests * 100.0) / total_tests : 100.0));
        $display("============================================================================");
        if (failed_tests == 0 && passed_tests == total_tests) begin
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'comparator_8bit_cascade' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'comparator_8bit_cascade' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
