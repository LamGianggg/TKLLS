`timescale 1ns/1ps

// 1. Counter Up 8-bit
module counter_up_8bit (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       en,
    output reg  [7:0] count
);
    always @(posedge clk) begin
        if (!rst_n)
            count <= 8'd0;
        else if (en)
            count <= count + 8'd1;
    end
endmodule

// 2. Gray Counter 4-bit
module gray_counter_4bit (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       en,
    output wire [3:0] gray
);
    reg [3:0] bin;
    always @(posedge clk) begin
        if (!rst_n)
            bin <= 4'd0;
        else if (en)
            bin <= bin + 4'd1;
    end
    assign gray = bin ^ (bin >> 1);
endmodule

// 3. Button Debouncer (parameterized stability cycles)
module button_debouncer #(
    parameter STABLE_CYCLES = 4
)(
    input  wire clk,
    input  wire rst_n,
    input  wire btn_in,
    output reg  btn_out
);
    reg sync_0, sync_1;
    reg [15:0] cnt;

    always @(posedge clk) begin
        if (!rst_n) begin
            sync_0  <= 1'b0;
            sync_1  <= 1'b0;
            cnt     <= 16'd0;
            btn_out <= 1'b0;
        end else begin
            sync_0 <= btn_in;
            sync_1 <= sync_0;
            if (sync_1 == btn_out) begin
                cnt <= 16'd0;
            end else begin
                if (cnt >= STABLE_CYCLES - 1) begin
                    btn_out <= sync_1;
                    cnt     <= 16'd0;
                end else begin
                    cnt <= cnt + 16'd1;
                end
            end
        end
    end
endmodule

// 4. PWM Generator (8-bit)
module pwm_gen (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       en,
    input  wire [7:0] duty,
    output reg        pwm_out
);
    reg [7:0] cnt;
    always @(posedge clk) begin
        if (!rst_n) begin
            cnt     <= 8'd0;
            pwm_out <= 1'b0;
        end else if (en) begin
            cnt     <= cnt + 8'd1;
            pwm_out <= (cnt < duty);
        end else begin
            pwm_out <= 1'b0;
        end
    end
endmodule

// 5. Countdown Timer
module timer_countdown (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       start,
    input  wire [7:0] load_val,
    output reg  [7:0] current_val,
    output reg        active,
    output reg        timeout
);
    always @(posedge clk) begin
        if (!rst_n) begin
            current_val <= 8'd0;
            active      <= 1'b0;
            timeout     <= 1'b0;
        end else begin
            timeout <= 1'b0;
            if (start) begin
                if (load_val == 8'd0) begin
                    current_val <= 8'd0;
                    active      <= 1'b0;
                    timeout     <= 1'b1;
                end else begin
                    current_val <= load_val;
                    active      <= 1'b1;
                end
            end else if (active) begin
                if (current_val == 8'd1) begin
                    current_val <= 8'd0;
                    active      <= 1'b0;
                    timeout     <= 1'b1;
                end else begin
                    current_val <= current_val - 8'd1;
                end
            end
        end
    end
endmodule

// 6. Edge Detector (Rising & Falling)
module edge_detector (
    input  wire clk,
    input  wire rst_n,
    input  wire sig_in,
    output wire rising_edge,
    output wire falling_edge
);
    reg sig_d;
    always @(posedge clk) begin
        if (!rst_n)
            sig_d <= 1'b0;
        else
            sig_d <= sig_in;
    end
    assign rising_edge  =  sig_in & ~sig_d;
    assign falling_edge = ~sig_in &  sig_d;
endmodule

// 7. CRC-8 (Poly = 0x07: x^8 + x^2 + x + 1, init = 0x00, byte-wide per valid cycle)
module crc8 (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       clear,
    input  wire       data_valid,
    input  wire [7:0] data_in,
    output reg  [7:0] crc_out
);
    function [7:0] next_crc8;
        input [7:0] crc_in;
        input [7:0] d;
        integer k;
        reg [7:0] c;
        begin
            c = crc_in ^ d;
            for (k = 0; k < 8; k = k + 1) begin
                if (c[7])
                    c = (c << 1) ^ 8'h07;
                else
                    c = (c << 1);
            end
            next_crc8 = c;
        end
    endfunction

    always @(posedge clk) begin
        if (!rst_n || clear)
            crc_out <= 8'h00;
        else if (data_valid)
            crc_out <= next_crc8(crc_out, data_in);
    end
endmodule

// 8. Up/Down Counter with Enable, Reset, and Terminal Count
module up_down_counter #(
    parameter WIDTH = 4
)(
    input  wire             clk,
    input  wire             rst_n,
    input  wire             en,
    input  wire             up_down, // 1 = up, 0 = down
    output reg  [WIDTH-1:0] count,
    output wire             terminal_count
);
    localparam [WIDTH-1:0] MAX_VAL = {WIDTH{1'b1}};

    always @(posedge clk) begin
        if (!rst_n)
            count <= {WIDTH{1'b0}};
        else if (en) begin
            if (up_down)
                count <= count + 1'b1;
            else
                count <= count - 1'b1;
        end
    end

    assign terminal_count = en & ((up_down & (count == MAX_VAL)) | (~up_down & (count == {WIDTH{1'b0}})));
endmodule
