library verilog;
use verilog.vl_types.all;
entity crc8 is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        clear           : in     vl_logic;
        data_valid      : in     vl_logic;
        data_in         : in     vl_logic_vector(7 downto 0);
        crc_out         : out    vl_logic_vector(7 downto 0)
    );
end crc8;
