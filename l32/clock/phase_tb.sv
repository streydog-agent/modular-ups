`timescale 1ns/1ps
module phase_tb;
    reg clk=0, reset_n=0, broadcast=0;
    always #5 clk=~clk;
    initial #119 reset_n=1;
    initial begin #251; forever #5000 broadcast=~broadcast; end
    reg [7:0] attack=0;
    wire ref_line=(attack==1 ? 1'b0 : attack==2 ? 1'b1 : broadcast);
    wire [13:0] pulse,returned,allow,bad;
    wire p_bad,r_bad,f_bad,dead_r,dead_f,p3,r3,f3,p5,r5,f5,p16,r16,f16;
    wire invalid,invalid_r,invalid_f;
    phase blank(clk,reset_n,broadcast,1'b0,1'b1,p_bad,r_bad,f_bad);
    phase #(3,4,333,1) invalid_position(clk,reset_n,broadcast,1'b0,1'b1,invalid,invalid_r,invalid_f);
    phase #(3,3,333,1) lost_return(clk,reset_n,broadcast,1'b0,1'b1,,dead_r,dead_f);
    reg fb3,fb5,fb16;
    always @(p3) fb3<=#3300 p3;
    always @(p5) fb5<=#3300 p5;
    always @(p16) fb16<=#3300 p16;
    phase #(3,3,333,1) source3(clk,reset_n,broadcast,fb3,1'b1,p3,r3,f3);
    phase #(5,2,333,1) source5(clk,reset_n,broadcast,fb5,1'b1,p5,r5,f5);
    phase #(16,16,333,1) source16(clk,reset_n,broadcast,fb16,1'b1,p16,r16,f16);
    time rt;
    always @(posedge broadcast) rt=$time;
    function integer offset(input integer slot,input integer n);
        offset=((1000*slot+n/2)/n+6)*10+24;
    endfunction
    genvar g;
    generate for(g=0;g<14;g=g+1) begin: bank
        reg wide, delayed, normal;
        wire enroll=g!=0 || attack!=3;
        wire ref_i=(g==2 && attack==6) ? ~ref_line : ref_line;
        always @(pulse[g]) normal<=#3300 pulse[g];
        assign returned[g]=normal;
        always @(pulse[g]) delayed<=#3450 pulse[g];
        always @(pulse[g]) wide<=#3520 pulse[g];
        wire ret=(g==3 && attack==4) ? 1'b0 :
                 (g==4 && attack==5) ? delayed :
                 (g==6 && attack==7) ? (returned[g] || wide) : returned[g];
        phase #(14,g+1,333,1) u(clk,reset_n,ref_i,ret,enroll,pulse[g],allow[g],bad[g]);
        time prev;
        always @(posedge pulse[g]) begin
            if(!attack && ($time-rt)!=offset((g*5)%14,14))
                $fatal(1,"position %0d offset %0t expected %0d",g+1,$time-rt,offset(g*5%14,14));
            prev=$time;
        end
        always @(negedge pulse[g]) if(reset_n && $time>50000 && ($time-prev)!=250)
            $fatal(1,"pulse not 250 ns");
    end endgenerate
    always @(posedge p3) if(($time-rt)!=offset(2,3)) $fatal(1,"A edge");
    always @(posedge p5) if(($time-rt)!=offset(1,5)) $fatal(1,"B edge");
    always @(posedge p16) if(($time-rt)!=offset(15,16)) $fatal(1,"last edge");
    always @(posedge clk) if(reset_n && $time>10000 && (invalid_r || invalid || p_bad || r_bad || dead_r))
        $fatal(1,"invalid permit");
    integer i;
    initial begin
        #400000;
        if(allow!==0) $fatal(1,"premature arm");
        #500000;
        if(!(&allow && r3 && r5 && r16 && dead_f && invalid_f && f_bad))
            $fatal(1,"arm %h %h",allow,bad);
        $display("Valid offsets, high widths, acquisition, feedback proof and absent profile PASS");
        for(i=1;i<=7;i=i+1) begin
            @(posedge broadcast); #80; attack=i;
            #10500;
            case(i)
                1,2: if(allow!==0) $fatal(1,"lost head clock");
                3: if(allow!==14'h3ffe) $fatal(1,"roster loss");
                4: if(allow!==14'h3ff7) $fatal(1,"lost PLL output");
                5: if(allow!==14'h3fef) $fatal(1,"PLL phase jump");
                6: if(allow!==14'h3ffb) $fatal(1,"clock inversion");
                7: if(allow!==14'h3fbf) $fatal(1,"bad feedback width");
            endcase
            attack=0;
            #30000;
            if(!(|bad) || &allow) $fatal(1,"spontaneous recovery");
            $display("Incident %0d sticky fault mask %h PASS",i,bad);
            reset_n=0; #1000;
            if(allow!==0) $fatal(1,"reset");
            reset_n=1; #900000;
            if(allow!==14'h3fff) $fatal(1,"cold re-enable");
        end
        $finish;
    end
endmodule
