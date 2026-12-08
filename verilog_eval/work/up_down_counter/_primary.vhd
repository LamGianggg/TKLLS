library verilog;
use verilog.vl_types.all;
entity up_down_counter is
    generic(
        WIDTH           : integer := 4
    );
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        en              : in     vl_logic;
        up_down         : in     vl_logic;
        count           : out    vl_logic_vector;
        terminal_count  : out    vl_logic
    );
    attribute mti_svvh_generic_type : integer;
    attribute mti_svvh_generic_type of WIDTH : constant is 1;
end up_down_counter;
