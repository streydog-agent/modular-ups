`timescale 1ns/1ps
// Negative controls. A simulation passing this bench documents the two hazards.
module false_return;
    reg xo=0, rst=0, master=0, enroll=1, bridge=1;
    always #5 xo=!xo;
    initial #119 rst=1;
    initial begin #251; forever #5000 master=!master; end
    wire normal, inverted, off_a, off_b,ok, shifted, fault, bad;
    reg forged_fb, forged_shift;
    // No connected converter. A coherent false pulse is present at the input.
    always @(normal) forged_fb<=#3300 normal;
    always @(inverted) forged_shift<=#3300 inverted;
    phase #(3,1,333,1) a(xo,rst,master,forged_fb && bridge,enroll,normal,ok,fault);
    phase #(3,1,333,1) b(xo,rst,!master,forged_shift,enroll,inverted,shifted,bad);
    phase_hold blank(xo,master,forged_fb,enroll,rst,off_a,off_b);
    always @(posedge xo) if ({off_a,off_b}!==0) $fatal(1,"hold outputs");
    time t;
    always @(posedge normal) t=$time;
    always @(posedge inverted) if(ok && shifted && ($time-t)!=5000)
        $fatal(1,"unexpected phase error");
    initial begin
        #900000;
        if ({ok,shifted,fault,bad}!==4'b1100) $fatal(1,"reassess coverage");
        $display("HAZARD coherent false feedback qualifies with converter absent");
        $display("HAZARD static polarity reversal qualifies 5000 ns late");
        bridge=0;
        #11000;
        if ({ok,fault}!==2'b01) $fatal(1,"missing feedback");
        bridge=1; #50000;
        if ({ok,fault}!==2'b01) $fatal(1,"relock");
        rst=0; #1;
        if ({normal,ok,inverted,shifted}!==0) $fatal(1,"reset");
        $display("PASS disconnected feedback, sticky fault, reset and constants");
        $finish;
    end
endmodule
