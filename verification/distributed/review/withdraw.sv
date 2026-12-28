`timescale 1ns/1ps
`default_nettype none
// Host-only review of the inherited phase receiver. No product wrapper.
// All sites below represent the S02 receiver with different break instants.
module withdraw;
    reg xo=0, reset_n=0, ref_ok=0, launch=0;
    always #5 xo=~xo;
    always begin #1000; ref_ok=1; #4000; ref_ok=0; #5000; end
    wire [15:0] locked, fault;
    time origin;
    for (genvar i=0; i<16; i=i+1) begin: test
        // An interrupted differential input may settle either high or low.
        localparam integer offset=(i%8==0)?1:(i%8==1)?17:(i%8==2)?3795:
            (i%8==3)?3998:(i%8==4)?4011:(i%8==5)?6113:(i%8==6)?9704:9997;
        reg gone=0, fb=0;
        wire sync, rx;
        assign #53 rx=gone ? (i>=8) : ref_ok;
        always @(sync) fb<=#2500 sync;
        phase_dp #(.COUNT(3),.POS(2),.FB(253),.PROFILE(1)) s02(
            xo,reset_n,rx,fb,1'b1,sync,locked[i],fault[i]);
        initial begin
            wait(launch);
            #offset gone=1;
            wait(fault[i]); #1; // sample after NBA and combinational settle
            if ($time-origin-offset>14400 || locked[i])
                $fatal(1,"unexpected phase loss");
            $display("%d %d %d",i,offset,$time-origin-offset);
            gone=0;
        end
    end
    initial begin
        #160 reset_n=1;
        wait(&locked);
        @(posedge ref_ok);
        origin=$time; launch=1;
        #50000;
        if (!(&fault) || |locked) $fatal(1,"fault not retained");
        $finish;
    end
    initial #1200000 $fatal(1,"no receiver lock");
endmodule
`default_nettype wire
