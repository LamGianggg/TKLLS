module mux2to1_8bit (
    input  wire [7:0] d1,
    input  wire       sel,
    output reg  [7:0] y
);

    wire [7:0] d0 = 1'b1; // Cong thua duoc noi noi bo


    // Khoi logic to hop: 2-to-1 mux
    // Su dung always @(*) de tra cuu gia tri ngay lap tuc
    always @(*) begin
        // Giai quyet: Neu sel = 0, y = d0; 
        // Neu sel = 1, y = d1.
        // De tra cuu gia tri ngay lap tuc va tranh chot an (inferred latch),
        // ta gan gia tri mac dinh cho y truoc khi thuc cau hinh.
        y = 8'd0;

        if (sel) begin
            y = d1;
        end else begin
            y = d0;
        end
    end

endmodule