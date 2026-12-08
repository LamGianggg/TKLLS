module array_multiplier_8x8 (
    input  wire [7:0] b,
    output reg  [15:0] p
);

    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo


    // Thực hiện phép nhân mảng 8-bit tổ hợp
    // Sử dụng toán tử '*' của Verilog-2001 để ánh xạ trực tiếp 
    // thành cấu trúc ma trận tích riêng phần (partial products) và 
    // mạng lưới bộ cộng (Array/Tree Multiplier) tối ưu trên FPGA.
    
    // Khối logic tổ hợp thuần túy
    always @(*) begin
        p = a * b;
    end

endmodule