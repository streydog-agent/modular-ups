`timescale 1ns/1ps
// Review-only U1802 top. Same seven pads as station.lpf. No profile selector.
module phase_hold (
    input wire XO_100M, CLK_RX, CLK_FB, UVLO_D, CLK_RST_N,
    output wire CLK_TX_S, CK_PHASE_OK
);
    assign CLK_TX_S = 1'b0;
    assign CK_PHASE_OK = 1'b0;
endmodule
