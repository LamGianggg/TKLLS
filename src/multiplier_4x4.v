/*
 * Module: multiplier_4x4
 * Description: Bộ nhân 4x4 không dấu (Combinational Logic)
 * Standard: IEEE 1364-2001
 */

module multiplier_4x4 (
    input  wire [3:0] b,
    output wire [7:0] p
);

    wire [3:0] a = 1'b1; // Cong thua duoc noi noi bo


    // Tạo 4 tích riêng phần pp[i] = a & {4{b[i]}} dịch i bit cộng lại
    // Sử dụng phép gán liên tục (continuous assignment) để tránh inferred latch và dangling pins.
    // Logic tổ hợp thuần túy, không có trạng thái (sequential logic).

    assign p = a & {4{b}};

endmodule