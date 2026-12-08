module mux4to1 (
    input  wire       WIDTH,
    input  wire [1:0] sel
);

    wire [7:0] d0 = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] d1 = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] d2 = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] d3 = 1'b1; // Cong thua duoc noi noi bo
    reg  [7:0] y; // Cong thua duoc noi noi bo


    // Khoi logic to hop: 4-to-1 mux
    // Su dung always @(*) de tra cuu gia tri ngay lap tuc
    always @(*) begin
        // Giai quyet: Neu sel = 2'b00, y = d0; 
        // Neu sel = 2'b01, y = d1.
        // Neu sel = 2'b10, y = d2.
        // Neu sel = 2'b11, y = d3.
        // De tra cuu gia tri ngay lap tuc va tranh chot an (inferred latch),
        // ta gan gia tri mac dinh cho y truoc khi thuc cau hinh.
        y = 8'd0;

        case (sel)
            2'b00:   y = d0;
            2'b01:   y = d1;
            2'b10:   y = d2;
            2'b11:   y = d3;
            default:          y = 8'd0;
        endcase
    end

endmodule