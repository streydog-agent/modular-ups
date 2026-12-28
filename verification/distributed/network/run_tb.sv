`timescale 1ns/1ps
`default_nettype none
module run_tb;
    reg xo=0, clear_n=0, window_start=0, a_n=1, b_n=1;
    wire seen, fault, disabled;
    run_rx #(.TRIAL(1)) rx(xo,clear_n,window_start,a_n,b_n,seen,fault);
    run_rx off(xo,clear_n,window_start,a_n,b_n,disabled,);
    always #5 xo=~xo;
    always @(negedge xo) if (disabled!==0) $fatal(1,"default receiver active");
    task ticks(input integer count);
        repeat(count) @(negedge xo);
    endtask
    task dry(input integer path);
        begin
            clear_n=0; a_n=1; b_n=1; window_start=0;
            ticks(10); clear_n=1; ticks(10); window_start=1; ticks(1); window_start=0;
            ticks(700);
            a_n=(path==1);
            ticks(500);
            if (path==2) clear_n=0;
            ticks(80); clear_n=1;
            ticks(420);
            if (path!=3) a_n=1;
            ticks(100);
            if (path==4) a_n=0;
            ticks(10); a_n=1;
            ticks(1890);
            b_n=(path==5);
            ticks(400);
            if (path==6) clear_n=0;
            ticks(20); clear_n=1; ticks(780); b_n=1;
            ticks(800);
            if (seen) $fatal(1,"receipt too early");
            ticks(300);
            if (path==0 && (!seen || fault)) $fatal(1,"clean pair rejected");
            if (path!=0 && seen) $fatal(1,"fault accepted %0d",path);
            if (path==0) begin
                b_n=0; ticks(12); b_n=1; ticks(10);
                if (seen || !fault) $fatal(1,"duplicate did not revoke");
            end
        end
    endtask
    initial begin
        for (integer i=0;i<=6;i=i+1) dry(i);
        $display("RUN pair, dark A/B, reset mid A/B, width, duplicates and default mask passed");
        $finish;
    end
endmodule
`default_nettype wire
