`timescale 1ns/1ps

// 1. UART TX (8N1)
module uart_tx #(
    parameter CLKS_PER_BIT = 4
)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire       tx_start,
    input  wire [7:0] tx_data,
    output reg        tx,
    output reg        tx_busy,
    output reg        tx_done
);
    localparam IDLE  = 2'd0,
               START = 2'd1,
               DATA  = 2'd2,
               STOP  = 2'd3;

    reg [1:0]  state;
    reg [15:0] clk_cnt;
    reg [2:0]  bit_idx;
    reg [7:0]  shreg;

    always @(posedge clk) begin
        if (!rst_n) begin
            state   <= IDLE;
            tx      <= 1'b1;
            tx_busy <= 1'b0;
            tx_done <= 1'b0;
            clk_cnt <= 16'd0;
            bit_idx <= 3'd0;
            shreg   <= 8'd0;
        end else begin
            tx_done <= 1'b0;
            case (state)
                IDLE: begin
                    tx <= 1'b1;
                    if (tx_start) begin
                        tx_busy <= 1'b1;
                        shreg   <= tx_data;
                        clk_cnt <= 16'd0;
                        state   <= START;
                    end else begin
                        tx_busy <= 1'b0;
                    end
                end
                START: begin
                    tx <= 1'b0;
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 16'd0;
                        bit_idx <= 3'd0;
                        state   <= DATA;
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;
                    end
                end
                DATA: begin
                    tx <= shreg[bit_idx];
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 16'd0;
                        if (bit_idx == 3'd7)
                            state <= STOP;
                        else
                            bit_idx <= bit_idx + 3'd1;
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;
                    end
                end
                STOP: begin
                    tx <= 1'b1;
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 16'd0;
                        tx_busy <= 1'b0;
                        tx_done <= 1'b1;
                        state   <= IDLE;
                    end else begin
                        clk_cnt <= clk_cnt + 16'd1;
                    end
                end
                default: state <= IDLE;
            endcase
        end
    end
endmodule

// 2. SPI Master (Mode 0: CPOL=0, CPHA=0, MSB-first, 8-bit)
module spi_master #(
    parameter HALF_CLK_DIV = 2
)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire       start,
    input  wire [7:0] tx_data,
    output reg  [7:0] rx_data,
    output reg        done,
    output reg        cs_n,
    output reg        sclk,
    output reg        mosi,
    input  wire       miso
);
    localparam IDLE     = 2'd0,
               TRANSFER = 2'd1,
               FINISH   = 2'd2;

    reg [1:0] state;
    reg [7:0] div_cnt;
    reg [2:0] bit_cnt;
    reg [7:0] tx_shreg;
    reg [7:0] rx_shreg;

    always @(posedge clk) begin
        if (!rst_n) begin
            state    <= IDLE;
            cs_n     <= 1'b1;
            sclk     <= 1'b0;
            mosi     <= 1'b0;
            rx_data  <= 8'd0;
            done     <= 1'b0;
            div_cnt  <= 8'd0;
            bit_cnt  <= 3'd7;
            tx_shreg <= 8'd0;
            rx_shreg <= 8'd0;
        end else begin
            done <= 1'b0;
            case (state)
                IDLE: begin
                    cs_n <= 1'b1;
                    sclk <= 1'b0;
                    if (start) begin
                        cs_n     <= 1'b0;
                        tx_shreg <= tx_data;
                        mosi     <= tx_data[7];
                        bit_cnt  <= 3'd7;
                        div_cnt  <= 8'd0;
                        state    <= TRANSFER;
                    end
                end
                TRANSFER: begin
                    if (div_cnt == HALF_CLK_DIV - 1) begin
                        div_cnt <= 8'd0;
                        sclk    <= ~sclk;
                        if (sclk == 1'b0) begin
                            // Rising edge of SCLK: sample MISO
                            rx_shreg <= {rx_shreg[6:0], miso};
                        end else begin
                            // Falling edge of SCLK: shift out next MOSI bit
                            if (bit_cnt == 3'd0) begin
                                state <= FINISH;
                            end else begin
                                bit_cnt  <= bit_cnt - 3'd1;
                                mosi     <= tx_shreg[bit_cnt - 3'd1];
                            end
                        end
                    end else begin
                        div_cnt <= div_cnt + 8'd1;
                    end
                end
                FINISH: begin
                    cs_n    <= 1'b1;
                    sclk    <= 1'b0;
                    rx_data <= rx_shreg;
                    done    <= 1'b1;
                    state   <= IDLE;
                end
                default: state <= IDLE;
            endcase
        end
    end
endmodule

// 3. GPIO Port 8-bit (dir: 1=output, 0=input)
module gpio_port_8bit (
    input  wire [7:0] dir,
    input  wire [7:0] out_data,
    output wire [7:0] in_data,
    inout  wire [7:0] pins
);
    genvar i;
    generate
        for (i = 0; i < 8; i = i + 1) begin : gen_gpio
            assign pins[i]    = dir[i] ? out_data[i] : 1'bz;
            assign in_data[i] = pins[i];
        end
    endgenerate
endmodule
