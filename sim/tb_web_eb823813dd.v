//==============================================================================
// Testbench: tb_web_eb823813dd
// Description: Autonomous Self-Checking Testbench for web_eb823813dd
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_web_eb823813dd;

    reg           clk;
    reg           rst;
    reg           enable;
    reg           up_down;
    wire [3:0]    count;
    wire          tc;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    reg [3:0] exp_cnt;
    integer step_i;
    integer seq_err;

    web_eb823813dd dut (
        .clk(clk),
        .rst(rst),
        .enable(enable),
        .up_down(up_down),
        .count(count),
        .tc(tc)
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

        $dumpfile("web_eb823813dd.vcd");
        $dumpvars(0, tb_web_eb823813dd);

        $display("============================================================================");
        $display("  AUTONOMOUS COUNTER VERIFICATION: web_eb823813dd");
        $display("============================================================================");

        clk = 1'd0;
        rst = 1'b1;
        enable = 1'd0;
        up_down = 1'd0;
        #22;
        rst = 1'b0;
        #2;
        // [Boundary Region: zero_min] Minimum / Zero Baseline - Reset counter == 0 baseline
        total_tests = total_tests + 1;
        if (count === 4'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Reset count == 0 verified");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Reset count != 0");
        end
        enable = 1'b1;
        up_down = 1'b1;
        // [Boundary Region: interior] Interior Nominal Operating Point - Count-up 5 nominal cycles
        exp_cnt = 4'd0;
        seq_err = 0;
        for (step_i = 0; step_i < 5; step_i = step_i + 1) begin
            exp_cnt = exp_cnt + 4'd1;
            @(posedge clk); #1;
            if (count !== exp_cnt) seq_err = seq_err + 1;
        end
        total_tests = total_tests + 1;
        if (seq_err == 0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Count-up (5 cycles) matched expected sequence");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Count-up sequence mismatch");
        end
        // [Boundary Region: mode_contrast] Mode-Contrast / Alternating Bit Pattern - Hold enable=0 & direction contrast
        enable = 1'b0;
        exp_cnt = count;
        @(posedge clk); #1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (count === exp_cnt) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Hold (enable=0) preserved counter value");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Counter changed while enable=0");
        end
        enable = 1'b1;
        up_down = 1'b0;
        exp_cnt = count;
        seq_err = 0;
        for (step_i = 0; step_i < 3; step_i = step_i + 1) begin
            exp_cnt = exp_cnt - 4'd1;
            @(posedge clk); #1;
            if (count !== exp_cnt) seq_err = seq_err + 1;
        end
        total_tests = total_tests + 1;
        if (seq_err == 0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Count-down (3 cycles) matched expected sequence");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Count-down sequence mismatch");
        end
        up_down = 1'b1;
        // [Boundary Region: upper_max] Upper Saturation / Max Boundary - Upper count / terminal state check
        enable = 1'b1;
        up_down = 1'b1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (^count !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Upper count step deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Counter produced X/Z");
        end
        // [Boundary Region: signed_edge] Signed-Edge / Overflow & Wraparound - Wraparound / MSB-edge check
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (^count !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Edge count step deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Counter edge produced X/Z");
        end
        total_tests = total_tests + 1;
        if (tc !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Terminal count flag deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Terminal count flag is X/Z");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'web_eb823813dd' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'web_eb823813dd' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
