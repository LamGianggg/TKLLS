library verilog;
use verilog.vl_types.all;
entity seq_detect_12345 is
    port(
        clk             : in     vl_logic;
        rst             : in     vl_logic;
        digit_in        : in     vl_logic_vector(3 downto 0);
        match           : out    vl_logic
    );
end seq_detect_12345;
