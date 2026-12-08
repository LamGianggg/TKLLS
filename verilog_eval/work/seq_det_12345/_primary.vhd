library verilog;
use verilog.vl_types.all;
entity seq_det_12345 is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        valid           : in     vl_logic;
        digit           : in     vl_logic_vector(3 downto 0);
        detected        : out    vl_logic
    );
end seq_det_12345;
