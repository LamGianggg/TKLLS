//==============================================================================
// Testbench: tb_decoder_3to8
// Description: Autonomous Self-Checking Testbench for decoder_3to8
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_decoder_3to8;

    reg  [2:0]    a;
    reg           en;
    wire [7:0]    y;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    decoder_3to8 dut (
        .a(a),
        .en(en),
        .y(y)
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

        $dumpfile("decoder_3to8.vcd");
        $dumpvars(0, tb_decoder_3to8);

        $display("============================================================================");
        $display("  AUTONOMOUS BINARY DECODER VERIFICATION: decoder_3to8");
        $display("============================================================================");

        a = 3'd0;
        en = 1'd0;
        #22;
        // [Boundary Region: mode_contrast] Mode-Contrast / Alternating Bit Pattern - Enable toggle / alternating code contrast
        en = 1'b0;
        a = 3'd1;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder disabled (en=0) => out=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder active when disabled");
        end
        en = 1'b1;
        // [Boundary Region: zero_min] Minimum / Zero Baseline - Code 0 one-hot LSB
        a = 3'd0;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=0 => one-hot bit 0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=0 mismatch");
        end
        // [Boundary Region: interior] Interior Nominal Operating Point - Interior one-hot decoder sweep
        a = 3'd1;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd2) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=1 => one-hot bit 1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=1 mismatch");
        end
        a = 3'd2;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd4) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=2 => one-hot bit 2");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=2 mismatch");
        end
        a = 3'd3;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd8) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=3 => one-hot bit 3");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=3 mismatch");
        end
        // [Boundary Region: signed_edge] Signed-Edge / Overflow & Wraparound - MSB-boundary code 4
        a = 3'd4;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd16) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=4 => one-hot bit 4");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=4 mismatch");
        end
        a = 3'd5;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd32) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=5 => one-hot bit 5");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=5 mismatch");
        end
        a = 3'd6;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd64) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=6 => one-hot bit 6");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=6 mismatch");
        end
        // [Boundary Region: upper_max] Upper Saturation / Max Boundary - Max code 7 one-hot MSB
        a = 3'd7;
        #10;
        total_tests = total_tests + 1;
        if (y === 8'd128) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=7 => one-hot bit 7");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=7 mismatch");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'decoder_3to8' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'decoder_3to8' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
