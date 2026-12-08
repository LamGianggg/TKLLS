//==============================================================================
// Testbench: tb_decoder2to4
// Description: Autonomous Self-Checking Testbench for decoder2to4
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_decoder2to4;

    reg  [1:0]    a;
    reg           en;
    wire [3:0]    y;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    decoder2to4 dut (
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

        $dumpfile("decoder2to4.vcd");
        $dumpvars(0, tb_decoder2to4);

        $display("============================================================================");
        $display("  AUTONOMOUS BINARY DECODER VERIFICATION: decoder2to4");
        $display("============================================================================");

        a = 2'd0;
        en = 1'd0;
        #22;
        en = 1'b0;
        a = 2'd1;
        #10;
        total_tests = total_tests + 1;
        if (y === 4'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder disabled (en=0) => out=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder active when disabled");
        end
        en = 1'b1;
        a = 2'd0;
        #10;
        total_tests = total_tests + 1;
        if (y === 4'd1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=0 => one-hot bit 0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=0 mismatch");
        end
        a = 2'd1;
        #10;
        total_tests = total_tests + 1;
        if (y === 4'd2) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=1 => one-hot bit 1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=1 mismatch");
        end
        a = 2'd2;
        #10;
        total_tests = total_tests + 1;
        if (y === 4'd4) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=2 => one-hot bit 2");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=2 mismatch");
        end
        a = 2'd3;
        #10;
        total_tests = total_tests + 1;
        if (y === 4'd8) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Decoder in=3 => one-hot bit 3");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Decoder in=3 mismatch");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'decoder2to4' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'decoder2to4' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
