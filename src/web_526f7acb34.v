module binary_counter_4bit (
    input wire clk,
    input wire rst,
    input wire up_down,
    input wire enable,
    output reg [3:0] count,
    output wire tc
);

    // Sequential logic for the counter
    // Sử dụng non-blocking assignment (<=) cho logic tuần tự
    always @(posedge clk) begin
        if (rst) begin
            // Synchronous reset: count_reg is set to 0
            count <= 4'd0;
        end else begin
            if (enable) begin
                // Nếu enable là cao, cập nhật giá trị đếm
                if (up_down) begin
                    // Count up: increment count_reg
                    count <= count + 1;
                end else begin
                    // Count down: decrement count_reg
                    count <= count - 1;
                end
            end
            // else: nếu enable là thấp, count_reg giữ nguyên giá trị hiện tại
        end
    end

    // Combinational logic for Terminal Count (tc)
    // tc là 1 khi (up_down=1 và count=15) hoặc (up_down=0 và count=0)
    assign tc = (up_down) ? (count == 4'd15) : (count == 4'd0);

endmodule