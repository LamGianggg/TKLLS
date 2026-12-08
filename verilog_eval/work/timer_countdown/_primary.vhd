library verilog;
use verilog.vl_types.all;
entity timer_countdown is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        start           : in     vl_logic;
        load_val        : in     vl_logic_vector(7 downto 0);
        current_val     : out    vl_logic_vector(7 downto 0);
        active          : out    vl_logic;
        timeout         : out    vl_logic
    );
end timer_countdown;
