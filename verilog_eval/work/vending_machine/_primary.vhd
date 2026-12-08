library verilog;
use verilog.vl_types.all;
entity vending_machine is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        coin_5          : in     vl_logic;
        coin_10         : in     vl_logic;
        dispense        : out    vl_logic;
        change_5        : out    vl_logic
    );
end vending_machine;
