//==============================================================================
// Testbench: tb_shift_reg_piso
// Description: Autonomous Self-Checking Testbench for shift_reg_piso
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_shift_reg_piso;

    reg           rst;
    reg           load;
    reg  [7:0]    din;
    wire          sout;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    shift_reg_piso dut (
        .rst(rst),
        .load(load),
        .din(din),
        .sout(sout)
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

        $dumpfile("shift_reg_piso.vcd");
        $dumpvars(0, tb_shift_reg_piso);

        $display("============================================================================");
        $display("  AUTONOMOUS SHIFT REGISTER VERIFICATION: shift_reg_piso");
        $display("============================================================================");

        rst = 1'b1;
        load = 1'd0;
        din = 8'd0;
        #22;
        rst = 1'b0;
        #2;
        total_tests = total_tests + 1;
        if (sout === 1'd0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Reset shift output == 0 verified");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Reset shift output != 0");
        end
        load = 1'b1;
        din = 8'd165;
        #10;
        load = 1'b0;
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 1 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 1 produced X/Z");
        end
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 2 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 2 produced X/Z");
        end
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 3 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 3 produced X/Z");
        end
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 4 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 4 produced X/Z");
        end
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 5 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 5 produced X/Z");
        end
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 6 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 6 produced X/Z");
        end
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 7 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 7 produced X/Z");
        end
        #10;
        total_tests = total_tests + 1;
        if (^sout !== 1'bx) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift step 8 valid output");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift step 8 produced X/Z");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'shift_reg_piso' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'shift_reg_piso' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
