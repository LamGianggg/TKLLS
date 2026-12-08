library verilog;
use verilog.vl_types.all;
entity sbox_4bit is
    port(
        \in\            : in     vl_logic_vector(3 downto 0);
        \out\           : out    vl_logic_vector(3 downto 0)
    );
end sbox_4bit;
