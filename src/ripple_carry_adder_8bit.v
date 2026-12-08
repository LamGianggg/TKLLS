module ripple_carry_adder_8bit (
    input  wire       WIDTH,
    input  wire       cin,
    output reg        cout,
    output reg        overflow
);

    wire clk = 1'b1; // Cong thua duoc noi noi bo
    wire rst = 1'b0; // Cong thua duoc noi noi bo
    wire [7:0] a = 1'b1; // Cong thua duoc noi noi bo
    wire [7:0] b = 1'b1; // Cong thua duoc noi noi bo
    reg  [7:0] sum; // Cong thua duoc noi noi bo


    // Khai báo parameter WIDTH mặc định là 8
    parameter WIDTH = 8;

    // Khai báo wire trung gian cho phép cộng 9-bit
    // {cout, sum} = a + b + cin
    wire [8:0] result_9bit;

    // Khai báo wire cho overflow
    wire [7:0] a_negated;
    wire [7:0] b_negated;
    wire [7:0] sum_negated;

    // Gán giá trị đảo cho các toán hạng để tính overflow
    assign a_negated  = ~a;
    assign b_negated  = ~b;
    assign sum_negated   = ~sum;

    // Khối tuần tự thực hiện phép cộng 9-bit
    always @(posedge clk or negedge rst) begin
        if (rst) begin
            sum       <= {WIDTH{1'b0}};
            cout      <= 1'b0;
            overflow <= 1'b0;
        end else begin
            // Thực hiện phép cộng 9-bit: {cout, sum} = a + b + cin
            result_9bit <= {1'b0, a} + {1'b0, b} + {8'b0, cin};

            // Gán giá trị cho các đầu ra
            sum       <= result_9bit[7:0];
            cout      <= result_9bit[8];
            overflow <= (a[WIDTH-1] == b[WIDTH-1]) && (sum[WIDTH-1] != a[WIDTH-1]);
        end
    end

endmodule