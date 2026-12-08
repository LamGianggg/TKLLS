/*
 * Module: bcd_to_7seg_anode
 * Description: Bộ giải mã BCD sang LED 7 đoạn Anode (Active-low).
 * Standard: IEEE 1364-2001
 */

module bcd_to_7seg_anode (
    input  wire [3:0] bcd,
    output reg  [6:0] seg
);

    // Logic giải mã BCD sang mã 7 đoạn (Active-low)
    // Sử dụng always @(*) để đảm bảo tính tường minh của mạch tổ hợp.
    always @(*) begin
        case (bcd)
            4'd0: seg = 7'b1000000; // a,b,c,d,e,f
            4'd1: seg = 7'b1111001; // b,c
            4'd2: seg = 7'b0100100; // a,b,d,e,g
            4'd3: seg = 7'b0110000; // a,b,c,d,g
            4'd4: seg = 7'b0011001; // b,c,f,g
            4'd5: seg = 7'b0010010; // a,c,d,f,g
            4'd6: seg = 7'b0000010; // a,c,d,e,f,g
            4'd7: seg = 7'b1111000; // a,b,c
            4'd8: seg = 7'b0000000; // a,b,c,d,e,f,g
            4'd9: seg = 7'b0010000; // a,b,c,d,f,g
            default:    seg = 7'b1111111;     // Không hợp lệ (tắt tất cả)
        endcase
    end

endmodule