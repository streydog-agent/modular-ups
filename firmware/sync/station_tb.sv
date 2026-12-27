`timescale 1ns/1ps
`default_nettype none
module station_tb;
    // Time compressed to the end of POR. All ordinary gates are zero-delay.
    reg CLK_RST_N = 1, POWER_OK = 1, HARD_OK = 0, BIAS_OK = 0;
    reg BR_CLEAR = 0, FAST_TRIP = 0, BRANCH_TRIP = 0, INPUT_LOSS = 0;
    reg ENROLLED = 0, AUX_ARM = 0, RUN_ARM = 0, PWM_REQ = 0;
    reg broadcast = 0, osc = 0, freeze = 0;
    reg fault = 0, ref_low = 0, ref_high = 0, open_fb = 0, wide = 0;
    reg no_standby = 0, fb_pin = 0, CK_WD_OK = 0;
    always #5 osc = !osc;
    wire XO_100M = !freeze && osc;
    always begin #5000; broadcast=1; #4000; broadcast=0; #1000; end
    wire CLK_RX = ref_high || (!ref_low && broadcast);
    wire SYNCIN, CK_PHASE_OK, invalid_pulse, invalid_proof;
    wire SYNCOUT = fb_pin && !open_fb && !no_standby;
    wire NFAULT_D;
    `include "hard.svh"
    assign NFAULT_D = UVLO_D && !fault;
    // Counterfactual replay of the unguarded clock path into the existing
    // discrete gates. The real seven-pin station_dp forces CK_PHASE_OK low.
    station_timing #(3,2,253,1) dut (XO_100M,CLK_RX,CLK_FB,UVLO_D,CLK_RST_N,SYNCIN,CK_PHASE_OK);
    station_dp invalid (XO_100M,CLK_RX,CLK_FB,UVLO_D,CLK_RST_N,invalid_pulse,invalid_proof);

    // Controller proxy. R521 assumed effective. Suppress all feedback until
    // standby, then supply a return with a calibrated proxy offset, while
    // EN1 is physically held off by R607 and JP602 is open.
    reg stopped_high=0;
    always @(posedge freeze) if(SYNCIN) stopped_high=1;
    time t_aux, t_sync, t_last_ref, t_good;
    always @(posedge UVLO_D) t_aux = $time;
    always @(posedge CLK_RX) t_last_ref = $time;
    always @(posedge CLK_OK) t_good = $time;
    always @(posedge SYNCIN) begin
        t_sync = $time;
        if(UVLO_D && ($time-t_aux)<1310720) $fatal(1,"insufficient standby dwell");
        if(UVLO_D && !ref_low && !ref_high && ($time-t_last_ref)!=3415)
            $fatal(1,"incorrect station phase %0d ns",$time-t_last_ref);
        if(UVLO_D && ($time-t_aux)>=300000) begin
            #2501; fb_pin=1;
            #(wide ? 600 : 300); fb_pin=0;
        end
    end
    always @(negedge SYNCIN) begin
        if(CLK_RST_N && !stopped_high && $time-t_sync!=250) $fatal(1,"incorrect SYNCIN width");
        if(stopped_high && PWM_DRV!==0) $fatal(1,"XO resumed before veto");
        stopped_high=0;
    end
    always @(posedge invalid_pulse or posedge invalid_proof)
        if(CLK_RST_N) $fatal(1,"blank image active");

    // U1803 continuous re-trigger model with a 10 ns observation granularity.
    // 27.1 us is a test allocation, not a guaranteed tolerance.
    always #10 CK_WD_OK = CLK_RST_N && ($time-t_sync < 27100);
    task automatic pulse_aux;
        begin AUX_ARM=1; #100; AUX_ARM=0; #100; end
    endtask
    task automatic pulse_run;
        begin RUN_ARM=1; #100; RUN_ARM=0; #100; end
    endtask
    task automatic cold;
        begin
            CLK_RST_N=0; BR_CLEAR=1; POWER_OK=0; HARD_OK=0;
            ENROLLED=0; BIAS_OK=0; PWM_REQ=0; AUX_ARM=0; RUN_ARM=0;
            freeze=0; fault=0; ref_low=0; ref_high=0; open_fb=0;
            wide=0; FAST_TRIP=0; BRANCH_TRIP=0; INPUT_LOSS=0; no_standby=0;
            #30000;
            if({UVLO_D,PWM_DRV,CLK_HELD,PWM_PERMIT}!==4'b0) $fatal(1,"asynchronous cold inhibit");
            pulse_aux(); pulse_run();
            if({UVLO_D,PWM_DRV,CLK_HELD,PWM_PERMIT}!==4'b0) $fatal(1,"POR latch state");
            #100; CLK_RST_N=1; BR_CLEAR=0; POWER_OK=1; BIAS_OK=1; HARD_OK=1;
            #200; pulse_aux(); ENROLLED=1; #200;
            if(UVLO_D!==0) $fatal(1,"enrollment level armed UVLO");
            pulse_aux();
            if(UVLO_D!==1 || CLK_OK!==0) $fatal(1,"cold standby sequence");
            pulse_run();
            PWM_REQ=1; #100; PWM_REQ=0;
            #1000;
            if(PWM_DRV!==0 || PWM_PERMIT!==0 || CLK_HELD!==0)
                $fatal(1,"accepted unqualified start");
        end
    endtask
    task automatic train_run;
        begin
            cold();
            #2200000;
            if(CLK_OK!==1 || UVLO_D!==1 || RUN_OK!==1 || PWM_PERMIT!==0)
                $fatal(1,"training or early run failed, CLK_OK=%b",CLK_OK);
            if(t_good-t_aux<2110000 || t_good-t_aux>2150000)
                $fatal(1,"clock qualification interval %0d",t_good-t_aux);
            pulse_run();
            if(PWM_DRV!==0 || PWM_PERMIT!==1) $fatal(1,"request needed");
            PWM_REQ=1; #200;
            if(PWM_DRV!==1 || CLK_HELD!==1) $fatal(1,"no valid request");
        end
    endtask
    integer i, file;
    time inject, latched_off, bound;
    string incident;
    always @(negedge PWM_DRV) latched_off=$time;
    initial begin
        file=$fopen("P40Incidents.csv","w");
        $fdisplay(file,"incident,aux_to_proof_ns,logic_only_to_PWM_DRV_low_ns,UVLO_D_after_31us,PWM_PERMIT_after_31us,restoration_without_new_arms");
        #1; cold();
        no_standby=1; #2300000; pulse_run(); PWM_REQ=1; #100;
        if(PWM_DRV!==0 || CLK_OK!==0 || !dut.failed) $fatal(1,"absent standby proof");
        no_standby=0; #30000;
        if(CLK_OK!==0) $fatal(1,"fault not sticky");
        $display("No standby SYNCOUT, default image and unqualified starts inhibited");
        cold();
        #30000; ENROLLED=0; #10000; ENROLLED=1;
        #100; pulse_aux(); #2250000;
        if(CLK_OK!==0 || !dut.spent || SYNCIN!==0) $fatal(1,"interrupted dwell");
        $display("Re-asserting AUX_ARM cannot restart interrupted pre-training dwell");
        for(i=1; i<=18; i=i+1) begin
            train_run();
            @(posedge SYNCIN); #10;
            inject=$time;
            bound=0;
            case (i)
                1: begin incident="lost_reference_low"; ref_low=1; bound=10100; end
                2: begin incident="lost_reference_high"; ref_high=1; bound=10100; end
                3: begin incident="missing_feedback"; open_fb=1; bound=3500; end
                4: begin incident="wide_feedback"; wide=1; bound=3800; end
                5: begin incident="XO_stop_sync_high"; freeze=1; bound=27110; end
                6: begin incident="XO_stop_sync_low"; #300; inject=$time; freeze=1; bound=27110; end
                7: begin incident="nFAULT_D_low"; fault=1; end
                8: begin incident="BIAS_OK_low"; BIAS_OK=0; end
                9: begin incident="HARD_OK_low"; HARD_OK=0; end
                10: begin incident="POWER_OK_low"; POWER_OK=0; end
                11: begin incident="ENROLLED_low"; ENROLLED=0; end
                12: begin incident="BR_CLEAR_high"; BR_CLEAR=1; end
                13: begin incident="FAST_TRIP_high"; FAST_TRIP=1; end
                14: begin incident="BRANCH_TRIP_high"; BRANCH_TRIP=1; end
                15: begin incident="INPUT_LOSS_high"; INPUT_LOSS=1; end
                16: begin incident="CLK_RST_N_low"; CLK_RST_N=0; end
                17: begin
                    incident="feedback_lost_after_valid_pulse";
                    @(negedge SYNCOUT); #10; inject=$time; open_fb=1; bound=10100;
                end
                18: begin
                    incident="reference_lost_after_valid_high";
                    @(negedge CLK_RX); #10; inject=$time; ref_low=1; bound=6100;
                end
            endcase
            #31000;
            if(PWM_DRV!==0 || PWM_PERMIT!==0 || latched_off<inject || latched_off-inject>bound)
                $fatal(1,"disable %s dt=%0d",incident,latched_off-inject);
            if(i!=7 && UVLO_D!==0) $fatal(1,"UVLO not cleared %s",incident);
            $fwrite(file,"%s,%0d,%0d,%b,%b,",incident,t_good-t_aux,latched_off-inject,UVLO_D,PWM_PERMIT);
            // Restore all inputs, including another PWM_REQ edge. No fresh arm.
            ref_high=0; ref_low=0; wide=0; open_fb=0; freeze=0; fault=0;
            BIAS_OK=1; HARD_OK=1; POWER_OK=1; ENROLLED=1; BR_CLEAR=0;
            FAST_TRIP=0; BRANCH_TRIP=0; INPUT_LOSS=0; CLK_RST_N=1;
            #40000; PWM_REQ=0; #500; PWM_REQ=1; #30000;
            if(PWM_DRV!==0 || PWM_PERMIT!==0) $fatal(1,"latched off %s",incident);
            $fdisplay(file,"held_off");
            $display("%s PASS",incident);
        end
        $fclose(file);
        $finish;
    end
    initial #50000000 $fatal(1,"simulation timeout");
endmodule
`default_nettype wire
