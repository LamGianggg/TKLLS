`timescale 1ns/1ps

module group3_tb;
    reg clk = 0;
    always #5 clk = ~clk;

    integer total_pass = 0;
    integer total_fail = 0;

    task check_cond;
        input cond;
        input [8*40-1:0] name;
        begin
            if (cond) total_pass = total_pass + 1;
            else begin
                total_fail = total_fail + 1;
                $display("[FAIL] %0s at %0t", name, $time);
            end
        end
    endtask

    reg rst_n;

    // 1. UART TX
    reg u_start; reg [7:0] u_data; wire u_tx, u_busy, u_done;
    uart_tx #(.CLKS_PER_BIT(4)) u_uart (
        .clk(clk), .rst_n(rst_n), .tx_start(u_start), .tx_data(u_data),
        .tx(u_tx), .tx_busy(u_busy), .tx_done(u_done)
    );

    // 2. SPI Master (loopback MOSI -> MISO)
    reg s_start; reg [7:0] s_tx; wire [7:0] s_rx; wire s_done, s_cs_n, s_sclk, s_mosi;
    spi_master #(.HALF_CLK_DIV(2)) u_spi (
        .clk(clk), .rst_n(rst_n), .start(s_start), .tx_data(s_tx),
        .rx_data(s_rx), .done(s_done), .cs_n(s_cs_n), .sclk(s_sclk),
        .mosi(s_mosi), .miso(s_mosi) // loopback
    );

    // 3. GPIO Port 8-bit
    reg  [7:0] g_dir, g_out;
    wire [7:0] g_in;
    wire [7:0] g_pins;
    reg  [7:0] ext_drive;
    assign g_pins[3:0] = (!g_dir[0]) ? ext_drive[3:0] : 4'bz;
    gpio_port_8bit u_gpio (.dir(g_dir), .out_data(g_out), .in_data(g_in), .pins(g_pins));

    reg [9:0] uart_frame;
    integer i;

    initial begin
        rst_n = 0; u_start = 0; u_data = 8'h00;
        s_start = 0; s_tx = 8'h00;
        g_dir = 8'hF0; g_out = 8'hA5; ext_drive = 8'h0C;
        @(posedge clk); @(posedge clk);
        rst_n = 1;
        @(posedge clk);

        // Test 1: UART TX (send 0xA5 -> LSB first: 0, 1,0,1,0,0,1,0,1, 1)
        u_data = 8'hA5; u_start = 1; @(posedge clk);
        u_start = 0;
        // Sample 10 bits at middle of each 4-clk bit period
        for (i = 0; i < 10; i = i + 1) begin
            repeat (2) @(posedge clk);
            uart_frame[i] = u_tx;
            repeat (2) @(posedge clk);
        end
        check_cond(uart_frame[0] === 1'b0, "uart_start_bit");
        check_cond(uart_frame[8:1] === 8'hA5, "uart_data_0xA5");
        check_cond(uart_frame[9] === 1'b1, "uart_stop_bit");

        // Test 2: SPI Master loopback 0x5A
        s_tx = 8'h5A; s_start = 1; @(posedge clk);
        s_start = 0;
        wait(s_done == 1'b1);
        @(posedge clk); #1;
        check_cond(s_rx === 8'h5A && s_cs_n === 1'b1, "spi_loopback_0x5A");

        // Test 3: GPIO Port 8-bit (upper 4 output, lower 4 input)
        #1;
        check_cond(g_pins[7:4] === 4'hA, "gpio_output_upper");
        check_cond(g_in[3:0] === 4'hC, "gpio_input_lower");

        $display("GROUP 3 SUMMARY: PASS=%0d, FAIL=%0d", total_pass, total_fail);
        $finish;
    end
endmodule
