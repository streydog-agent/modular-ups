`timescale 1ns/1ps
`default_nettype none
module control_tb;
    reg CMD_DIG=0, raw=0, freeze=0, halt_cpu=0, stale=0;
    reg CLK_RST_N=1, broadcast=0, feedback=0, ENROLLED=0, PWM_REQ=0;
    reg FAST_TRIP=0, BR_HOT=0, BR_PEAK=0, BR_REVERSE=0, BR_CLEAR=0;
    reg EXT_OK=1, RET_OK=1, BIAS_OK=1, RAILS_OK=1, INPUT_LOSS=0;
    reg TAP_OK=1, TAP_PARK=1, AUX_ARM=0, RUN_ARM=0;
    reg kick=0, fresh=0, CK_WD_OK=0, broken=0, missing=0, fault=0;
    wire WD_KICK=halt_cpu || kick, CMD_FRESH=stale || fresh;
    wire XO_100M=raw && !freeze, CLK_RX=broadcast && !missing;
    wire CLK_TX_S, UVLO_D, PWM_GATE, BRANCH_TRIP, HARD_OK, RUN_OK;
    wire CLK_FB=feedback && !broken, DRIVE_OK=UVLO_D && !fault;
    wire CK_PHASE_OK, CLK_OK, CLK_HELD, CK_LOST, POWER_OK, BR_LATCH;
    localparam integer ACQUIRE_TICKS=220000;
    control #(.COUNT(3),.POS(2),.FB(253),.PROFILE(1),.MAX_HIGH(500),.MIN_PERIOD(995),
              .ACQUIRE_TICKS(ACQUIRE_TICKS)) dut(.*);
    wire blank_aux,blank_gate,blank_tx;
    control blank(.UVLO_D(blank_aux),.PWM_GATE(blank_gate),.CLK_TX_S(blank_tx),
                  .BR_LATCH(),.BRANCH_TRIP(),.HARD_OK(),.RUN_OK(),.CK_PHASE_OK(),
                  .CLK_OK(),.CLK_HELD(),.CK_LOST(),.POWER_OK(),.*);
    // U1803 as a retriggerable external gate, not a counter in the FPGA.
    // 27.1 us is an illustrative test delay, not a component guarantee.
    wire pwm_driver = PWM_GATE && CK_WD_OK && DRIVE_OK && TAP_OK && EXT_OK && RET_OK && RAILS_OK;
    always #5 raw=!raw;
    always begin #5000; broadcast=1; #4000; broadcast=0; #1000; end
    always begin #99900; kick=1; fresh=1; #100; kick=0; fresh=0; end
    time last_launch=0, last_head=0, standby=0;
    always @(posedge CLK_RX) last_head=$time;
    always @(posedge UVLO_D) standby=$time;
    always @(posedge CLK_TX_S) begin
        last_launch=$time;
        if ($time-standby<1310720 || $time-last_head!=3415)
            $fatal(1,"standby/position timing %0d",$time-last_head);
        #2501; feedback=1; #300; feedback=0;
    end
    always #50 CK_WD_OK=last_launch!=0 && CLK_RST_N && $time-last_launch<27100;
    always @(posedge blank_tx or posedge blank_gate or posedge blank_aux)
        if(CLK_RST_N) $fatal(1,"blank profile drove output");
    task automatic idle;
        begin
            ENROLLED=0; PWM_REQ=0; AUX_ARM=0; RUN_ARM=0;
            #200; BR_CLEAR=1; #200; BR_CLEAR=0; #200;
            if(BRANCH_TRIP!==0 || PWM_GATE!==0) $fatal(1,"qualified reset");
        end
    endtask
    task automatic pulse_run;
        begin RUN_ARM=1; #100; RUN_ARM=0; #100; end
    endtask
    task automatic arm_aux;
        begin
            idle();
            #120000; ENROLLED=1; #200;
            AUX_ARM=1; #100; AUX_ARM=0; #100;
            if(UVLO_D!==1 || PWM_GATE!==0 || CK_LOST!==0) $fatal(1,"AUX arm");
        end
    endtask
    task automatic start;
        begin
            arm_aux();
            pulse_run();
            #2200000;
            if(RUN_OK!==1 || PWM_GATE!==0) $fatal(1,"missing P40 agreement");
            // Early RUN_ARM and requesting before re-arm must both fail.
            PWM_REQ=1; #200; pulse_run();
            if(PWM_GATE!==0) $fatal(1,"stale request");
            PWM_REQ=0; #100; pulse_run();
            PWM_REQ=1; #200;
            if(pwm_driver!==1) $fatal(1,"fresh request rejected");
        end
    endtask
    task automatic failed_start(input bit clock_failure);
        begin
            arm_aux();
            @(negedge UVLO_D);
            if($time-standby!=ACQUIRE_TICKS*10) $fatal(1,"wrong acquisition deadline");
            #800000;
            if(CK_LOST!==clock_failure || !dut.cpu_live || !dut.command_live ||
               BRANCH_TRIP!==1 || UVLO_D!==0 || RUN_OK!==0 ||
               PWM_GATE!==0 || CLK_TX_S!==0 || CK_WD_OK!==0)
                $fatal(1,"failed acquisition with active heartbeats");
            broken=0; missing=0; fault=0;
            AUX_ARM=1; #100; AUX_ARM=0; pulse_run();
            if(clock_failure) #4000000;
            if(CK_LOST!==clock_failure || BRANCH_TRIP!==1 || UVLO_D!==0 ||
               CLK_TX_S!==0 || RUN_OK!==0 || PWM_GATE!==0)
                $fatal(1,"failed acquisition auto-retry");
        end
    endtask
    task automatic stopped;
        begin
            #200;
            if(PWM_GATE!==0 || UVLO_D!==0 || BRANCH_TRIP!==1)
                $fatal(1,"no latched shutdown at %t",$time);
            pulse_run();
            if(PWM_GATE!==0 || UVLO_D!==0) $fatal(1,"automatic re-arm");
            // Reset while ENROLLED / PWM_REQ are still asserted must fail.
            PWM_REQ=1; BR_CLEAR=1; #100; BR_CLEAR=0; #200;
            if(BRANCH_TRIP!==1) $fatal(1,"illegal clear");
        end
    endtask
    initial begin
        #80000000; $fatal(1,"test timeout");
    end
    initial begin
        #3; CLK_RST_N=0; BR_CLEAR=1; #100; CLK_RST_N=1;
        #200; if(BRANCH_TRIP!==1) $fatal(1,"stale clear");
        BR_CLEAR=0; #200;
        broken=1; failed_start(1);
        $display("PASS no initial feedback, abort at %0d ticks, 4 ms restored without retry",ACQUIRE_TICKS);
        missing=1; failed_start(1);
        fault=1; failed_start(0);
        $display("PASS initial missing head and missing drive, explicit rearm required");
        start();
        PWM_REQ=0; #200;
        if(PWM_GATE!==0 || UVLO_D!==1) $fatal(1,"idle");
        PWM_REQ=1; #200;
        if(pwm_driver!==1) $fatal(1,"resume after valid idle");
        // A real nFAULT impulse captured between local clock edges must stick.
        @(negedge XO_100M); #1; fault=1; #2; fault=0;
        stopped();
        $display("PASS power-on, dry default, slot 2, early arm, stale high, fresh edge, nFAULT, bad clear");
        idle(); CMD_DIG=1; #200; CMD_DIG=0; stopped();
        start();
        repeat(3) begin CMD_DIG=1; #5000; CMD_DIG=0; #5000; end
        if (pwm_driver!==1) $fatal(1,"legal high width rejected");
        CMD_DIG=1; #5100; CMD_DIG=0; stopped();
        start(); CMD_DIG=1; #2100; CMD_DIG=0; #3000; CMD_DIG=1; #200;
        CMD_DIG=0; stopped();
        $display("PASS premature PWM, full trial width, excessive high, short period");
        start(); FAST_TRIP=1; #2; FAST_TRIP=0; stopped();
        idle(); BR_PEAK=1; #2; BR_PEAK=0; stopped();
        idle(); BR_REVERSE=1; #2; BR_REVERSE=0; stopped();
        idle(); BR_HOT=1; #2; BR_HOT=0; stopped();
        idle(); INPUT_LOSS=1; #2; INPUT_LOSS=0; stopped();
        $display("PASS direct pack, crest, reverse, thermal and input trips");
        start(); TAP_PARK=0; #100; TAP_PARK=1; stopped();
        start(); TAP_OK=0; #100; TAP_OK=1; stopped();
        start(); ENROLLED=0; #100; ENROLLED=1; stopped();
        start(); BIAS_OK=0; #100; BIAS_OK=1; stopped();
        start(); EXT_OK=0; #100; EXT_OK=1; stopped();
        start(); RAILS_OK=0; #100; RAILS_OK=1; stopped();
        start(); RET_OK=0; #100; RET_OK=1; stopped();
        $display("PASS tap motion, tap loss, enrollment, gate bias, external veto, rails, return");
        start(); broken=1; #20000; broken=0; stopped();
        if(CK_LOST!==1) $fatal(1,"lost sync indication");
        start(); missing=1; #20000; missing=0; stopped();
        // Frozen timing source, retaining a high output, U1803 must dominate.
        start(); @(posedge CLK_TX_S); #55; freeze=1; #28000;
        if(pwm_driver!==0 || PWM_GATE!==0) $fatal(1,"frozen system did not stop");
        freeze=0; stopped();
        $display("PASS missing SYNCOUT, missing head and local oscillator stop");
        start(); stale=1; #1820500; stale=0; stopped();
        start(); halt_cpu=1; #3000500; halt_cpu=0; stopped();
        $display("PASS independent stuck-high command and CPU inputs");
        $finish;
    end
endmodule
`default_nettype wire
