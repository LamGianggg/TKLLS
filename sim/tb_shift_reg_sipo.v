//==============================================================================
// Testbench: tb_shift_reg_sipo
// Description: Autonomous Self-Checking Testbench for shift_reg_sipo
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_shift_reg_sipo;

    reg           clk;
    reg           rst;
    reg           en;
    reg           sin;
    wire [7:0]    q;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    shift_reg_sipo dut (
        .clk(clk),
        .rst(rst),
        .en(en),
        .sin(sin),
        .q(q)
    );

    always #10 clk = ~clk;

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

        $dumpfile("shift_reg_sipo.vcd");
        $dumpvars(0, tb_shift_reg_sipo);

        $display("============================================================================");
        $display("  AUTONOMOUS SHIFT REGISTER VERIFICATION: shift_reg_sipo");
        $display("============================================================================");

        clk = 1'd0;
        rst = 1'b1;
        en = 1'd0;
        sin = 1'd0;
        #22;
        rst = 1'b0;
        #2;
        total_tests = total_tests + 1;
        if (q === 8'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Reset shift output == 0 verified");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Reset shift output != 0");
        end
        en = 1'b1;
        sin = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 1 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 1");
        end
        sin = 1'd0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 0 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 0");
        end
        sin = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 1 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 1");
        end
        sin = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (^q !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shifted bit 1 deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift produced X/Z on bit 1");
        end
        total_tests = total_tests + 1;
        if (q !== 8'd0) begin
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'shift_reg_sipo' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'shift_reg_sipo' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
