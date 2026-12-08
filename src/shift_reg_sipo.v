module shift_reg_sipo (
    input wire clk,
    input wire rst,
    input wire en,
    input wire sin,
    output reg [7:0] q
);

    // Khoi tuan tu: Cap nhat thanh ghi tai canh len cua xung clock
    // Reset khong dong bo (asynchronous reset)
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            // Reset toan bo thanh ghi ve 0
            q <= 8'd0;
        end else begin
            if (en) begin
                // Dich trai va nap bit moi vao LSB
                // q[7:1] nhan gia tri cu q[6:0]
                // q[0] nhan gia tri sin
                q <= {q[6:0], sin};
            end else begin
                // Neu en = 0, giu nguyen gia tri hien tai (Hold state)
                q <= q;
            end
        end
    end

endmodule