//==============================================================================
// Testbench: tb_web_21f17e832a
// Description: Autonomous Self-Checking Testbench for web_21f17e832a
// Standard: IEEE 1364-2001 (ModelSim / VeriPrefer Verification Harness)
//==============================================================================
`timescale 1ns / 1ps

module tb_web_21f17e832a;

    reg           clk;
    reg           rst;
    reg  [7:0]    a;
    reg  [7:0]    b;
    reg  [2:0]    opcode;
    wire [7:0]    alu_out;
    wire          zero;
    wire          carry;

    integer total_tests;
    integer passed_tests;
    integer failed_tests;

    web_21f17e832a dut (
        .clk(clk),
        .rst(rst),
        .a(a),
        .b(b),
        .opcode(opcode),
        .alu_out(alu_out),
        .zero(zero),
        .carry(carry)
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

        $dumpfile("web_21f17e832a.vcd");
        $dumpvars(0, tb_web_21f17e832a);

        $display("============================================================================");
        $display("  AUTONOMOUS ALU ORACLE VERIFICATION: web_21f17e832a");
        $display("============================================================================");

        clk = 1'd0;
        rst = 1'b1;
        a = 8'd0;
        b = 8'd0;
        opcode = 3'd0;
        #22;
        rst = 1'b0;
        #2;
        a = 8'd5;
        b = 8'd3;
        opcode = 3'd0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd8 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU ADD (a=5, b=3) => out=8");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU ADD (a=5, b=3) expected out=8");
        end
        a = 8'd12;
        b = 8'd6;
        opcode = 3'd0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd18 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU ADD overflow (a=12, b=6) => out=18");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU ADD overflow (a=12, b=6) expected out=18");
        end
        a = 8'd0;
        b = 8'd0;
        opcode = 3'd0;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd0 && zero === 1'b1 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU ADD zero (a=0, b=0) => out=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU ADD zero (a=0, b=0) expected out=0");
        end
        a = 8'd9;
        b = 8'd4;
        opcode = 3'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd5 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU SUB (a=9, b=4) => out=5");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU SUB (a=9, b=4) expected out=5");
        end
        a = 8'd7;
        b = 8'd7;
        opcode = 3'd1;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd0 && zero === 1'b1 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU SUB zero (a=7, b=7) => out=0");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU SUB zero (a=7, b=7) expected out=0");
        end
        a = 8'd12;
        b = 8'd10;
        opcode = 3'd2;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd8 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU AND (a=12, b=10) => out=8");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU AND (a=12, b=10) expected out=8");
        end
        a = 8'd12;
        b = 8'd10;
        opcode = 3'd3;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd14 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU OR (a=12, b=10) => out=14");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU OR (a=12, b=10) expected out=14");
        end
        a = 8'd12;
        b = 8'd10;
        opcode = 3'd4;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd6 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU XOR (a=12, b=10) => out=6");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU XOR (a=12, b=10) expected out=6");
        end
        a = 8'd12;
        b = 8'd0;
        opcode = 3'd5;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd243 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU NOT (a=12, b=0) => out=243");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU NOT (a=12, b=0) expected out=243");
        end
        a = 8'd5;
        b = 8'd0;
        opcode = 3'd6;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd10 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU SHL (a=5, b=0) => out=10");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU SHL (a=5, b=0) expected out=10");
        end
        a = 8'd7;
        b = 8'd7;
        opcode = 3'd7;
        @(posedge clk); #1;
        total_tests = total_tests + 1;
        if (alu_out === 8'd1 && zero === 1'b0 && carry === 1'b0) begin
            passed_tests = passed_tests + 1;
            $display("  [PASS] ALU COMP eq (a=7, b=7) => out=1");
        end else begin
            failed_tests = failed_tests + 1;
            $display("  [FAIL] ALU COMP eq (a=7, b=7) expected out=1");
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
            $display("  [SUCCESS] TEST VERIFICATION FOR MODULE 'web_21f17e832a' PASSED 100 PERCENT!");
        end else begin
            $display("  [FAIL] TEST VERIFICATION FOR MODULE 'web_21f17e832a' FAILED WITH %0d ERRORS!", failed_tests);
        end
        $display("============================================================================");
        $finish;
    end

endmodule
