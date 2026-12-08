library verilog;
use verilog.vl_types.all;
entity counter_up_8bit is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        en              : in     vl_logic;
        count           : out    vl_logic_vector(7 downto 0)
    );
end counter_up_8bit;
