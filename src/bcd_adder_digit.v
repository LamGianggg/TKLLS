module bcd_adder_digit (
    input  wire [3:0] b,
    input  wire       cin,
    output reg  [3:0] sum,
    output reg        cout
);

    wire [3:0] a = 1'b1; // Cong thua duoc noi noi bo


    // Tầng logic tổ hợp (Combinational Logic)
    // Tính toán tổng BCD 4-bit và carry-out 2-bit
    wire [4:0] temp_sum;
    wire [1:0] temp_cout;

    // Tính toán tổng nhị phân của 4-bit BCD và 2-bit Cin
    // Kết quả sẽ nằm trong 5-bit (temp_sum[4:0])
    assign temp_sum = a + b + cin + 2'b00;

    // Logic điều khiển carry-out
    // Nếu temp_sum > 15 (9 + 6 + 1), cout = 2'd1
    assign temp_cout = (temp_sum > 5'd15) ? 2'd1 : 2'd0;

    // Gán kết quả cho các thanh ghi (Sequential Logic)
    // Sử dụng non-blocking assignment <= để tránh race condition
    always @(posedge clk) begin
        sum     <= temp_sum[3:0];
        cout    <= temp_cout;
    end

endmodule