module add_sub_8bit (
    input  wire [7:0] b,
    input  wire       sub,
    output wire [7:0] result,
    output wire       cout,
    output wire       overflow
);

    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo


    // Biến trung gian cho phép cộng 9-bit (a + b + cin)
    // {cout, result} = a + b + sub + {8{sub}}
    wire [8:0] sum_9bit;

    // Logic cộng 9-bit: a + b + sub + {8{sub}}
    // Nếu sub = 1, ta thực hiện phép trừ bằng cách đảo bit b trước khi cộng.
    assign sum_9bit = {1'b0, a} + {1'b0, b} + {8{sub}} + sub;

    // Gán kết quả 8-bit thấp nhất cho output result
    assign result = sum_9bit[7:0];

    // Gán bit nhớ ra (cout) từ bit 8 của kết quả 9-bit
    assign cout = sum_9bit[8];

    // Logic xác định tràn số (Overflow):
    // Tràn số xảy ra khi:
    // 1. Cộng: (A dương + B dương = Âm) hoặc (A âm + B âm = Dương)
    // 2. Trừ: (A dương - B âm = Âm) hoặc (A âm - B dương = Dương)
    // Công thức tổng quát: (A[7] == B[7]) && (result[7] != A[7])
    // hoặc (A[7] != B[7]) && (result[7] == A[7])
    assign overflow = (a[7] == b[7]) ? (result[7] != a[7]) : 
                      (a[7] != b[7]) ? (result[7] == a[7]) : 
                      1'b0;

endmodule