library verilog;
use verilog.vl_types.all;
entity kmp_sequence_detector is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        in_valid        : in     vl_logic;
        in_bit          : in     vl_logic;
        match           : out    vl_logic
    );
end kmp_sequence_detector;
