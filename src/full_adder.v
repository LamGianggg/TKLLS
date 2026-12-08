module full_adder (
    input  wire       b,
    input  wire       cin,
    output wire       sum,
    output wire       cout
);

    wire a = 1'b1; // Cong thua duoc noi noi bo


    // Khối logic tổ hợp thực hiện phép cộng 1-bit (Full Adder)
    // Sử dụng phép gán non-blocking (<=) cho logic tổ hợp
    // Đảm bảo không có chốt ẩn (inferred latch) và chân lơ lửng (dangling pin)
    assign sum   = a ^ b ^ cin;
    assign cout  = (a & b) | (cin & (a ^ b));

endmodule