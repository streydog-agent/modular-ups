`timescale 1ns/1ps
// U1802 physical user I/O. No profile in the shipped build.
// phase.v is the reviewed RTL in ../../l32/clock/phase.v.
// JTAG, power and configuration pins are not user logic.
module station #(
    parameter integer COUNT=0,
    parameter integer POS=0,
    parameter integer FB=0,
    parameter integer PROFILE=0
)(
    input wire XO_100M, CLK_RX, CLK_FB, UVLO_D, CLK_RST_N,
    output wire CLK_TX_S, CK_PHASE_OK
);
    // UVLO_D is from a separate, asynchronously cleared hardware latch.
    // Require a stable rising assertion, then allow the controller ~1.31 ms
    // to reach standby before the first external reference pulse.
    (* ASYNC_REG = "TRUE" *) reg [2:0] startup;
    (* ASYNC_REG = "TRUE" *) reg [2:0] monitor;
    always @(posedge XO_100M or negedge CLK_RST_N)
        if (!CLK_RST_N) begin
            startup <= 0;
            monitor <= 0;
        end else begin
            startup <= {startup[1:0],1'b1};
            monitor <= {monitor[1:0],UVLO_D};
        end
    wire active = startup[2];
    reg [17:0] dwell;
    reg armed, spent;
    always @(posedge XO_100M or negedge active)
        if (!active) begin
            dwell <= 0;
            armed <= 0;
            spent <= 0;
        end else if (spent) begin
            dwell <= 0;
        end else if (!monitor[2]) begin
            if (armed) spent <= 1;
            dwell <= 0;
        end else begin
            armed <= 1;
            if (!dwell[17]) dwell <= dwell+1'b1;
        end

    wire ready, failed;
    wire admit = dwell[17] && !spent && monitor[2];
    phase #(.COUNT(COUNT),.POS(POS),.FB(FB),.PROFILE(PROFILE)) core (
        .xo(XO_100M),.reset_n(CLK_RST_N),.ref_in(CLK_RX),.fb_in(CLK_FB),
        .enrolled(admit),.sync_o(CLK_TX_S),.ready(ready),.fault(failed)
    );
    // Register the outward qualification. Avoid using a decoded counter as
    // an asynchronous input to the downstream discrete fault circuitry.
    reg proven;
    always @(posedge XO_100M or negedge active)
        if (!active) proven <= 0;
        else proven <= admit && ready && !failed;
    assign CK_PHASE_OK = proven;
endmodule
