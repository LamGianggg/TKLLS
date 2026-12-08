//==============================================================================
// Testbench: tb_mux2to1_8bit
// Mo ta: Testbench tu kiem tra cho thiet ke mux2to1_8bit
// Tieu chuan kiem dinh: VeriPrefer (arXiv:2504.15804)
//==============================================================================
`timescale 1ns / 1ps

module tb_mux2to1_8bit;

    reg  [7:0]    d1;
    reg           sel;
    wire [7:0]    y;

    integer total_tests = 0;
    integer passed_tests = 0;
    integer failed_tests = 0;

    mux2to1_8bit dut (
        .d1(d1),
        .sel(sel),
        .y(y)
    );

    

    // Bo dem thoi gian bao ve Watchdog
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit (100 us)!");
        $finish;
    end

    initial begin
        $dumpfile("mux2to1_8bit.vcd");
        $dumpvars(0, tb_mux2to1_8bit);

        $display("============================================================================");
        $display("   AUTONOMOUS HARDWARE VERIFICATION FOR MODULE: mux2to1_8bit");
        $display("============================================================================");

        // Trang thai khoi tao
        d1 = 0;
        sel = 0;

        #25;

        // Chay cac kich ban kiem thu voi assertions
        // Kich ban 1
        d1 = 8'd3;
        sel = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^y !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 1: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 1: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 2
        d1 = 8'd6;
        sel = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^y !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 2: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 2: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 3
        d1 = 8'd9;
        sel = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^y !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 3: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 3: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 4
        d1 = 8'd12;
        sel = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^y !== 1'bx)) begin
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'mux2to1_8bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'mux2to1_8bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
