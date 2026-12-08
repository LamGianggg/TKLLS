`timescale 1ns/1ps

// 1. Vending Machine (Item = 15 cents, accepts 5c and 10c)
module vending_machine (
    input  wire clk,
    input  wire rst_n,
    input  wire coin_5,
    input  wire coin_10,
    output reg  dispense,
    output reg  change_5
);
    localparam S0  = 2'd0,
               S5  = 2'd1,
               S10 = 2'd2;
    reg [1:0] state;

    always @(posedge clk) begin
        if (!rst_n) begin
            state    <= S0;
            dispense <= 1'b0;
            change_5 <= 1'b0;
        end else begin
            dispense <= 1'b0;
            change_5 <= 1'b0;
            case (state)
                S0: begin
                    if (coin_10)     state <= S10;
                    else if (coin_5) state <= S5;
                end
                S5: begin
                    if (coin_10) begin
                        dispense <= 1'b1;
                        state    <= S0;
                    end else if (coin_5) begin
                        state    <= S10;
                    end
                end
                S10: begin
                    if (coin_10) begin
                        dispense <= 1'b1;
                        change_5 <= 1'b1;
                        state    <= S0;
                    end else if (coin_5) begin
                        dispense <= 1'b1;
                        state    <= S0;
                    end
                end
                default: state <= S0;
            endcase
        end
    end
endmodule

// 2. Elevator Controller (3 floors: 0, 1, 2)
module elevator_controller (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [2:0] req_floor, // one-hot or bitmask of requested floors
    output reg  [1:0] cur_floor,
    output reg        dir_up,
    output reg        dir_down,
    output reg        door_open
);
    always @(posedge clk) begin
        if (!rst_n) begin
            cur_floor <= 2'd0;
            dir_up    <= 1'b0;
            dir_down  <= 1'b0;
            door_open <= 1'b0;
        end else begin
            dir_up    <= 1'b0;
            dir_down  <= 1'b0;
            door_open <= 1'b0;
            if (req_floor[cur_floor]) begin
                door_open <= 1'b1;
            end else if ((cur_floor == 2'd0 && (req_floor[1] || req_floor[2])) ||
                         (cur_floor == 2'd1 && req_floor[2])) begin
                dir_up    <= 1'b1;
                cur_floor <= cur_floor + 2'd1;
            end else if ((cur_floor == 2'd2 && (req_floor[1] || req_floor[0])) ||
                         (cur_floor == 2'd1 && req_floor[0])) begin
                dir_down  <= 1'b1;
                cur_floor <= cur_floor - 2'd1;
            end
        end
    end
endmodule

// 3. Traffic Light Controller
module traffic_light #(
    parameter GREEN_CYCLES  = 4,
    parameter YELLOW_CYCLES = 2
)(
    input  wire       clk,
    input  wire       rst_n,
    output reg  [2:0] main_light, // {R, Y, G}
    output reg  [2:0] side_light  // {R, Y, G}
);
    localparam MAIN_G = 2'd0,
               MAIN_Y = 2'd1,
               SIDE_G = 2'd2,
               SIDE_Y = 2'd3;

    reg [1:0] state;
    reg [7:0] cnt;

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= MAIN_G;
            cnt   <= 8'd0;
        end else begin
            case (state)
                MAIN_G: if (cnt == GREEN_CYCLES - 1)  begin state <= MAIN_Y; cnt <= 0; end else cnt <= cnt + 1;
                MAIN_Y: if (cnt == YELLOW_CYCLES - 1) begin state <= SIDE_G; cnt <= 0; end else cnt <= cnt + 1;
                SIDE_G: if (cnt == GREEN_CYCLES - 1)  begin state <= SIDE_Y; cnt <= 0; end else cnt <= cnt + 1;
                SIDE_Y: if (cnt == YELLOW_CYCLES - 1) begin state <= MAIN_G; cnt <= 0; end else cnt <= cnt + 1;
                default: state <= MAIN_G;
            endcase
        end
    end

    always @(*) begin
        case (state)
            MAIN_G: begin main_light = 3'b001; side_light = 3'b100; end
            MAIN_Y: begin main_light = 3'b010; side_light = 3'b100; end
            SIDE_G: begin main_light = 3'b100; side_light = 3'b001; end
            SIDE_Y: begin main_light = 3'b100; side_light = 3'b010; end
            default: begin main_light = 3'b100; side_light = 3'b100; end
        endcase
    end
endmodule

// 4. Smart Home Alarm
module smart_home_alarm (
    input  wire clk,
    input  wire rst_n,
    input  wire arm,
    input  wire disarm,
    input  wire sensor_trip,
    output reg  armed,
    output reg  alarm_siren
);
    localparam DISARMED  = 2'd0,
               ARMED     = 2'd1,
               TRIGGERED = 2'd2;
    reg [1:0] state;

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= DISARMED;
        end else begin
            case (state)
                DISARMED:  if (arm) state <= ARMED;
                ARMED:     if (disarm) state <= DISARMED; else if (sensor_trip) state <= TRIGGERED;
                TRIGGERED: if (disarm) state <= DISARMED;
                default:   state <= DISARMED;
            endcase
        end
    end

    always @(*) begin
        armed       = (state == ARMED) || (state == TRIGGERED);
        alarm_siren = (state == TRIGGERED);
    end
endmodule

// 5. Digital Lock (PIN = 1-2-3-4)
module digital_lock (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       key_valid,
    input  wire [3:0] key_in,
    output reg        unlock,
    output reg        error_lock
);
    localparam S0 = 3'd0, S1 = 3'd1, S2 = 3'd2, S3 = 3'd3, UNLOCKED = 3'd4, LOCKED_ERR = 3'd5;
    reg [2:0] state;
    reg [1:0] fail_cnt;

    always @(posedge clk) begin
        if (!rst_n) begin
            state      <= S0;
            fail_cnt   <= 2'd0;
            unlock     <= 1'b0;
            error_lock <= 1'b0;
        end else if (key_valid) begin
            case (state)
                S0: if (key_in == 4'd1) state <= S1; else begin fail_cnt <= fail_cnt + 1; if (fail_cnt == 2'd2) state <= LOCKED_ERR; end
                S1: if (key_in == 4'd2) state <= S2; else begin state <= S0; fail_cnt <= fail_cnt + 1; if (fail_cnt == 2'd2) state <= LOCKED_ERR; end
                S2: if (key_in == 4'd3) state <= S3; else begin state <= S0; fail_cnt <= fail_cnt + 1; if (fail_cnt == 2'd2) state <= LOCKED_ERR; end
                S3: if (key_in == 4'd4) begin state <= UNLOCKED; unlock <= 1'b1; fail_cnt <= 2'd0; end
                    else begin state <= S0; fail_cnt <= fail_cnt + 1; if (fail_cnt == 2'd2) state <= LOCKED_ERR; end
                UNLOCKED: begin unlock <= 1'b1; end
                LOCKED_ERR: begin error_lock <= 1'b1; end
                default: state <= S0;
            endcase
        end
    end
endmodule

// 6a. Sequence Detector: 10101 (overlapping bit stream)
module seq_det_10101 (
    input  wire clk,
    input  wire rst_n,
    input  wire in_bit,
    output wire detected
);
    localparam S0 = 3'd0, S1 = 3'd1, S2 = 3'd2, S3 = 3'd3, S4 = 3'd4, S5 = 3'd5;
    reg [2:0] state;

    always @(posedge clk) begin
        if (!rst_n) state <= S0;
        else begin
            case (state)
                S0: state <= in_bit ? S1 : S0;
                S1: state <= in_bit ? S1 : S2;
                S2: state <= in_bit ? S3 : S0;
                S3: state <= in_bit ? S1 : S4;
                S4: state <= in_bit ? S5 : S0;
                S5: state <= in_bit ? S1 : S4; // overlap: "101" already matched
                default: state <= S0;
            endcase
        end
    end
    assign detected = (state == S5);
endmodule

// 6b. Sequence Detector: 0347 (4-bit digit stream)
module seq_det_0347 (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       valid,
    input  wire [3:0] digit,
    output reg        detected
);
    reg [1:0] state;
    always @(posedge clk) begin
        if (!rst_n) begin
            state    <= 2'd0;
            detected <= 1'b0;
        end else begin
            detected <= 1'b0;
            if (valid) begin
                case (state)
                    2'd0: state <= (digit == 4'd0) ? 2'd1 : 2'd0;
                    2'd1: state <= (digit == 4'd3) ? 2'd2 : ((digit == 4'd0) ? 2'd1 : 2'd0);
                    2'd2: state <= (digit == 4'd4) ? 2'd3 : ((digit == 4'd0) ? 2'd1 : 2'd0);
                    2'd3: begin
                        if (digit == 4'd7) begin detected <= 1'b1; state <= 2'd0; end
                        else state <= (digit == 4'd0) ? 2'd1 : 2'd0;
                    end
                endcase
            end
        end
    end
endmodule

// 6c. Sequence Detector: 12345 (4-bit digit stream)
module seq_det_12345 (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       valid,
    input  wire [3:0] digit,
    output reg        detected
);
    reg [2:0] state;
    always @(posedge clk) begin
        if (!rst_n) begin
            state    <= 3'd0;
            detected <= 1'b0;
        end else begin
            detected <= 1'b0;
            if (valid) begin
                case (state)
                    3'd0: state <= (digit == 4'd1) ? 3'd1 : 3'd0;
                    3'd1: state <= (digit == 4'd2) ? 3'd2 : ((digit == 4'd1) ? 3'd1 : 3'd0);
                    3'd2: state <= (digit == 4'd3) ? 3'd3 : ((digit == 4'd1) ? 3'd1 : 3'd0);
                    3'd3: state <= (digit == 4'd4) ? 3'd4 : ((digit == 4'd1) ? 3'd1 : 3'd0);
                    3'd4: begin
                        if (digit == 4'd5) begin detected <= 1'b1; state <= 3'd0; end
                        else state <= (digit == 4'd1) ? 3'd1 : 3'd0;
                    end
                    default: state <= 3'd0;
                endcase
            end
        end
    end
endmodule

// 7. KMP Sequence Detector (Pattern = 6-bit "101101", LPS = [0, 0, 1, 0, 1, 2])
module kmp_sequence_detector (
    input  wire clk,
    input  wire rst_n,
    input  wire in_valid,
    input  wire in_bit,
    output reg  match
);
    localparam [0:5] PATTERN = 6'b101101;
    reg [2:0] j; // matched length 0..5

    function [2:0] lps;
        input [2:0] idx;
        begin
            case (idx)
                3'd0: lps = 3'd0;
                3'd1: lps = 3'd0;
                3'd2: lps = 3'd1;
                3'd3: lps = 3'd0;
                3'd4: lps = 3'd1;
                3'd5: lps = 3'd2;
                default: lps = 3'd0;
            endcase
        end
    endfunction

    reg [2:0] next_j;
    integer iter;

    always @(*) begin
        next_j = j;
        for (iter = 0; iter < 6; iter = iter + 1) begin
            if (next_j > 0 && in_bit != PATTERN[next_j])
                next_j = lps(next_j - 3'd1);
        end
        if (in_bit == PATTERN[next_j])
            next_j = next_j + 3'd1;
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            j     <= 3'd0;
            match <= 1'b0;
        end else begin
            match <= 1'b0;
            if (in_valid) begin
                if (next_j == 3'd6) begin
                    match <= 1'b1;
                    j     <= lps(3'd5); // overlap = 2 ("10")
                end else begin
                    j     <= next_j;
                end
            end
        end
    end
endmodule
