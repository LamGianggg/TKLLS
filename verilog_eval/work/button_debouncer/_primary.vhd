library verilog;
use verilog.vl_types.all;
entity button_debouncer is
    generic(
        STABLE_CYCLES   : integer := 4
    );
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        btn_in          : in     vl_logic;
        btn_out         : out    vl_logic
    );
    attribute mti_svvh_generic_type : integer;
    attribute mti_svvh_generic_type of STABLE_CYCLES : constant is 1;
end button_debouncer;
