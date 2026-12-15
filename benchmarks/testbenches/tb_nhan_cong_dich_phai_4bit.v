`timescale 1ns/1ps
module tb_nhan_cong_dich_phai_4bit;
    reg clk = 0;
    reg rst = 1;
    reg start = 0;
    reg [3:0] a = 4'd0;
    reg [3:0] b = 4'd0;
    wire [7:0] product;
    wire done;

    nhan_cong_dich_phai_4bit dut(
        .clk(clk),
        .rst(rst),
        .start(start),
        .a(a),
        .b(b),
        .product(product),
        .done(done)
    );

    always #10 clk = ~clk;

    initial begin
        $dumpfile("nhan_cong_dich_phai_4bit.vcd");
        $dumpvars(0, tb_nhan_cong_dich_phai_4bit);
    end

    task check_mul;
        input [3:0] va;
        input [3:0] vb;
        integer k;
        integer seen;
        reg [7:0] exp;
        begin
            exp = va * vb;
            @(negedge clk);
            a = va;
            b = vb;
            start = 1'b1;
            @(posedge clk); #1;
            if (^done === 1'bx || ^product === 1'bx) begin
                $display("SPEC2RTL_FAIL mul %0d*%0d X/Z after start", va, vb);
                $finish;
            end
            @(negedge clk);
            start = 1'b0;
            // Doi gia tri tren cong sau khi start=0 de kiem tra mach da chot a, b vao thanh ghi
            a = 4'd0;
            b = 4'd0;
            seen = 0;
            for (k = 1; k <= 10; k = k + 1) begin
                @(posedge clk); #1;
                if (^done === 1'bx || ^product === 1'bx) begin
                    $display("SPEC2RTL_FAIL mul %0d*%0d cyc=%0d X/Z detected product=%b done=%b", va, vb, k, product, done);
                    $finish;
                end
                if (done === 1'b1) begin
                    seen = seen + 1;
                    if (product !== exp) begin
                        $display("SPEC2RTL_FAIL mul %0d*%0d cyc=%0d expected=%0d actual=%0d", va, vb, k, exp, product);
                        $finish;
                    end
                end
            end
            if (seen !== 1) begin
                $display("SPEC2RTL_FAIL mul %0d*%0d done_pulses=%0d (expected exactly 1 pulse and return to IDLE)", va, vb, seen);
                $finish;
            end
        end
    endtask

    initial begin
        @(posedge clk); #1;
        @(posedge clk); #1;
        if (done !== 1'b0 || product !== 8'd0) begin
            $display("SPEC2RTL_FAIL reset failed: done=%b product=%0d", done, product);
            $finish;
        end

        @(negedge clk);
        rst = 1'b0;

        // Kiem tra dung yen o IDLE khi start=0
        repeat (3) begin
            @(posedge clk); #1;
            if (done !== 1'b0) begin
                $display("SPEC2RTL_FAIL spurious done=1 while start=0 in IDLE");
                $finish;
            end
        end

        check_mul(4'd0, 4'd9);
        check_mul(4'd1, 4'd1);
        check_mul(4'd5, 4'd3);
        check_mul(4'd7, 4'd6);
        check_mul(4'd15, 4'd15);

        $display("SPEC2RTL_PASS");
        $finish;
    end
endmodule
