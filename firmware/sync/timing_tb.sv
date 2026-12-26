`timescale 1ns/1ps
`default_nettype none
// Exhaustive launch check (all physical counts). End before feedback lock.
// The expanded core profiles exercise arithmetic, outside the station top.
module launches;
    reg clk=0, rst=0, broadcast=0;
    always #5 clk=!clk;
    initial #119 rst=1;
    initial begin #251; forever #5000 broadcast=!broadcast; end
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
    initial begin #251; forever #5000 broadcast=!broadcast; end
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
    time positive;
    always @(posedge tx[0]) positive=$time;
    always @(posedge tx[10]) if(good[0] && good[10] && $time-positive!=5000)
        $fatal(1,"polarity offset");
    // 0 and 1 at inclusive edges, 5 and 6 inclusive widths, 10 inverted,
    // 11..15 nominal including a receiver with a longer calibrated path.
    localparam [15:0] PASS=16'hfc63;
    localparam [15:0] REMAIN=16'h4462;
    initial begin
        #900000;
        if(good!==PASS || bad!==~PASS || tx[9]!==0) $fatal(1,"windows %h %h",good,bad);
        $display("HAZARD coherent forged feedback passes with converter absent");
        $display("HAZARD inverted broadcast passes 5000 ns late");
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
