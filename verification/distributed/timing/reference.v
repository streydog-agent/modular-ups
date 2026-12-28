`timescale 1ns/1ps
`default_nettype none
// A3 dry core. The default cannot request a driver. No converter outputs.
// "healthy" assumes independent latched hardware. The SPI transaction, reset
// supervisor, isolation, CAN consensus, separate watchdog and U501 are outside.
module reference #(
    parameter integer TRIAL=0, DC_TICKS=50000, ACQUIRE=120000
) (
    input wire xo, reset_n, healthy, session, arm, rx,
    input wire [3:0] contacts,
    output wire de_req, data_bit, rx_ok, failed
);
    localparam COLD=0, READY=1, LISTEN=2, ACTIVE=3, TRIP=4;
    reg [2:0] state;
    reg source, seen_low, partial;
    reg [16:0] elapsed;
    reg [9:0] phase, age;
    reg [3:0] periods;
    (* ASYNC_REG="TRUE" *) reg [2:0] rr;
    wire rise = rr[1] && !rr[2];
    wire fall = !rr[1] && rr[2];
    wire role = contacts == 4'b0101;
    wire unkeyed = contacts == 4'b1010;
    wire valid = TRIAL==1 && reset_n && healthy && session &&
                 (role || unkeyed) && role==source;
    wire go = valid && arm && (state==LISTEN || state==ACTIVE);
    assign de_req = go && role;
    assign data_bit = de_req && elapsed>=DC_TICKS && phase<400;
    assign rx_ok = go && state==ACTIVE;
    assign failed = state==TRIP;

    always @(posedge xo or negedge reset_n)
        if (!reset_n) rr<=3'b111;
        else rr<={rr[1:0],rx};

    always @(posedge xo or negedge reset_n) begin
        if (!reset_n) begin
            state<=COLD; source<=0; elapsed<=0; phase<=0; age<=0;
            periods<=0; seen_low<=0; partial<=0;
        end else case(state)
            COLD: begin
                // Never convert held ARM across a reset into a new session.
                if (TRIAL==1 && healthy && session && !arm && (role || unkeyed)) begin
                    source<=role;
                    state<=READY;
                end
            end
            READY: begin
                // Require 3000 quiet ticks (after synchronizer fill). A
                // controller must establish an all-ready barrier before ARM.
                if (!valid || !rr[1] || (arm && elapsed<3000)) state<=TRIP;
                else if (arm) begin state<=LISTEN; elapsed<=0; end
                else if (elapsed<3000) elapsed<=elapsed+1'b1;
            end
            LISTEN, ACTIVE: begin
                if (elapsed<ACQUIRE) elapsed<=elapsed+1'b1;
                if (elapsed>=DC_TICKS) phase<=phase==999 ? 0 : phase+1'b1;
                if (!rr[1]) seen_low<=1;
                if (!valid || !arm || (state==LISTEN && elapsed>=ACQUIRE))
                    state<=TRIP;
                else if (rise && seen_low) begin
                    age<=0;
                    partial<=1;
                    if (partial) begin
                        if (age<994 || age>1004) state<=TRIP;
                        else if (periods==7) state<=ACTIVE;
                        else periods<=periods+1'b1;
                    end
                end else if (partial) begin
                    age<=age+1'b1;
                    if (age>=1004 || (rr[1] && age>=419) ||
                        (fall && (age<379 || age>419))) state<=TRIP;
                end
            end
            default: state<=TRIP;
        endcase
    end
endmodule
`default_nettype wire
