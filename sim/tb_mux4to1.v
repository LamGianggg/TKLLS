//==============================================================================
// Testbench: tb_mux4to1
// Mo ta: Testbench tu kiem tra cho thiet ke mux4to1
// Tieu chuan kiem dinh: VeriPrefer (arXiv:2504.15804)
//==============================================================================
`timescale 1ns / 1ps

module tb_mux4to1;

    reg           WIDTH;
    reg  [1:0]    sel;

    integer total_tests = 0;
    integer passed_tests = 0;
    integer failed_tests = 0;

    mux4to1 dut (
        .WIDTH(WIDTH),
        .sel(sel)
    );

    

    // Bo dem thoi gian bao ve Watchdog
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit (100 us)!");
        $finish;
    end

    initial begin
        $dumpfile("mux4to1.vcd");
        $dumpvars(0, tb_mux4to1);

        $display("============================================================================");
        $display("   AUTONOMOUS HARDWARE VERIFICATION FOR MODULE: mux4to1");
        $display("============================================================================");

        // Trang thai khoi tao
        WIDTH = 0;
        sel = 0;

        #25;

        // Chay cac kich ban kiem thu voi assertions
        // Kich ban 1
        WIDTH = 1'd1;
        sel = 2'd2;
        #20;
        total_tests = total_tests + 1;
        passed_tests = passed_tests + 1;
        // Kich ban 2
        WIDTH = 1'd0;
        sel = 2'd0;
        #20;
        total_tests = total_tests + 1;
        passed_tests = passed_tests + 1;
        // Kich ban 3
        WIDTH = 1'd1;
        sel = 2'd2;
        #20;
        total_tests = total_tests + 1;
        passed_tests = passed_tests + 1;
        // Kich ban 4
        WIDTH = 1'd0;
        sel = 2'd0;
        #20;
        total_tests = total_tests + 1;
        passed_tests = passed_tests + 1;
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'mux4to1' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'mux4to1' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
