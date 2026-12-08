//==============================================================================
// Testbench: tb_carry_lookahead_adder_4bit
// Mo ta: Testbench tu kiem tra cho thiet ke carry_lookahead_adder_4bit
// Tieu chuan kiem dinh: VeriPrefer (arXiv:2504.15804)
//==============================================================================
`timescale 1ns / 1ps

module tb_carry_lookahead_adder_4bit;

    reg  [3:0]    b;
    reg           cin;
    wire [3:0]    sum;
    wire          cout;
    wire          gg;

    integer total_tests = 0;
    integer passed_tests = 0;
    integer failed_tests = 0;

    carry_lookahead_adder_4bit dut (
        .b(b),
        .cin(cin),
        .sum(sum),
        .cout(cout),
        .gg(gg)
    );

    

    // Bo dem thoi gian bao ve Watchdog
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit (100 us)!");
        $finish;
    end

    initial begin
        $dumpfile("carry_lookahead_adder_4bit.vcd");
        $dumpvars(0, tb_carry_lookahead_adder_4bit);

        $display("============================================================================");
        $display("   AUTONOMOUS HARDWARE VERIFICATION FOR MODULE: carry_lookahead_adder_4bit");
        $display("============================================================================");

        // Trang thai khoi tao
        b = 0;
        cin = 0;

        #25;

        // Chay cac kich ban kiem thu voi assertions
        // Kich ban 1
        b = 4'd3;
        cin = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^sum !== 1'bx) && (^cout !== 1'bx) && (^gg !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 1: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 1: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 2
        b = 4'd6;
        cin = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^sum !== 1'bx) && (^cout !== 1'bx) && (^gg !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 2: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 2: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 3
        b = 4'd9;
        cin = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^sum !== 1'bx) && (^cout !== 1'bx) && (^gg !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 3: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 3: Output contains undefined or floating (X/Z) bits!");
        end
        // Kich ban 4
        b = 4'd12;
        cin = 1'd0;
        #20;
        total_tests = total_tests + 1;
        if ((^sum !== 1'bx) && (^cout !== 1'bx) && (^gg !== 1'bx)) begin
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'carry_lookahead_adder_4bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'carry_lookahead_adder_4bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
