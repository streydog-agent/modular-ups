`timescale 1ns/1ps
`default_nettype none
// Dry phase comparison. Resolve the A3 line against the existing timing core.
// No peripheral, gate, actual LM5170 or release logic is exercised here.
module phase;
    parameter N=3;
    reg xo=0, reset_n=0, session=0, arm=0, uv=0, missing=0;
    wire [N-1:0] rx, de, d, pre, sync, agreed, fault, revised, ready;
    integer k;
    time anchor, standby, edge_at [0:N-1], agreed_at [0:N-1];
    time qualified, opened;
    always #5 xo=~xo;
    wire bus=de[N-1] ? d[N-1] : 1'b1;
    for (genvar i=0; i<N; i=i+1) begin: slot
        // Sweep an illustrative propagation gradient and asynchronous phase.
        assign #(34+i*19) rx[i]=(missing && i==1) ? 1'b1 : bus;
        reference #(.TRIAL(1)) refgen(
            xo,reset_n,1'b1,session,arm,rx[i],(i==N-1 ? 4'b0101 : 4'b1010),
            de[i],d[i],pre[i],fault[i]);
        reg fb=0, rfb=0;
        always @(sync[i]) fb<=#2500 sync[i]; // transport a 250 ns echo
        always @(revised[i]) rfb<=#2500 revised[i];
        station_timing #(.COUNT(N),.POS(i+1),.FB(253),.PROFILE(1)) old(
            xo,rx[i],fb,uv,reset_n,sync[i],agreed[i]);
        // Evaluate the existing core's folded schedule with an explicit
        // equivalent dwell. Its actual wrapper must still refuse N=4.
        phase_dp #(.COUNT(N),.POS(i+1),.FB(253),.PROFILE(1)) candidate(
            xo,reset_n,rx[i],rfb,old.admit,revised[i],ready[i],);
        always @(posedge revised[i]) edge_at[i]=$time;
        always @(posedge ready[i]) agreed_at[i]=$time;
    end
    always @(negedge xo)
        if (reset_n && (de[N-2:0]!==0 || (N==4 && agreed!==0)))
            $fatal(1,"unexpected driver or enabled extension");
    initial begin
        repeat (16) @(negedge xo);
        reset_n=1; session=1;
        repeat (3040) @(negedge xo);
        anchor=$time;
        arm=1;
        wait (&pre);
        qualified=$time;
        if (qualified-anchor<580000 || qualified-anchor>581000 || |sync || |ready)
            $fatal(1,"early lock");
        @(negedge xo);
        standby=$time; uv=1;
        wait (&ready);
        repeat (5) @(negedge xo);
        if (($time-standby)<2100000 || ($time-standby)>2190000 ||
            (N==3 && agreed!=='1) || (N==4 && agreed!==0))
            $fatal(1,"phase lock or mask");
        $display("N=%0d ARM to RX=%0d ns standby to last lock=%0d ns installed profile mask=%b",
                 N,qualified-anchor,agreed_at[N-1]-standby,agreed);
        for(k=0;k<N;k=k+1)
            $display("position %0d latest launch +%0d ns, qualified at %0d ns after UVLO",
                     k+1,edge_at[k]-edge_at[0],agreed_at[k]-standby);
        // The isolated victim drops locally. Healthy clocks elsewhere can
        // continue, so this is not evidence of chain-wide shutdown.
        opened=$time; missing=1;
        wait (fault[1] && !ready[1]);
        if ($time-opened>10100 || !ready[0] || !de[N-1])
            $fatal(1,"loss or isolation");
        $display("local receiver loss at %0d ns after open, other tap still clocks",$time-opened);
        missing=0;
        repeat(3000) @(negedge xo);
        if (!fault[1] || ready[1]) $fatal(1,"unapproved restart");
        $finish;
    end
    initial #3500000 $fatal(1,"startup timeout");
endmodule
`default_nettype wire
