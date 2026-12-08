library verilog;
use verilog.vl_types.all;
entity traffic_light is
    generic(
        GREEN_CYCLES    : integer := 4;
        YELLOW_CYCLES   : integer := 2
    );
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        main_light      : out    vl_logic_vector(2 downto 0);
        side_light      : out    vl_logic_vector(2 downto 0)
    );
    attribute mti_svvh_generic_type : integer;
    attribute mti_svvh_generic_type of GREEN_CYCLES : constant is 1;
    attribute mti_svvh_generic_type of YELLOW_CYCLES : constant is 1;
end traffic_light;
