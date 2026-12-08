library verilog;
use verilog.vl_types.all;
entity edge_detector is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        sig_in          : in     vl_logic;
        rising_edge     : out    vl_logic;
        falling_edge    : out    vl_logic
    );
end edge_detector;
