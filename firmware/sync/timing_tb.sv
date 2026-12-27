`timescale 1ns/1ps
`default_nettype none
// Exhaustive launch check (all physical counts). End before feedback lock.
// The expanded core profiles exercise arithmetic, outside the station top.
module launches;
    reg clk=0, rst=0, broadcast=0;
    always #5 clk=!clk;
    initial #119 rst=1;
    initial begin
        #5251;
        forever begin broadcast=1; #4000; broadcast=0; #6000; end
    end
    time t;
    always @(posedge broadcast) t=$time;
    genvar n,i;
    generate for(n=1;n<=16;n=n+1) begin: count
        for(i=0;i<n;i=i+1) begin: position
            wire tx;
            phase_dp #(n,i+1,253,1) core(clk,rst,broadcast,1'b0,1'b1,tx,,);
            integer pulses=0;
            time start;
            always @(posedge tx) begin
                start=$time;
                if(!pulses) $display("launch %0d %0d %0d",n,i+1,start-t);
                pulses=pulses+1;
            end
            always @(negedge tx) if(rst && ($time-start)!=250) $fatal(1,"width");
            initial begin
                #55000;
                if(pulses!=3) $fatal(1,"incorrect launch count");
            end
        end
    end endgenerate
    initial #55001 $finish;
endmodule

// SWEEP delays are transport from local TX to CLK_FB before the synchronizer.
// A sufficiently coherent pulse can come from anything, including the bench.
module faults;
    reg clk=0, rst=0, broadcast=0;
    always #5 clk=!clk;
    initial #119 rst=1;
    initial begin
        #5251;
        forever begin broadcast=1; #4000; broadcast=0; #6000; end
    end
    reg slip=0, disarm=0, invert=0, open=0, extra=0;
    wire [15:0] tx,good,bad;
    genvar i;
    generate for(i=0;i<16;i=i+1) begin: probe
        localparam D = i==0 ? 2440 : i==1 ? 2560 : i==2 ? 2430 : i==3 ? 2570 :
                       i==4 ? 3300 : i==14 ? 2550 : 2500;
        localparam W = i==5 ? 200 : i==6 ? 420 : i==7 ? 190 : i==8 ? 430 : 300;
        localparam FB = i==9 ? 333 : i==14 ? 258 : 253;
        reg fb=0;
        integer pulses=0;
        wire rx=(i==10 || (i==11 && invert)) ? !broadcast : broadcast;
        always @(posedge tx[i]) begin
            pulses=pulses+1;
            #(D+1+(i==12 && slip ? 70 : 0)); fb=1;
            #W; fb=0;
            if(i==15 && extra) begin #150; fb=1; #300; fb=0; end
        end
        always @(posedge good[i]) if(pulses!=81)
            $fatal(1,"acquisition %0d at pulse %0d",i,pulses);
        phase_dp #(3,1,FB,1) core(clk,rst,rx,fb && !(i==0 && open),
            !(i==13 && disarm),tx[i],good[i],bad[i]);
    end endgenerate
    // 0 and 1 at inclusive edges, 5 and 6 inclusive widths, 10 reversed and rejected,
    // 11..15 nominal including a receiver with a longer calibrated path.
    localparam [15:0] PASS=16'hf863;
    localparam [15:0] REMAIN=16'h4062;
    initial begin
        #900000;
        if(good!==PASS || bad!==~PASS || tx[9]!==0) $fatal(1,"windows %h %h",good,bad);
        if(probe[10].pulses!=0) $fatal(1,"reversed P40 emitted SYNCIN");
        $display("PASS P40 reversed before acquisition, no launch");
        @(posedge tx[0]); #10;
        // Trigger slip on the next launch. The current feedback is in flight.
        slip=1; open=1; extra=1; disarm=1; invert=1;
        #13000;
        if(good!==REMAIN || bad!==~REMAIN) $fatal(1,"adverse %h %h",good,bad);
        slip=0; open=0; extra=0; disarm=0; invert=0;
        #50000;
        if(good!==REMAIN || bad!==~REMAIN) $fatal(1,"automatic recovery");
        rst=0; #1;
        if({good,tx}!==0) $fatal(1,"asynchronous clear");
        $display("PASS 64+16, edge and width endpoints, R1 rejection, loss and latch");
        $finish;
    end
endmodule
`default_nettype wire

// Distinct from the old polarity trap. Reject both obsolete 50:50 polarities,
// bound inclusive P40 windows and simulate a coherent return with no converter.
module polarity;
    reg xo=0, rst=0;
    always #5 xo=!xo;
    initial #119 rst=1;
    wire [11:0] tx,good,bad;
    wire dry,proof;
    genvar i;
    generate for(i=0;i<12;i=i+1) begin: p
        localparam HI = i==0 ? 5000 : i==1 ? 3800 : i==2 ? 4200 :
                       i==3 ? 3790 : i==4 ? 4210 : i==5 ? 6000 :
                       i==10 ? 5000 : 4000;
        localparam PERIOD = i==6 ? 9950 : i==7 ? 10050 :
                            i==8 ? 9940 : i==9 ? 10060 : 10000;
        reg rx=0, fb=0;
        initial begin
            #(251+(i==10 ? 5000 : 0));
            forever begin rx=1; #HI; rx=0; #(PERIOD-HI); end
        end
        always @(posedge tx[i]) begin #2501; fb=1; #300; fb=0; end
        phase_dp #(3,1,253,1) dut(xo,rst,rx,fb,1'b1,tx[i],good[i],bad[i]);
    end endgenerate
    reg fake=0;
    integer count=0;
    always @(posedge dry) begin count=count+1; #2501; fake=1; #300; fake=0; end
    station_dp #(3,1,253,1) seven(xo,p[11].rx,fake,1'b1,rst,dry,proof);
    always @(posedge proof) $fatal(1,"forged return granted conversion");
    initial begin
        #2250000;
        if(good!==12'h8c6 || bad!==12'h739) $fatal(1,"period or width boundary %h %h",good,bad);
        if(count<81 || seven.clock_only!==1 || proof!==0) $fatal(1,"forgery test incomplete");
        $display("PASS P40 widths/periods, both legacy polarities and coherent forged feedback denied");
        $finish;
    end
endmodule
