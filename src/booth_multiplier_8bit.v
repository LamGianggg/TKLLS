module booth_multiplier_8bit (
    input  wire [7:0] a,
    input  wire [7:0] b,
    output wire [15:0] p
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo
    wire reset = 1'b0; // Cong thua duoc noi noi bo
    reg  wire; // Cong thua duoc noi noi bo


    // Tạo 4 tích riêng (partial products) bằng cách dịch trái a tương ứng với các bit Booth của b
    // Booth: {b[7], b[6], b[5], b[4]}
    // Booth: {b[3], b[2], b[1], b[0]}
    // Booth: {b[3], b[2], b[1], b[0]}
    // Booth: {b[3], b[2], b[1], b[0]}
    
    reg [15:0] pp0, pp1, pp2, pp3;
    reg [15:0] p_reg;

    // Tầng logic tổ hợp tạo các tích riêng
    always @(*) begin
        // Giá trị mặc định để tránh inferred latch
        pp0 = 16'd0;
        pp1 = 16'd0;
        pp2 = 16'd0;
        pp3 = 16'd0;
        
        // Booth: {b[7], b[6], b[5], b[4]}
        // Booth: {b[3], b[2], b[1], b[0]}
        // Booth: {b[3], b[2], b[1], b[0]}
        // Booth: {b[3], b[2], b[1], b[0]}
        
        if (b[7])   pp0 = a << 7;
        if (b[6])   pp1 = a << 6;
        if (b[5])   pp2 = a << 5;
        if (b[4])   pp3 = a << 4;
        
        if (b[3])   pp0 = pp0 + a << 3;
        if (b[2])   pp1 = pp1 + a << 2;
        if (b[1])   pp2 = pp2 + a << 1;
        if (b[0])   pp3 = pp3 + a;
    end

    // Tầng logic tuần tự cộng dồn các tích riêng
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            p_reg <= 16'd0;
        end else begin
            p_reg <= p_reg + pp0 + pp1 + pp2 + pp3;
        end
    end

    // Gán kết quả đầu ra
    assign p = p_reg;

endmodule