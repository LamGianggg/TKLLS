module digital_lock_fsm (
    input wire clk,
    input wire rst,
    input wire [3:0] key_code,
    input wire enter_btn,
    output reg unlocked,
    output reg alarm,
    output reg [1:0] attempts_left,
    output reg [2:0] state_out
);

    // Định nghĩa trạng thái FSM
    parameter IDLE   = 3'b001;
    parameter CHECK_1 = 3'b010;
    parameter CHECK_2 = 3'b011;
    parameter CHECK_3 = 3'b100;
    parameter ALARM       = 3'b101;

    // Mật khẩu cố định: 1, 2, 3
    parameter PASS_0 = 4'd1;
    parameter PASS_1 = 4'd2;
    parameter PASS_2 = 4'd3;

    // Thanh ghi nội bộ
    reg [2:0] current_state, next_state;
    reg [1:0] digit_idx; // Theo dõi vị trí nhập (0, 1, 2)
    reg enter_btn_prev;
    wire enter_pulse;

    // Edge detection cho enter_btn
    assign enter_pulse = enter_btn && !enter_btn_prev;

    // Logic tuần tự: Cập nhật trạng thái và thanh ghi
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            current_state  <= IDLE;
            attempts_left  <= 2'd3;
            digit_idx      <= 2'd0;
            enter_btn_prev <= 1'b0;
        end else begin
            current_state  <= next_state;
            enter_btn_prev <= enter_btn;

            if (current_state == IDLE && enter_pulse) begin
                // Kiểm tra mật khẩu
                if (digit_idx == 2'd0) begin
                    if (key_code == PASS_0) begin
                        next_state <= CHECK_1;
                    end else begin
                        next_state <= IDLE;
                        attempts_left <= attempts_left - 1'd1;
                    end
                end else if (current_state == CHECK_1 && digit_idx == 2'd1) begin
                    if (key_code == PASS_1) begin
                        next_state <= CHECK_2;
                    end else begin
                        next_state <= IDLE;
                        attempts_left <= attempts_left - 1'd1;
                    end
                end else if (current_state == CHECK_2 && digit_idx == 2'd2) begin
                    if (key_code == PASS_2) begin
                        next_state <= CHECK_3;
                        unlocked <= 1'd1;
                    end else begin
                        next_state <= IDLE;
                        attempts_left <= attempts_left - 1'd1;
                    end
                end else begin
                    next_state <= IDLE;
                    attempts_left <= attempts_left - 1'd1;
                end
            end else begin
                next_state <= current_state;
            end
        end
    end

    // Logic tổ hợp: Gán đầu ra
    always @(*) begin
        unlocked  = 1'd0;
        alarm      = 1'd0;
        attempts_left = 2'd3;
        state_out  = 3'd0;

        case (current_state)
            IDLE: begin
                state_out = 3'd1;
                if (enter_pulse) begin
                    state_out = 3'd2;
                end
            end
            CHECK_1: begin
                state_out = 3'd3;
                if (enter_pulse) begin
                    state_out = 3'd4;
                end
            end
            CHECK_2: begin
                state_out = 3'd5;
                if (enter_pulse) begin
                    state_out = 3'd6;
                end
            end
            CHECK_3: begin
                state_out = 3'd7;
                if (enter_pulse) begin
                    unlocked = 1'd1;
                    state_out = 3'd8;
                end
            end
            ALARM: begin
                state_out = 3'd9;
                alarm = 1'd1;
            end
            default: begin
                state_out = 3'd0;
            end
        endcase

        if (attempts_left < 2'd3) begin
            alarm = 1'd1;
        end else begin
            alarm = 1'd0;
        end
    end

endmodule