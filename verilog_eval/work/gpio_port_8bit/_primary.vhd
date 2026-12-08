library verilog;
use verilog.vl_types.all;
entity gpio_port_8bit is
    port(
        dir             : in     vl_logic_vector(7 downto 0);
        out_data        : in     vl_logic_vector(7 downto 0);
        in_data         : out    vl_logic_vector(7 downto 0);
        pins            : inout  vl_logic_vector(7 downto 0)
    );
end gpio_port_8bit;
