module bin_to_bcd_8bit (
    input  wire [7:0] bin,
    output reg  [3:0] ones
);

    reg  [3:0] hundreds; // Cong thua duoc noi noi bo
    reg  [3:0] tens; // Cong thua duoc noi noi bo


    // Tầng xử lý (Pipeline Stage)
    // Stage 0: Input
    // Stage 1 đến 8: Double Dabble logic
    // Stage 9: Output assignment

    reg [19:0] stage [8:0];
    integer i;

    // Khởi tạo tầng đầu tiên với giá trị input
    always @(*) begin
        stage[0] = {12'b0, bin};
        
        for (i = 0; i < 8; i = i + 1) begin
            // Kiểm tra hàng trăm (bits 19:16)
            if (stage[i][19:16] > 4)
                stage[i+1][19:16] = stage[i][19:16] + 3;
            else
                stage[i+1][19:16] = stage[i][19:16];
            
            // Kiểm tra hàng chục (bits 15:12)
            if (stage[i][15:12] > 4)
                stage[i+1][15:12] = stage[i][15:12] + 3;
            else
                stage[i+1][15:12] = stage[i][15:12];
            
            // Kiểm tra hàng đơn vị (bits 11:8)
            if (stage[i][11:8] > 4)
                stage[i+1][11:8] = stage[i][11:8] + 3;
            else
                stage[i+1][11:8] = stage[i][11:8];
            
            // Dịch trái 1 bit (giữ lại bit thấp nhất của bin_val)
            stage[i+1][7:0] = stage[i][7:0] << 1;
            
            // Chuyển bit dịch từ các nibble BCD
            stage[i+1][19:8] = {stage[i+1][18:8], stage[i][7]};
        end
    end

    // Gán đầu ra
    always @(*) begin
        hundreds  = stage[8][19:16];
        tens        = stage[8][15:12];
        ones        = stage[8][11:8];
    end

endmodule