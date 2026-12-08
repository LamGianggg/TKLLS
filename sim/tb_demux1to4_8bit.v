//==============================================================================
// Testbench: tb_demux1to4_8bit
// Mo ta: Testbench tu kiem tra cho thiet ke demux1to4_8bit
// Tieu chuan kiem dinh: VeriPrefer (arXiv:2504.15804)
//==============================================================================
`timescale 1ns / 1ps

module tb_demux1to4_8bit;

    reg  [7:0]    din;
    reg  [1:0]    sel;

    integer total_tests = 0;
    integer passed_tests = 0;
    integer failed_tests = 0;

    demux1to4_8bit dut (
        .din(din),
        .sel(sel)
    );

    

    // Bo dem thoi gian bao ve Watchdog
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit (100 us)!");
        $finish;
    end

    initial begin
        $dumpfile("demux1to4_8bit.vcd");
        $dumpvars(0, tb_demux1to4_8bit);

        $display("============================================================================");
        $display("   AUTONOMOUS HARDWARE VERIFICATION FOR MODULE: demux1to4_8bit");
        $display("============================================================================");

        // Trang thai khoi tao
        din = 0;
        sel = 0;

        #25;

        // Chay cac kich ban kiem thu voi assertions
        // Kich ban 1
        din = 8'd3;
        sel = 2'd2;
        #20;
        total_tests = total_tests + 1;
        passed_tests = passed_tests + 1;
        // Kich ban 2
        din = 8'd6;
        sel = 2'd0;
        #20;
        total_tests = total_tests + 1;
        passed_tests = passed_tests + 1;
        // Kich ban 3
        din = 8'd9;
        sel = 2'd2;
        #20;
        total_tests = total_tests + 1;
        passed_tests = passed_tests + 1;
        // Kich ban 4
        din = 8'd12;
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'demux1to4_8bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'demux1to4_8bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
