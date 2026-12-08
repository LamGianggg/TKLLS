library verilog;
use verilog.vl_types.all;
entity bcd_to_7seg_anode is
    port(
        bcd             : in     vl_logic_vector(3 downto 0);
        seg             : out    vl_logic_vector(6 downto 0)
    );
end bcd_to_7seg_anode;
