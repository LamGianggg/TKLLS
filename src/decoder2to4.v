module decoder2to4 (
    input  [1:0] a,
    input                  en,
    output reg              [3:0] y
);

    always @(*) begin
        // Gán giá trị mặc định để tránh inferred latch
        y = 4'd0;
        
        if (en) begin
            case (a)
                2'd0:   y = 4'd1;
                2'd1:   y = 4'd2;
                2'd2:   y = 4'd4;
                2'd3:   y = 4'd8;
                default:         y = 4'd0;
            endcase
        end
        else begin
            y = 4'd0;
        end
    end

endmodule