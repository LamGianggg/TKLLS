module shift_reg_bidirectional_8bit (
    input  wire       rst,
    input  wire       en,
    input  wire       dir,
    input  wire       sin,
    output reg  [7:0] q,
    output reg        sout
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo


    // Khoi logic thanh ghi 8-bit dịch hai chieu
    // dir = 0: Dich trai (Shift Left)
    // dir = 1: Dich phai (Shift Right)
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            // Reset thanh ghi 8-bit về 0
            q   <= 8'd0;
            sout  <= 1'b0;
        end else begin
            if (en) begin
                case (dir)
                    1'b0: begin
                        // Dich trai: Bit LSB (q[0]) = sin
                        // q[7:1] = q[6:0]
                        q   <= {q[6:0], sin};
                        sout  <= q[0];
                    end
                    1'b1: begin
                        // Dich phai: Bit MSB (q[7]) = sin
                        // q[6:0] = q[7:1]
                        q   <= {sin, q[7:1]};
                        sout  <= q[7];
                    end
                    default: begin
                        // Trang thai an danh (Hold state)
                        q   <= q;
                        sout  <= sout;
                    end
                endcase
            end else begin
                // Khi en = 0, thanh ghi giữ nguyên trạng thái
                q   <= q;
                sout  <= sout;
            end
        end
    end

endmodule