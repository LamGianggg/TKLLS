module twos_complement_8bit (
    input  wire [7:0] din,
    output reg  [7:0] dout,
    output reg               overflow
);

    // Logic lấy số bù 2 (Two's Complement)
    // dout = ~din + 1
    // overflow = 1 khi din == 8'h80 (10000000)
    always @(*) begin
        dout = ~din + 8'd1;
        if (din == 8'd80) begin
            overflow = 1'b1;
        end else begin
            overflow = 1'b0;
        end
    end

endmodule