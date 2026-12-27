`timescale 1ns/1ps
`default_nettype none
module observer_tb;
    reg clk=0, rst=0, keep=1, ok=1, enter=0, head=0, rx=0, tx=0, a=0, b=0;
    always #5 clk=!clk;
    wire good, failed;
    // Third position, hence CH2 and its return belong to the preceding
    // launch when folded about a fresh reference. Keep that history.
    observer #(3,3) dut(clk,rst,keep,ok,enter,head,rx,tx,a,b,good,failed);
    integer t, k, n;
    task automatic cycle;
        input integer index, fault;
        begin
            for(t=0;t<1000;t=t+1) begin
                @(negedge clk);
                enter=(index==0 || fault==12) && t==0;
                head=t==0 && fault!=1;
                rx=t==(fault==2 ? 40 : 6);
                tx=t==(fault==3 ? 348 : 681) && fault!=4;
                a=t==806 && fault!=5;
                b=index>0 && t==306 && fault!=6;
                if(fault==7 && t==812) a=1;
                if(fault==8 && t==312) b=1;
                if(fault==9 && t==300) ok=0;
                if(fault==10 && t==300) keep=0;
                if(fault==11) begin a=t==306; b=t==806; end
                if(fault==13 && t==500) head=1;
                if(fault==14 && t==2) rx=1;
                if(fault==15) begin rx=t==46; tx=t==721; a=t==846; b=t==346; end
                if(fault==16) begin a=0; b=0; end
                if(fault==17) a=t==818;
                if(fault==18) b=t==350;
                if(index<=16 && good) $fatal(1,"premature");
            end
        end
    endtask
    initial begin
        for(k=0;k<=18;k=k+1) begin
            rst=0; keep=1; ok=1; enter=0; #30; rst=1;
            for(n=0;n<18;n=n+1) cycle(n,0);
            if(!good || failed) $fatal(1,"training %0d",k);
            if(k==0) begin
                for(n=18;n<2018;n=n+1) cycle(n,0);
                if(!good || failed) $fatal(1,"transfer");
            end else begin
                cycle(18,k); keep=1; ok=1;
                cycle(19,0);
                if(good || !failed) $fatal(1,"missed injected fault %0d",k);
            end
        end
        $display("PASS 2000 complete RTL transfer periods and 18 independent registration/loss faults");
        $finish;
    end
endmodule
`default_nettype wire
