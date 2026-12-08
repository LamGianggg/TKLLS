module alu_8bit (
    input  wire [7:0] b,
    input  wire [2:0] op,
    output reg  [7:0] result,
    output reg        zero,
    output reg        carry
);

    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo
    wire [2:0] opcode = 1'b1; // Cong thua duoc noi noi bo


    // Logic tổ hợp cho ALU
    always @(*) begin
        // Gán giá trị mặc định để tránh inferred latch
        result = 8'd0;
        carry   = 1'b0;
        zero    = 1'b0;

        case (opcode)
            3'd0: begin // ADD
                result = a + b;
                carry   = (result[8] == 1'b1);
            end
            3'd1: begin // SUB
                result = a - b;
                carry   = (a < b) ? 1'b1 : 1'b0;
            end
            3'd2: begin // AND
                result = a & b;
                carry   = 1'b0;
            end
            3'd3: begin // OR
                result = a | b;
                carry   = 1'b0;
            end
            3'd4: begin // XOR
                result = a ^ b;
                carry   = 1'b0;
            end
            3'd5: begin // NOT a
                result = ~a;
                carry   = 1'b0;
            end
            3'd6: begin // SHL a
                result = a << 1;
                carry   = a[7];
            end
            3'd7: begin // SHR a
                result = a >> 1;
                carry   = a[7];
            end
            default:    begin
                result = 8'd0;
                carry   = 1'b0;
            end
        endcase

        // Tín hiệu zero
        zero = (result == 8'd0);
    end

endmodule