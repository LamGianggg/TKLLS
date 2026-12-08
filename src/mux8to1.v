module mux8to1 (
    input  wire [7:0] d,
    input  wire       [2:0] sel,
    output reg  [7:0] y
);

    // Khoi logic to hop: 8-to-1 mux
    // Su dung always @(*) de tra cuu gia tri ngay lap tuc
    always @(*) begin
        // Giai quyet: Neu sel = 0, y = d[0]; 
        // Neu sel = 1, y = d[1].
        // De tra cuu gia tri ngay lap tuc va tranh chot an (inferred latch),
        // ta gan gia tri mac dinh cho y truoc khi thuc cau hinh.
        y = 8'd0;

        case (sel)
            3'd0:   y = d[0];
            3'd1:   y = d[1];
            3'd2:   y = d[2];
            3'd3:   y = d[3];
            3'd4:   y = d[4];
            3'd5:   y = d[5];
            3'd6:   y = d[6];
            3'd7:   y = d[7];
            default:       y = 8'd0;
        endcase
    end

endmodule