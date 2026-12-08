library verilog;
use verilog.vl_types.all;
entity seq_det_10101 is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        in_bit          : in     vl_logic;
        detected        : out    vl_logic
    );
end seq_det_10101;
