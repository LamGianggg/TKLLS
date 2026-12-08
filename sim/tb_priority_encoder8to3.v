//==============================================================================
// Testbench: tb_priority_encoder8to3
// Description: Autonomous Self-Checking Testbench for priority_encoder8to3
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_priority_encoder8to3;

    reg  [7:0]    d;
    wire [2:0]    y;
    wire          valid;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    priority_encoder8to3 dut (
        .d(d),
        .y(y),
        .valid(valid)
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

        $dumpfile("priority_encoder8to3.vcd");
        $dumpvars(0, tb_priority_encoder8to3);

        $display("============================================================================");
        $display("  AUTONOMOUS PRIORITY ENCODER VERIFICATION: priority_encoder8to3");
        $display("============================================================================");

        d = 8'd0;
        #22;
        d = 8'd0;
        #10;
        total_tests = total_tests + 1;
        if (valid === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Zero input valid == 0 verified");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] valid asserted on zero input");
        end
        d = 8'd1;
        #10;
        total_tests = total_tests + 1;
        if (y === 3'd0 && valid === 1'b1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] LSB bit 0 active => code=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] LSB bit 0 active mismatch");
        end
        d = 8'd17;
        #10;
        total_tests = total_tests + 1;
        if (y === 3'd4 && valid === 1'b1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Priority bit 4 overrides bit 0 => code=4");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Priority bit 4 overrides bit 0 mismatch");
        end
        d = 8'd145;
        #10;
        total_tests = total_tests + 1;
        if (y === 3'd7 && valid === 1'b1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Highest priority bit 7 overrides lower bits => code=7");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Highest priority bit 7 overrides lower bits mismatch");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'priority_encoder8to3' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'priority_encoder8to3' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
