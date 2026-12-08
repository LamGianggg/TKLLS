//==============================================================================
// Testbench: tb_decoder4to16
// Description: Autonomous Self-Checking Testbench for decoder4to16
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_decoder4to16;

    reg  [3:0]    a;
    reg           en;
    wire [15:0]   y;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    decoder4to16 dut (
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

        $dumpfile("decoder4to16.vcd");
        $dumpvars(0, tb_decoder4to16);

        $display("============================================================================");
        $display("  AUTONOMOUS BINARY DECODER VERIFICATION: decoder4to16");
        $display("============================================================================");

        a = 4'd0;
        en = 1'd0;
        #22;
        en = 1'b0;
        a = 4'd1;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder disabled (en=0) => out=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder active when disabled");
        end
        en = 1'b1;
        a = 4'd0;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=0 => one-hot bit 0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=0 mismatch");
        end
        a = 4'd1;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd2) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=1 => one-hot bit 1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=1 mismatch");
        end
        a = 4'd2;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd4) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=2 => one-hot bit 2");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=2 mismatch");
        end
        a = 4'd3;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd8) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=3 => one-hot bit 3");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=3 mismatch");
        end
        a = 4'd4;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd16) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=4 => one-hot bit 4");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=4 mismatch");
        end
        a = 4'd5;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd32) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=5 => one-hot bit 5");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=5 mismatch");
        end
        a = 4'd6;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd64) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=6 => one-hot bit 6");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=6 mismatch");
        end
        a = 4'd7;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd128) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=7 => one-hot bit 7");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=7 mismatch");
        end
        a = 4'd8;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd256) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=8 => one-hot bit 8");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=8 mismatch");
        end
        a = 4'd9;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd512) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=9 => one-hot bit 9");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=9 mismatch");
        end
        a = 4'd10;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd1024) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=10 => one-hot bit 10");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=10 mismatch");
        end
        a = 4'd11;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd2048) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=11 => one-hot bit 11");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=11 mismatch");
        end
        a = 4'd12;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd4096) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=12 => one-hot bit 12");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=12 mismatch");
        end
        a = 4'd13;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd8192) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=13 => one-hot bit 13");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=13 mismatch");
        end
        a = 4'd14;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd16384) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=14 => one-hot bit 14");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=14 mismatch");
        end
        a = 4'd15;
        #10;
        total_tests = total_tests + 1;
        if (y === 16'd32768) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=15 => one-hot bit 15");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=15 mismatch");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'decoder4to16' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'decoder4to16' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
