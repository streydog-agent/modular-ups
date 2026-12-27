`timescale 1ns/1ps
`default_nettype none

// Three dry launch profiles. A separate synthetic capture instrument
// compares the head, each receiver, the far end of R1801 and both legs.
// This is a continuity stress, not a request to start three converters.
module transfer_tb;
    reg xo=0, scope=0, master=0, reset_n=0, bias=0;
    reg observe=0, disturb=0, training=0;
    wire [2:0] tx, installed, dry, agree, failure, bad_agree, bad_failure;
    always #5 xo=!xo;
    initial begin #3; forever #5 scope=!scope; end
    initial begin
        #5001;
        forever begin master=1; #4000 master=0; #6000; end
    end
    wire #60 received=master;
    reg last_master=0, entered=0;
    wire head=master && !last_master;
    wire enter=head && training && !entered;
    always @(posedge scope) begin
        last_master<=master;
        if (enter) entered<=1;
    end

    // A coherent clock lacking the post-resistor observation cannot pass.
    // The diagnostic default also keeps both external pins low.
    wire no_tx, no_ready, missing_agree, missing_failure;
    station_dp blank(xo,received,master,bias,reset_n,no_tx,no_ready);
    observer #(3,1) missing(scope,reset_n,bias,dry[0],enter,head,station[0].rx_edge,
        1'b0,station[0].leg1,station[0].leg2,missing_agree,missing_failure);

    genvar i;
    generate for(i=0;i<3;i=i+1) begin: station
        localparam offset=i==0 ? 0 : i==1 ? 3330 : 6670;
        reg fb=0, leg1=0, leg2=0, last_rx=0, last_pin=0;
        integer count=0;
        time last,rise;
        wire rx=received && !(i==0 && disturb);
        wire uvlo=bias && !(i==1 && disturb);
        wire clock_return=fb && !(i==2 && disturb);
        station_dp #(3,i+1,253,1) dut(xo,rx,clock_return,uvlo,reset_n,tx[i],installed[i]);
        // clock_only is an internal diagnostic, not a pin or proof.
        assign dry[i]=dut.clock_only;
        wire #10 pin=tx[i];
        wire rx_edge=rx && !last_rx;
        wire pin_edge=pin && !last_pin;
        always @(posedge scope) begin
            last_rx<=rx;
            last_pin<=pin;
        end
        // Assume separate qualified reports for the PRECEDING complete
        // waveforms. Their timestamps come from the head fixture, never
        // from local TX or FB. Preserve CH2 across a head edge at slot 3.
        always @(posedge master) if(training) begin
            leg1<=#(offset+1405) 1; leg1<=#(offset+1415) 0;
            leg2<=#(offset+6405) 1; leg2<=#(offset+6415) 0;
        end
        observer #(3,i+1) monitor(scope,reset_n,uvlo,dry[i],enter,head,rx_edge,
            pin_edge,leg1,leg2,agree[i],failure[i]);
        // Clean SYNCOUT, but no converter, no first leg or no second leg.
        observer #(3,i+1) forged(scope,reset_n,uvlo,dry[i],enter,head,rx_edge,
            pin_edge,(i==2 && leg1),(i==1 && leg2),bad_agree[i],bad_failure[i]);

        always @(posedge tx[i]) begin
            rise=$time;
            if(observe) begin
                if($time-last!=10000) $fatal(1,"station %d period",i+1);
                if($time%10000!=((5145+offset)%10000))
                    $fatal(1,"station %d phase at %0d",i+1,$time);
                count=count+1;
            end
            last=$time;
            #2501 fb=1;
            #300 fb=0;
        end
        always @(negedge tx[i])
            if(observe && $time-rise!=250) $fatal(1,"station %d width",i+1);
        always @(negedge agree[i])
            if(observe) $fatal(1,"station %d lost comparison",i+1);
    end endgenerate

    always @(posedge scope) begin
        if(reset_n && (installed!==3'b000 || no_ready!==0 || no_tx!==0))
            $fatal(1,"authority from dry hardware");
        if(reset_n && (bad_agree!==3'b000 || missing_agree!==0))
            $fatal(1,"forged clock admitted");
    end

    initial begin
        #120 reset_n=1;
        #400 bias=1;
        #2200000;
        if(dry!==3'b111 || agree!==3'b000) $fatal(1,"dry clock acquisition");
        training=1;
        #150000;
        if(agree!==3'b000 || bad_failure!==3'b111 || missing_failure!==1)
            $fatal(1,"premature proof or missing fault");
        #50000;
        if(agree!==3'b111 || failure!==3'b000) $fatal(1,"two-leg comparison");
        $display("PASS P40 dry agreement, forged FB, missing pin and individual leg vetoes");
        observe=1;
        #50000;
        if(agree!==3'b111) $fatal(1,"loss in open interval");
        #19950000;
        observe=0;
        if(station[0].count!=2000 || station[1].count!=2000 || station[2].count!=2000)
            $fatal(1,"missing pulses");
        if(agree!==3'b111) $fatal(1,"loss during recharge");
        $display("PASS 2000 pulses per slot, fixed phases and synthetic continuity, zero installed authority");
        disturb=1;
        #30000;
        if(dry!==3'b000 || agree!==3'b000 || failure!==3'b111) $fatal(1,"loss ignored");
        disturb=0;
        #200000;
        if(dry!==3'b000 || agree!==3'b000 || failure!==3'b111) $fatal(1,"ungated recovery");
        $display("PASS missing reference, bias and return latched. HOLD");
        $finish;
    end
endmodule
`default_nettype wire
