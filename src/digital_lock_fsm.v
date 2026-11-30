module digital_lock_fsm (
    input  wire       clk,
    input  wire       rst,
    input  wire [3:0] key_code,
    input  wire       enter_btn,
    output reg        unlocked,
    output reg        alarm,
    output reg  [1:0] attempts_left,
    output wire [2:0] state_out
);

    // Định nghĩa trạng thái FSM
    parameter S_INIT   = 3'd0;
    parameter S_DIGIT1 = 3'd1;
    parameter S_DIGIT2 = 3'd2;
    parameter S_DIGIT3 = 3'd3;
    parameter S_PASS   = 3'd4;
    parameter S_ALARM  = 3'd5;

    // Password Preset: 1 - 2 - 3
    localparam PASS_1 = 4'd1;
    localparam PASS_2 = 4'd2;
    localparam PASS_3 = 4'd3;
    localparam PASS_4 = 4'd0;

    reg [2:0] state, next_state;
    reg [1:0] attempts_left_reg;
    reg [2:0] unlock_timer;

    // Khối tuần tự: Cập nhật trạng thái và bộ đếm
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            state        <= S_INIT;
            unlocked     <= 1'b0;
            alarm        <= 1'b0;
            attempts_left_reg <= 2'd3;
            unlock_timer  <= 3'd0;
        end else begin
            // Cập nhật trạng thái FSM
            next_state <= state;
            if (state == S_INIT) begin
                if (key_code == PASS_1) begin
                    next_state <= S_DIGIT1;
                end else if (key_code == PASS_2) begin
                    next_state <= S_DIGIT2;
                end else if (key_code == PASS_3) begin
                    next_state <= S_DIGIT3;
                end else begin
                    next_state <= S_INIT;
                end
            end else if (state == S_DIGIT1) begin
                if (key_code == PASS_2) begin
                    next_state <= S_DIGIT2;
                end else begin
                    next_state <= S_INIT;
                end
            end else if (state == S_DIGIT2) begin
                if (key_code == PASS_3) begin
                    next_state <= S_DIGIT3;
                end else begin
                    next_state <= S_INIT;
                end
            end else if (state == S_DIGIT3) begin
                if (key_code == PASS_4) begin
                    next_state <= S_PASS;
                end else begin
                    next_state <= S_INIT;
                end
            end else if (state == S_PASS) begin
                if (enter_btn) begin
                    next_state <= S_ALARM;
                end else begin
                    next_state <= S_INIT;
                end
            end else if (state == S_ALARM) begin
                next_state <= S_ALARM;
            end

            // Cập nhật bộ đếm
            if (state == S_ALARM) begin
                unlock_timer <= 3'd0;
            end else if (state == S_PASS) begin
                if (enter_btn) begin
                    unlock_timer <= unlock_timer + 1'b1;
                    if (unlock_timer == 3'd5) begin
                        next_state <= S_ALARM;
                    end
                end
            end

            // Cập nhật trạng thái đầu ra
            state        <= next_state;
            unlocked     <= (state == S_PASS);
            alarm        <= (state == S_ALARM);
            attempts_left_reg <= attempts_left;
        end
    end

    // Khối tổ hợp: Cập nhật attempts_left
    always @(*) begin
        if (state == S_ALARM) begin
            attempts_left = 2'd0;
        end else if (state == S_INIT) begin
            attempts_left = attempts_left_reg;
        end else if (state == S_ALARM) begin
            attempts_left = attempts_left_reg;
        end else if (state == S_PASS) begin
            if (enter_btn) begin
                if (attempts_left_reg == 2'd0) begin
                    attempts_left = 2'd0;
                end else begin
                    attempts_left = attempts_left_reg - 1'd1;
                end
            end else begin
                attempts_left = attempts_left_reg;
            end
        end else begin
            attempts_left = attempts_left_reg;
        end
    end

    // Gán đầu ra
    assign state_out      = state;
endmodule