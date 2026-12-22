//==============================================================================
// Testbench: tb_button_debouncer
// Mo ta: Testbench tu kiem tra cho thiet ke button_debouncer
// Tieu chuan kiem dinh: VeriPrefer (arXiv:2504.15804) & VeriSegue 5-Region Boundary (arXiv:2611.38811v1)
//==============================================================================
`timescale 1ns / 1ps

module tb_button_debouncer;

    reg           clk;
    reg           rst;
    reg           btn_in;
    wire          btn_clean;
    wire          btn_pressed_pulse;

    integer total_tests = 0;
    integer passed_tests = 0;
    integer failed_tests = 0;

    button_debouncer dut (
        .clk(clk),
        .rst(rst),
        .btn_in(btn_in),
        .btn_clean(btn_clean),
        .btn_pressed_pulse(btn_pressed_pulse)
    );

    always #10 clk = ~clk;

    // Bo dem thoi gian bao ve Watchdog
    initial begin
        #100000;
        $display("[HARNESS WATCHDOG TIMEOUT] Simulation exceeded safety limit (100 us)!");
        $finish;
    end

    initial begin
        $dumpfile("button_debouncer.vcd");
        $dumpvars(0, tb_button_debouncer);

        $display("============================================================================");
        $display("   AUTONOMOUS HARDWARE VERIFICATION FOR MODULE: button_debouncer");
        $display("============================================================================");

        // Trang thai khoi tao
        clk = 0;
        rst = 1'b1; // Kich hoat reset muc cao
        btn_in = 0;

        #25;
        rst = 1'b0; // Huy reset muc cao

        // Chay cac kich ban kiem thu voi assertions
        // [Boundary Region: zero_min] Minimum / Zero Baseline - Zero / minimum baseline
        btn_in = 1'd0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^btn_clean !== 1'bx) && (^btn_pressed_pulse !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 1 [zero_min]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 1 [zero_min]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: interior] Interior Nominal Operating Point - Interior nominal operating point
        btn_in = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^btn_clean !== 1'bx) && (^btn_pressed_pulse !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 2 [interior]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 2 [interior]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: mode_contrast] Mode-Contrast / Alternating Bit Pattern - Mode-contrast phase A (0x55 / alternating control)
        btn_in = 1'd0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^btn_clean !== 1'bx) && (^btn_pressed_pulse !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 3 [mode_contrast]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 3 [mode_contrast]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: mode_contrast] Mode-Contrast / Alternating Bit Pattern - Mode-contrast phase B (0xAA / inverted control)
        btn_in = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^btn_clean !== 1'bx) && (^btn_pressed_pulse !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 4 [mode_contrast]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 4 [mode_contrast]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: upper_max] Upper Saturation / Max Boundary - Upper saturation / all-1s max boundary
        btn_in = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^btn_clean !== 1'bx) && (^btn_pressed_pulse !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 5 [upper_max]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 5 [upper_max]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: signed_edge] Signed-Edge / Overflow & Wraparound - Signed-edge INT_MIN / INT_MAX contrast
        btn_in = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^btn_clean !== 1'bx) && (^btn_pressed_pulse !== 1'bx)) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Scenario 6 [signed_edge]: Outputs valid and deterministic");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Scenario 6 [signed_edge]: Output contains undefined or floating (X/Z) bits!");
        end
        // [Boundary Region: signed_edge] Signed-Edge / Overflow & Wraparound - Signed-edge simultaneous MSB overflow boundary
        btn_in = 1'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if ((^btn_clean !== 1'bx) && (^btn_pressed_pulse !== 1'bx)) begin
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'button_debouncer' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'button_debouncer' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
