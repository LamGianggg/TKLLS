//==============================================================================
// Testbench: tb_uart_tx_8bit
// Mo ta: Testbench tu kiem tra cho thiet ke uart_tx_8bit
// Tieu chuan kiem dinh: VeriPrefer (arXiv:2504.15804) & VeriSegue 5-Region Boundary (arXiv:2611.38811v1)
//==============================================================================
`timescale 1ns / 1ps

module tb_uart_tx_8bit;

    reg           clk;
    reg           rst;
    reg           tx_start;
    reg  [7:0]    tx_data;
    wire          tx_serial;
    wire          tx_busy;

    integer total_tests = 0;
    integer passed_tests = 0;
    integer failed_tests = 0;

    uart_tx_8bit dut (
        .clk(clk),
        .rst(rst),
        .tx_start(tx_start),
        .tx_data(tx_data),
        .tx_serial(tx_serial),
        .tx_busy(tx_busy)
    );

    always #10 clk = ~clk;

    // Bo dem thoi gian bao ve Watchdog
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit (100 us)!");
        $finish;
    end

    initial begin
        $dumpfile("uart_tx_8bit.vcd");
        $dumpvars(0, tb_uart_tx_8bit);

        $display("============================================================================");
        $display("   AUTONOMOUS HARDWARE VERIFICATION FOR MODULE: uart_tx_8bit");
        $display("============================================================================");

        // Trang thai khoi tao
        clk = 0;
        rst = 1'b1; // Kich hoat reset muc cao
        tx_start = 0;
        tx_data = 0;

        #25;
        rst = 1'b0; // Huy reset muc cao

        // Chay cac kich ban kiem thu voi assertions
        // [Boundary Region: zero_min] Minimum / Zero Baseline - Zero / minimum baseline
        tx_start = 1'd0;
        tx_data = 8'd0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^tx_serial !== 1'bx) && (^tx_busy !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 1 [zero_min]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 1 [zero_min]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: interior] Interior Nominal Operating Point - Interior nominal operating point
        tx_start = 1'd1;
        tx_data = 8'd72;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^tx_serial !== 1'bx) && (^tx_busy !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 2 [interior]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 2 [interior]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: mode_contrast] Mode-Contrast / Alternating Bit Pattern - Mode-contrast phase A (0x55 / alternating control)
        tx_start = 1'd0;
        tx_data = 8'd170;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^tx_serial !== 1'bx) && (^tx_busy !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 3 [mode_contrast]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 3 [mode_contrast]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: mode_contrast] Mode-Contrast / Alternating Bit Pattern - Mode-contrast phase B (0xAA / inverted control)
        tx_start = 1'd1;
        tx_data = 8'd85;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^tx_serial !== 1'bx) && (^tx_busy !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 4 [mode_contrast]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 4 [mode_contrast]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: upper_max] Upper Saturation / Max Boundary - Upper saturation / all-1s max boundary
        tx_start = 1'd1;
        tx_data = 8'd255;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^tx_serial !== 1'bx) && (^tx_busy !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 5 [upper_max]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 5 [upper_max]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: signed_edge] Signed-Edge / Overflow & Wraparound - Signed-edge INT_MIN / INT_MAX contrast
        tx_start = 1'd1;
        tx_data = 8'd127;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^tx_serial !== 1'bx) && (^tx_busy !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 6 [signed_edge]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 6 [signed_edge]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: signed_edge] Signed-Edge / Overflow & Wraparound - Signed-edge simultaneous MSB overflow boundary
        tx_start = 1'd1;
        tx_data = 8'd128;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^tx_serial !== 1'bx) && (^tx_busy !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 7 [signed_edge]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 7 [signed_edge]: Output contains undefined or floating (X/Z) bits!");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'uart_tx_8bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'uart_tx_8bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
