module shift_reg_universal_4bit (
    input  wire       rst,
    input  wire [1:0] mode,
    input  wire       sr_in,
    input  wire [3:0] pin,
    output reg  [3:0] q
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo
    wire sl_in = 1'b1; // Cong thua duoc noi noi bo


    // Khối tuần tự: Nạp song song hoặc dịch nối tiếp
    always @(posedge clk) begin
        if (rst) begin
            // Reset đồng bộ tích cực cao
            q <= 4'd0;
        end else begin
            // Logic điều khiển dựa trên mode
            case (mode)
                2'd0: begin
                    // Giữ nguyên trạng thái (Hold)
                    q <= q;
                end
                2'd1: begin
                    // Dịch phải: bit sr_in vào MSB, dịch các bit còn lại sang phải
                    q <= {sr_in, q[3:1]};
                end
                2'd2: begin
                    // Dịch trái: bit sl_in vào LSB, dịch các bit còn lại sang trái
                    q <= {q[2:0], sl_in};
                end
                2'd3: begin
                    // Nạp song song
                    q <= pin;
                end
                default: begin
                    // Trạng thái mặc định để tránh latch ẩn
                    q <= q;
                end
            endcase
        end
    end

endmodule