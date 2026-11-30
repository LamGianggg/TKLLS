module button_debouncer (
    input  wire clk,
    input  wire rst,
    input  wire btn_in,
    output reg  btn_clean,
    output reg  btn_pressed_pulse
);

    // Tham số cấu hình (Giả định clk = 50MHz, 20ms = 1,000,000 chu kỳ)
    parameter [19:0] DEBOUNCE_LIMIT = 20'd1_000_000;

    // Các thanh ghi nội bộ
    reg [1:0]  sync_ff;       // Tầng đồng bộ hóa tín hiệu đầu vào
    reg [19:0] cnt;           // Bộ đếm thời gian
    reg        btn_clean_d;   // Thanh ghi trễ để phát hiện cạnh lên

    // 1. Đồng bộ hóa tín hiệu đầu vào (tránh Metastability)
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            sync_ff <= 2'b00;
        end else begin
            sync_ff <= {sync_ff[0], btn_in};
        end
    end

    // 2. Logic khử rung (Debounce FSM/Counter)
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            cnt <= 20'd0;
            btn_clean <= 1'b0;
            btn_clean_d <= 1'b0;
        end else begin
            // Nếu tín hiệu đầu vào khác với trạng thái hiện tại, bắt đầu đếm
            if (sync_ff[1] != btn_clean) begin
                if (cnt >= DEBOUNCE_LIMIT) begin
                    btn_clean <= sync_ff[1];
                    cnt <= 20'd0;
                end else begin
                    cnt <= cnt + 1'b1;
                end
            end else begin
                // Nếu tín hiệu ổn định, reset bộ đếm
                cnt <= 20'd0;
            end

            // Cập nhật thanh ghi trễ để phát hiện cạnh lên
            btn_clean_d <= btn_clean;
        end
    end

    // 3. Phát hiện xung kích (btn_pressed_pulse)
    // Xung kích được phát ra khi btn_clean thay đổi từ 0 lên 1
    // và đồng thời btn_clean_d vẫn giữ nguyên giá trị 0 (đã qua debounce).
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            btn_pressed_pulse <= 1'b0;
        end else begin
            if (btn_clean && !btn_clean_d) begin
                btn_pressed_pulse <= 1'b1;
            end else begin
                btn_pressed_pulse <= 1'b0;
            end
        end
    end

endmodule