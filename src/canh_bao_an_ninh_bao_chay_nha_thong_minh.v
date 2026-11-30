module canh_bao_an_ninh_bao_chay_nha_thong_minh (
    input  wire clk,
    input  wire rst,
    input  wire motion_pir,
    input  wire smoke_gas,
    input  wire arm_mode,
    output reg  siren,
    output reg  sprinkler,
    output reg [1:0] status_code
);

    // Khoi tuan tu: Cap nhat trang thai theo xung nhip
    // Su dung Reset bat dong bo (Asynchronous Reset)
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            siren       <= 1'b0;
            sprinkler   <= 1'b0;
            status_code <= 2'b00;
        end
        else begin
            // Uu tien 1: Bao chay (smoke_gas)
            if (smoke_gas) begin
                siren       <= 1'b1;
                sprinkler   <= 1'b1;
                status_code <= 2'b10;
            end
            // Uu tien 2: Bao trom (motion_pir & arm_mode)
            else if (arm_mode && motion_pir) begin
                siren       <= 1'b1;
                sprinkler   <= 1'b0;
                status_code <= 2'b01;
            end
            // Trang thai an toan (Default)
            else begin
                siren       <= 1'b0;
                sprinkler   <= 1'b0;
                status_code <= 2'b00;
            end
        end
    end

endmodule