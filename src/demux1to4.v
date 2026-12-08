module demux1to4_8bit (
    input  wire [7:0] din,
    input  wire [1:0] sel
);

    reg  [7:0] y0; // Cong thua duoc noi noi bo
    reg  [7:0] y1; // Cong thua duoc noi noi bo
    reg  [7:0] y2; // Cong thua duoc noi noi bo
    reg  [7:0] y3; // Cong thua duoc noi noi bo


    // Khoi logic to hop: 1-to-4 demux
    // Su dung always @(*) de tra cuu gia tri ngay lap tuc
    always @(*) begin
        // Giai quyet: Neu sel = 2'b00, y0 = din; 
        // Neu sel = 2'b01, y1 = din; 
        // Neu sel = 2'b10, y2 = din; 
        // Neu sel = 2'b11, y3 = din.
        // De tra cuu gia tri ngay lap tuc va tranh chot an (inferred latch),
        // ta gan gia tri mac dinh cho y truoc khi thuc cau hinh.
        
        // Gán giá trị mặc định để tránh Inferred Latch
        y0 = 8'd0;
        y1 = 8'd0;
        y2 = 8'd0;
        y3 = 8'd0;

        if (sel) begin
            y0 = din;
        end else begin
            y1 = din;
        end

        if (sel[1]) begin
            y2 = din;
        end else begin
            y3 = din;
        end
    end

endmodule