library verilog;
use verilog.vl_types.all;
entity gray_counter_4bit is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        en              : in     vl_logic;
        gray            : out    vl_logic_vector(3 downto 0)
    );
end gray_counter_4bit;
