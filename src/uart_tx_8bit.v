module uart_tx_8bit (
    input  wire       clk,
    input  wire       rst,
    input  wire       tx_start,
    input  wire [7:0] tx_data,
    output reg  tx_serial,
    output reg  tx_busy
);

    // Định nghĩa các trạng thái FSM
    parameter IDLE  = 2'b00;
    parameter START = 2'b01;
    parameter DATA  = 2'b10;
    parameter STOP  = 2'b11;

    // Thanh ghi nội bộ
    reg [1:0] state, next_state;
    reg [7:0] shift_reg;
    reg [2:0] bit_cnt;
    reg [2:0] next_bit_cnt;

    // Khối tuần tự: Cập nhật trạng thái và thanh ghi
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            state     <= IDLE;
            shift_reg <= 8'h00;
            bit_cnt   <= 3'd0;
        end else begin
            state     <= next_state;
            bit_cnt   <= next_bit_cnt;
            if (state == IDLE && tx_start) begin
                shift_reg <= tx_data;
            end else if (state == DATA) begin
                shift_reg <= {1'b0, shift_reg[7:1]}; // Dịch phải LSB trước
            end
        end
    end

    // Khối tổ hợp: Logic chuyển trạng thái và đầu ra
    always @(*) begin
        // Giá trị mặc định để tránh Latch
        next_state   = state;
        next_bit_cnt = bit_cnt;
        tx_serial    = 1'b1;
        tx_busy      = 1'b0;

        case (state)
            IDLE: begin
                tx_busy      = tx_start;
                if (tx_start) begin
                    next_state   = START;
                    next_bit_cnt  = 3'd1; // Start bit
                    shift_reg      <= {1'b0, tx_data}; // Đưa bit MSB vào MSB
                end else begin
                    next_state   = IDLE;
                end
            end

            START: begin
                tx_busy      = 1'b1;
                next_state   = DATA;
                next_bit_cnt  = 3'd8; // 8 Data bits
                tx_serial    = shift_reg[7];
                shift_reg      <= shift_reg << 1;
            end

            DATA: begin
                tx_busy      = 1'b1;
                next_state   = STOP;
                next_bit_cnt  = 3'd1; // Stop bit
                tx_serial    = shift_reg[7];
                shift_reg      <= shift_reg << 1;
            end

            STOP: begin
                tx_busy      = 1'b1;
                next_state   = IDLE;
                tx_serial    = shift_reg[7];
                shift_reg      <= shift_reg << 1;
            end

            default: begin
                next_state   = IDLE;
                next_bit_cnt  = 3'd0;
                tx_serial    = 1'b1;
                tx_busy      = 1'b0;
            end
        endcase
    end

endmodule