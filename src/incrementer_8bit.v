module incrementer_8bit (
    input  wire [7:0] din,
    input  wire             en,
    output reg  [7:0] dout,
    output reg               carry
);

    // Logic tổ hợp: din + en
    // Tràn: din = 8'hFF và en = 1'b1
    // {carry, dout} = din + en
    always @(*) begin
        dout = din + en;
        carry = (din == 8'hFF) && (en);
    end

endmodule