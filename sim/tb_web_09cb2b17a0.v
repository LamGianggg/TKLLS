//==============================================================================
// Testbench: tb_web_09cb2b17a0
// Description: Autonomous Self-Checking Testbench for web_09cb2b17a0
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_web_09cb2b17a0;

    reg           clk;
    reg           rst;
    reg  [7:0]    a;
    reg  [7:0]    b;
    reg           cin;
    wire [7:0]    sum;
    wire          cout;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    web_09cb2b17a0 dut (
        .clk(clk),
        .rst(rst),
        .a(a),
        .b(b),
        .cin(cin),
        .sum(sum),
        .cout(cout)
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

        $dumpfile("web_09cb2b17a0.vcd");
        $dumpvars(0, tb_web_09cb2b17a0);

        $display("============================================================================");
        $display("  AUTONOMOUS ADDER VERIFICATION: web_09cb2b17a0");
        $display("============================================================================");

        clk = 1'd0;
        rst = 1'b1;
        a = 8'd0;
        b = 8'd0;
        cin = 1'd0;
        #22;
        rst = 1'b0;
        #2;
        a = 8'd0;
        b = 8'd0;
        cin = 1'b0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (sum === 8'd0 && cout === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 0 + 0 + 0 => sum=0, cout=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 0 + 0 + 0 failed");
        end
        a = 8'd5;
        b = 8'd3;
        cin = 1'b0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (sum === 8'd8 && cout === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 5 + 3 + 0 => sum=8, cout=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 5 + 3 + 0 failed");
        end
        a = 8'd12;
        b = 8'd7;
        cin = 1'b1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (sum === 8'd20 && cout === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 12 + 7 + 1 => sum=20, cout=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 12 + 7 + 1 failed");
        end
        a = 8'd255;
        b = 8'd1;
        cin = 1'b0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (sum === 8'd0 && cout === 1'b1) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] Adder 255 + 1 + 0 => sum=0, cout=1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] Adder 255 + 1 + 0 failed");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'web_09cb2b17a0' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'web_09cb2b17a0' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
