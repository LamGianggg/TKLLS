module subtractor_8bit (
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire       bin,
    output reg  [7:0] diff,
    output reg            bout
);

    // Sử dụng thanh ghi trung gian 9-bit để thực hiện phép trừ có mượn
    // {1'b0, a} - {1'b0, b} - bin
    // Bit thứ 8 (MSB) của kết quả 9-bit chính là bit mượn (bout)
    
    reg [8:0] result_reg;

    // Logic tuần tự: cập nhật trung gian
    always @(posedge clk) begin
        result_reg <= {1'b0, a} - {1'b0, b} - bin;
    end

    // Gán kết quả ra các cổng output
    // diff lấy 8 bit thấp
    assign diff = result_reg[7:0];
    
    // bout lấy bit thứ 8 (MSB)
    assign bout = result_reg[8];

endmodule