library verilog;
use verilog.vl_types.all;
entity pwm_gen is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        en              : in     vl_logic;
        duty            : in     vl_logic_vector(7 downto 0);
        pwm_out         : out    vl_logic
    );
end pwm_gen;
