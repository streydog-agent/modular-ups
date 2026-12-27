`timescale 1ns/1ps
// Hypothetical planning profiles only.
// 100 MHz local clock. Rising SYNCIN launches are 25 ticks wide. U501.29
// high produces the second phase internally. U501.41 is a clock witness.
// FB is the absolute return center in ticks including capture, never 333.
module phase_dp #(
    parameter integer COUNT=0,      // installed source stations, including vacancies
    parameter integer POS=0,        // one-based from the head
    parameter integer FB=0,         // measured SYNCIN -> synchronized FB rising edge, ticks
    parameter integer PROFILE=0     // explicitly validated cold build only
)(
    input wire xo, reset_n, ref_in, fb_in, enrolled,
    output reg sync_o, output wire ready, output reg fault
);
    localparam N = ((COUNT>=1) && (COUNT<=16)) ? COUNT : 1;
    localparam STEP = N==14 ? 5 : 1;
    localparam SLOT = ((POS-1)*STEP)%N;
    // A full turn for odd N preserves the 3-station clock. For even N its
    // antipodal pairs would coincide. Fold external clocks into half a turn.
    localparam SPAN = (N%2) ? 1000 : 500;
    localparam OFFSET = ((SPAN*SLOT)+(N/2))/N;
    localparam DELAY = OFFSET+6;
    localparam ALLOW = PROFILE==1 && COUNT>0 && COUNT<=16 &&
                       POS>=1 && POS<=COUNT && FB>=251 && FB<=262;
    (* ASYNC_REG = "TRUE" *) reg [2:0] start_ff;
    always @(posedge xo or negedge reset_n)
        if(!reset_n) start_ff <= 0;
        else start_ff <= {start_ff[1:0],1'b1};
    wire run_n = start_ff[2];
    (* ASYNC_REG = "TRUE" *) reg [2:0] rr,ff;
    (* ASYNC_REG = "TRUE" *) reg [1:0] arm;
    always @(posedge xo or negedge run_n) begin
        if(!run_n) begin rr<=0; ff<=0; arm<=0; end
        else begin
            rr<={rr[1:0],ref_in}; ff<={ff[1:0],fb_in};
            arm<={arm[0],enrolled};
        end
    end
    wire rise=rr[1] && !rr[2];
    wire fall=!rr[1] && rr[2];
    wire frise=ff[1] && !ff[2];
    wire ffall=!ff[1] && ff[2];
    reg low_seen,started,train,fb_seen,fb_valid,locked;
    reg [10:0] age, since_launch;
    reg [6:0] settled;
    reg [5:0] high_left,fb_width;
    reg [4:0] proofs;
    wire expired=started && age>=1004 && !rise;
    wire period_bad=started && rise && (age<994 || age>1004);
    wire duty_bad=started && ((fall && (age<379 || age>419)) ||
                            (rr[1] && !rise && age>=419));
    wire launch=train && age==DELAY-1;
    // Discard 64 complete returns. Check cycles 65..80, qualify at 81.
    wire checking=settled>=65;
    // since_launch is zero on the cycle following launch, so the elapsed
    // offset is since_launch+1. Accept inclusive FB-6 .. FB+6.
    wire edge_bad=frise && (fb_seen || since_launch<FB-7 || since_launch>FB+5);
    wire missed=!fb_seen && !frise && since_launch>=FB+5;
    wire width_bad=(ffall && (!fb_seen || fb_width<20 || fb_width>42)) ||
                   (ff[1] && !frise && fb_width>=42);
    wire fb_bad=checking && (edge_bad || missed || width_bad ||
                             (launch && !fb_valid));
    wire loss=expired || period_bad || duty_bad || fb_bad ||
              (low_seen && !arm[1]);
    assign ready=ALLOW && locked && !fault && arm[1] && run_n;
    always @(posedge xo or negedge run_n) begin
        if(!run_n) begin
            sync_o<=0; fault<=0; low_seen<=0; started<=0; train<=0;
            fb_seen<=0; fb_valid<=0; locked<=0; age<=0; since_launch<=0;
            settled<=0; high_left<=0; fb_width<=0; proofs<=0;
        end else begin
            // Let a launched pulse finish. Do not emit further edges after fault.
            if(high_left!=0) high_left<=high_left-1'b1;
            else sync_o<=0;
            if(!ALLOW || fault || loss) begin
                fault<=1; train<=0; locked<=0;
            end else begin
                if(fall && arm[1]) low_seen<=1;
                if(started) age<=age+1'b1;
                if(rise && low_seen) begin
                    age<=0; started<=1;
                    if(started) train<=1;
                end
                if(since_launch<1500) since_launch<=since_launch+1'b1;
                if(launch) begin
                    sync_o<=1; high_left<=24;
                    since_launch<=0; fb_seen<=0; fb_valid<=0;
                    if(!checking) settled<=settled+1'b1;
                    else if(proofs<16) begin
                        proofs<=proofs+1'b1;
                        if(proofs==15) locked<=1;
                    end
                end
                if(checking && frise) begin fb_seen<=1; fb_width<=1; end
                else if(checking && ff[1] && fb_width<63) fb_width<=fb_width+1'b1;
                if(checking && ffall) fb_valid<=1;
            end
        end
    end
endmodule

// Internal dry timing fixture. Its last output reports clock agreement
// only. It is never a drive grant, even with a calibrated feedback wire.
// Unknown feedback calibration or unreviewed chain lengths fail closed.
module station_timing #(
    parameter integer COUNT=0,
    parameter integer POS=0,
    parameter integer FB=0,
    parameter integer PROFILE=0
)(
    input wire XO_100M, CLK_RX, CLK_FB, UVLO_D, CLK_RST_N,
    output wire CLK_TX_S, CLOCK_AGREES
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
    localparam SELECTED = (COUNT==1 || COUNT==3) ? PROFILE : 0;
    phase_dp #(.COUNT(COUNT),.POS(POS),.FB(FB),.PROFILE(SELECTED)) core (
        .xo(XO_100M),.reset_n(CLK_RST_N),.ref_in(CLK_RX),.fb_in(CLK_FB),
        .enrolled(admit),.sync_o(CLK_TX_S),.ready(ready),.fault(failed)
    );
    // Register the outward qualification. Avoid using a decoded counter as
    // an asynchronous input to the downstream discrete fault circuitry.
    reg proven;
    always @(posedge XO_100M or negedge active)
        if (!active) proven <= 0;
        else proven <= admit && ready && !failed;
    assign CLOCK_AGREES = proven;
endmodule

// Seven user pins in station.lpf. A coherent return is forgeable even with
// U501 absent. There are no independent leg or head witnesses on this board.
// The selected profile can test a dry clock only. Default inhibits both pins.
module station_dp #(
    parameter integer COUNT=0, POS=0, FB=0, PROFILE=0
)(
    input wire XO_100M, CLK_RX, CLK_FB, UVLO_D, CLK_RST_N,
    output wire CLK_TX_S, CK_PHASE_OK
);
    wire clock_only;
    station_timing #(COUNT,POS,FB,PROFILE) dry(
        XO_100M,CLK_RX,CLK_FB,UVLO_D,CLK_RST_N,CLK_TX_S,clock_only);
    assign CK_PHASE_OK = 1'b0;
endmodule
