`timescale 1ns/1ps
`default_nettype none
// Exercise a real RTL divider and receivers with fabricated transport delays.
// Link/role proofs come from the separate contact trial. No drive outputs.
module bench;
    parameter N=3;
    reg xo=0, reset_n=0, session=0, arm=0;
    reg [N-1:0] healthy;
    reg [3:0] contacts[0:N-1];
    wire [N-1:0] de, d, lock, trip;
    wire d0, e0, l0;
    reg de_on=0, de_off=0, stuck_hi=0, stuck_lo=0;
    reg [N-1:0] reversed, missing;
    integer j;
    always #5 xo=~xo;
    wire bus = de_off || !(de[N-1] || de_on) ? 1'b1 :
               stuck_hi ? 1'b1 : stuck_lo ? 1'b0 : d[N-1];

    for (genvar i=0; i<N; i=i+1) begin: station
        wire r;
        assign #(23+i*19) r = missing[i] ? 1'b1 : reversed[i] ^ bus;
        reference #(.TRIAL(1)) sample(
            xo,reset_n,healthy[i],session,arm,r,contacts[i],
            de[i],d[i],lock[i],trip[i]);
    end
    reference off(xo,reset_n,healthy[N-1],session,arm,bus,
                  contacts[N-1],e0,d0,l0,);
    always @(negedge xo)
        if (reset_n && (e0!==0 || d0!==0 || l0!==0 || de[N-2:0]!==0))
            $fatal(1,"Default or follower drove");

    task ticks(input integer count);
        repeat(count) @(negedge xo);
    endtask
    task cold;
        begin
            reset_n=0; healthy='1; arm=0; session=0;
            de_on=0; de_off=0; stuck_hi=0; stuck_lo=0;
            missing=0; reversed=0;
            for(j=0;j<N;j=j+1) contacts[j]=j==N-1 ? 4'b0101 : 4'b1010;
            ticks(32);
        end
    endtask
    task start;
        begin
            reset_n=1; session=1;
            ticks(3020);
            if (de!==0 || lock!==0) $fatal(1,"early launch");
            arm=1;
        end
    endtask
    task no_lock;
        begin
            ticks(120040);
            if (trip!=='1 || lock!==0 || de!==0) $fatal(1,"bad line accepted");
            arm=0; ticks(20); arm=1; ticks(3020);
            if (trip!=='1 || de!==0) $fatal(1,"live recovery");
        end
    endtask
    task locked;
        begin
            cold; start; ticks(50000);
            if (de[N-1]!==1 || d!==0 || lock!==0) $fatal(1,"DC staging");
            ticks(7980);
            if (lock!==0) $fatal(1,"incomplete periods");
            ticks(100);
            if (lock!=='1 || trip!==0) $fatal(1,"no lock");
        end
    endtask
    initial begin
        cold; arm=1; reset_n=1; session=1; ticks(3600);
        if (de!==0 || lock!==0) $fatal(1,"held arm on reset");
        cold; de_on=1; ticks(25); start; no_lock;
        cold; de_off=1; start; no_lock;
        cold; stuck_hi=1; start; no_lock;
        cold; stuck_lo=1; start; no_lock;
        locked; missing[0]=1; ticks(1100);
        if (!trip[0] || lock[0]) $fatal(1,"missed split");
        // Model the separate HEALTH contacts withdrawing hard permission.
        healthy=0; #1;
        if (de!==0 || lock!==0) $fatal(1,"no veto");
        ticks(2); healthy='1; ticks(10);
        if (trip!=='1 || lock!==0 || de!==0) $fatal(1,"restart on recovery");
        cold; reversed[0]=1; start; ticks(61000);
        if (!trip[0] || lock[0]) $fatal(1,"polarity");
        locked; contacts[N-1]=4'b1010; #1;
        if (de!==0) $fatal(1,"removed key");
        ticks(1200);
        if (trip!=='1) $fatal(1,"leader loss");
        locked; session=0; #1;
        if (de!==0 || lock!==0) $fatal(1,"session loss");
        ticks(1); session=1; ticks(10);
        if (trip!=='1 || lock!==0) $fatal(1,"stale session");
        locked; healthy[N-1]=0; ticks(1200);
        if (trip!=='1 || de!==0) $fatal(1,"brownout");
        $display("PASS %0d receivers, default, quiet, DC, 8 periods, DE/D stuck, reverse, loss and reset",N);
        $finish;
    end
endmodule
`default_nettype wire
