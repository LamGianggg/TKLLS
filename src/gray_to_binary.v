module gray_to_binary (
    input  wire       WIDTH
);

    wire [7:0] gray = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] bin; // Cong thua duoc noi noi bo


    // Sequential logic for Gray to Binary conversion
    // Using a for loop to iterate through each bit position
    // and compute the binary value based on the Gray code input.
    // This implementation is synthesizable and avoids inferred latches.

    integer i;
    reg [7:0] bin_reg;

    always @(posedge gray or posedge gray[0]) begin
        if (gray[0] == 1'b1) begin
            bin_reg <= gray;
        end else begin
            for (i = 0; i < 8; i = i + 1) begin
                bin_reg[i] <= bin_reg[i] ^ gray[i];
            end
        end
    end

    assign bin = bin_reg;

endmodule