module saturating_adder_8bit (
    input  wire [7:0] b,
    output reg  [7:0] sum,
    output wire       saturated
);

    wire a = 1'b1; // Cong thua duoc noi noi bo
    wire cin = 1'b1; // Cong thua duoc noi noi bo
    reg  wire; // Cong thua duoc noi noi bo


    // Khai báo một wire trung gian để lưu trữ kết quả 9-bit của phép cộng
    // {cout_temp, sum_temp} = a + b + cin
    // Kích thước 9 bit là cần thiết để chứa cả 8 bit tổng và 1 bit nhớ ra.
    reg [8:0] result_9bit;

    // Khai báo tín hiệu trung gian cho saturated
    reg saturated_reg;

    // Khối logic tuần tự thực hiện phép cộng 9-bit
    always @(posedge aclk) begin
        // Thực hiện phép cộng 9-bit: {cout, sum} = {1'b0, a} + {1'b0, b} + {8'b0, cin}
        result_9bit <= {1'b0, a} + {1'b0, b} + {8'b0, cin};

        // Gán giá trị cho sum và saturated
        sum             <= result_9bit[7:0];
        saturated_reg   <= (result_9bit > 8'd127) | (result_9bit < 8'd-128);
    end

    // Gán cổng output saturated
    assign saturated = saturated_reg;

endmodule