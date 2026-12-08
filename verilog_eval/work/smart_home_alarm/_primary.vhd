library verilog;
use verilog.vl_types.all;
entity smart_home_alarm is
    port(
        clk             : in     vl_logic;
        rst_n           : in     vl_logic;
        arm             : in     vl_logic;
        disarm          : in     vl_logic;
        sensor_trip     : in     vl_logic;
        armed           : out    vl_logic;
        alarm_siren     : out    vl_logic
    );
end smart_home_alarm;
