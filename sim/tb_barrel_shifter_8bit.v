//==============================================================================
// Testbench: tb_barrel_shifter_8bit
// Description: Autonomous Self-Checking Testbench for barrel_shifter_8bit
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_barrel_shifter_8bit;

    reg  [7:0]    din;
    reg  [2:0]    shamt;
    reg           dir;
    wire [7:0]    dout;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    barrel_shifter_8bit dut (
        .din(din),
        .shamt(shamt),
        .dir(dir),
        .dout(dout)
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

        $dumpfile("barrel_shifter_8bit.vcd");
        $dumpvars(0, tb_barrel_shifter_8bit);

        $display("============================================================================");
        $display("  AUTONOMOUS BARREL SHIFTER VERIFICATION: barrel_shifter_8bit");
        $display("============================================================================");

        din = 8'd0;
        shamt = 3'd0;
        dir = 1'd0;
        #22;
        din = 8'd11;
        shamt = 3'd0;
        dir = 1'b0;
        #10;
        total_tests = total_tests + 1;
        if (dout === 8'd11) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Shift amount 0 preserved 8'b00001011");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Shift amount 0 failed");
        end
        shamt = 3'd1;
        dir = 1'b0;
        #10;
        total_tests = total_tests + 1;
        if (dout === 8'd22) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Left shift/rotate by 1 => 22");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Left shift/rotate by 1 mismatch");
        end
        dir = 1'b1;
        shamt = 3'd1;
        #10;
        total_tests = total_tests + 1;
        if (dout === 8'd133) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Right shift/rotate by 1 => 133");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Right shift/rotate by 1 mismatch");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'barrel_shifter_8bit' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'barrel_shifter_8bit' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
