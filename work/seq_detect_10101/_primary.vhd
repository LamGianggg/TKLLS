library verilog;
use verilog.vl_types.all;
entity seq_detect_10101 is
    port(
        clk             : in     vl_logic;
        rst             : in     vl_logic;
        din             : in     vl_logic;
        detected        : out    vl_logic
    );
end seq_detect_10101;
