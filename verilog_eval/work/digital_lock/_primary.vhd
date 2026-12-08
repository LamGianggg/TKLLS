library verilog;
use verilog.vl_types.all;
entity digital_lock is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        key_valid       : in     vl_logic;
        key_in          : in     vl_logic_vector(3 downto 0);
        unlock          : out    vl_logic;
        error_lock      : out    vl_logic
    );
end digital_lock;
