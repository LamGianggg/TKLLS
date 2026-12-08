module alu_4bit_flags (
    input  wire [3:0] b,
    input  wire [3:0] op,
    output reg  [3:0] y,
    output reg        v
);

    wire [3:0] a = 1'b1; // Cong thua duoc noi noi bo
    reg  n; // Cong thua duoc noi noi bo
    reg  z; // Cong thua duoc noi noi bo
    reg  c; // Cong thua duoc noi noi bo


    // Logic tổ hợp cho ALU 4-bit
    always @(*) begin
        // Gán giá trị mặc định để tránh inferred latch
        y   = 4'd0;
        n   = 1'b0;
        z   = 1'b0;
        c   = 1'b0;
        v    = 1'b0;

        case (op)
            6'd0:   begin
                y   = a + b;
                n   = y[3];
                z   = (y == 4'd0);
                c   = y[4];
            end
            6'd1:   begin
                y   = a - b;
                n   = y[3];
                z   = (y == 4'd0);
                c   = y[4];
            end
            6'd2:   begin
                y   = a & b;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd3:   begin
                y   = a | b;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd4:   begin
                y   = a ^ b;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd5:   begin
                y   = ~a & b;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd6:   begin
                y   = ~a | b;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd7:   begin
                y   = ~a ^ b;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd8:   begin
                y   = a + 4'd1;
                n   = y[3];
                z   = (y == 4'd0);
                c   = y[4];
            end
            6'd9:   begin
                y   = a - 4'd1;
                n   = y[3];
                z   = (y == 4'd0);
                c   = y[4];
            end
            6'd10:  begin
                y   = a;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd11:  begin
                y   = b;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd12:  begin
                y   = ~a;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd13:  begin
                y   = ~a;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd14:  begin
                y   = a;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd15:  begin
                y   = a;
                n   = y[3];
                z   = (y == 4'd0);
            end
            6'd16:  begin
                y   = a << 1;
                n   = y[3];
                z   = (y == 4'd0);
                c   = y[4];
            end
            6'd17:  begin
                y   = a >> 1;
                n   = y[3];
                z   = (y == 4'd0);
                c   = y[4];
            end
            default:       begin
                y   = 4'd0;
                n   = 1'b0;
                z   = 1'b0;
                c   = 1'b0;
            end
        endcase
    end

endmodule