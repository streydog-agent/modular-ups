`timescale 1ns/1ps
// Candidate M18. One independent 100 MHz reference oscillator per node.
// The default image cannot issue a permit. The complete cold profile is
// validated outside the FPGA before any station receives ENROLLED.
module phase #(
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
    localparam OFFSET = ((1000*SLOT)+(N/2))/N;
    localparam DELAY = OFFSET+6;
    localparam ALLOW = PROFILE==1 && COUNT>0 && COUNT<=16 &&
                       POS>=1 && POS<=COUNT && FB>=100 && FB<=850;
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
    wire duty_bad=started && ((fall && (age<479 || age>519)) ||
                            (rr[1] && !rise && age>=519));
    wire launch=train && age==DELAY-1;
    wire checking=settled>=64;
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
