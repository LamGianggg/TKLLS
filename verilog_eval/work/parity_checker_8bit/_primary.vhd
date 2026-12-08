library verilog;
use verilog.vl_types.all;
entity parity_checker_8bit is
    port(
        data_in         : in     vl_logic_vector(7 downto 0);
        parity_bit      : in     vl_logic;
        odd_mode        : in     vl_logic;
        gen_parity      : out    vl_logic;
        error           : out    vl_logic
    );
end parity_checker_8bit;
