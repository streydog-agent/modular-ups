`timescale 1ns/1ps
`default_nettype none
module c2_history_tb;
    reg XO_100M=0, CLK_RST_N, stop_xo=0;
    reg K1_NC,K1_NO,K2_NC,K2_NO;
    reg RAILS_OK,PORT_LOCKED,CLIP_OK,N_WINDOW_OK,CHECK_SEAT;
    reg FAULT_N,EXT_OK,AUX_HOLD,LEG_VALID,STOP_N,COMP_OK;
    reg WD_KICK,AUX_ARM,ENROLLED,CLOCK_ARM,PWM_REQ;
    reg INTERLOCK_OK,CMD_FRESH,BIAS_OK,DRIVE_OK;
    reg LV_MATCH,MAIN_VERIFIED,OUT_VERIFIED,CMD_PWM;
    reg OUT_MATCH,PILOT_OK,MEMBER_OK,BR_CLEAR;
    reg SLOT1,SLOT0,ADC_PROGRESS,RECOVERED,EN_PWM;
    reg CS_N_P,SCLK_P,DIN_P;
    wire PRE_CMD,MAIN_CMD,JOIN_CMD,K_OUT_CMD,KEY_HW,TEST_FIRE;
    wire SYNC_GATE,UVLO_CMD,PWM_GATE,PWM_AND,CLK_DE,CLK_D,STATUS_P;
    wire LIVE,LOAD_REQUEST,FPGA_SAFE_KICK;
    wire CMD_OK=dry.CMD_OK, SEQUENCE_OK=dry.SEQUENCE_OK, TEST_MODE=dry.testing;
    reg entry,rx_loss,fb_loss,break_uv,break_cmd;
    integer kick_count,cpu_edges=0,test_edges=0;
    reg break_test,stuck_test;
    // U1859 uses elapsed simulation time, independent of XO_100M. Each
    // rising edge schedules expiry of that edge only, even if held high.
    // A new cold fixture represents a separate power cycle of the timer.
    localparam time WATCHDOG_NS=256000;
    time last_edge=0,expired_edge=0;
    always @(posedge FPGA_SAFE_KICK or negedge CLK_RST_N)
        if(!CLK_RST_N) last_edge<=0;
        else begin
            last_edge<=$time;
            expired_edge<=#WATCHDOG_NS $time;
        end
    wire PROGRESS_OK=last_edge>expired_edge;
    wire OUTPUT_DISABLE=!CLK_RST_N || !STOP_N || !COMP_OK || !PROGRESS_OK;
    wire MR_OK=LIVE && PROGRESS_OK;
    wire [7:0] buffered=OUTPUT_DISABLE ? 8'b0 :
        {PRE_CMD,MAIN_CMD,JOIN_CMD,K_OUT_CMD,UVLO_CMD,PWM_GATE,LOAD_REQUEST,TEST_FIRE};
    wire UVLO_D=buffered[3] && !break_uv;
    wire RUN_GRANTED=dry.run_granted;
    wire #2 TEST_REQ=stuck_test || (buffered[0] && !break_test);
    wire #2 CMD_DIG=PWM_AND && !break_cmd;
    reg feed_cpu;
    // The simulated CPU can still produce events with the FPGA clock stopped.
    always @(posedge WD_KICK) cpu_edges=cpu_edges+1;
    always @(posedge TEST_REQ) test_edges=test_edges+1;
    always #10 begin
        if(!CLK_RST_N) kick_count=0;
        else if(feed_cpu) begin
            kick_count=kick_count==9999 ? 0 : kick_count+1;
            WD_KICK=kick_count>=9980;
        end
    end
    integer period;
    wire CLK_RX=rx_loss ? 1'b1 : K1_NO ? (!CLK_DE || CLK_D) : (!entry || period<400);
    always @(posedge XO_100M) period<=(!entry || period==999) ? 0 : period+1;
    reg CLK_FB=0;
    always @(SYNC_GATE or fb_loss) CLK_FB<=#2500 SYNC_GATE && !fb_loss;
    c2_history #(.TRIAL(1),.TRANSFER_TICKS(40000),.PROGRESS_TICKS(14000),
        .PILOT_DWELL_BIT(5),.TEST_UNIT(7),.TX_WAIT(5000),.SLOW_BITS(3),.SUPERVISOR_BIT(15)) dry (.*);
    always #5 if(!stop_xo) XO_100M=~XO_100M;
    reg [15:0] reply;
    integer last_rx,difference;
    always @(posedge CLK_RX) last_rx=$time;
    always @(posedge SYNC_GATE) begin
        difference=($time-last_rx)/10;
        if (dry.position==2) difference=difference-333;
        if (dry.position==3) difference=difference-667;
        if (difference<10 || difference>14) $fatal(1,"slot offset error %d",difference);
    end
    task automatic wait_n(input integer n);
        repeat(n) @(negedge XO_100M);
    endtask
    task automatic require(input logic truth, input string label);
        if(truth!==1'b1) begin
            $display("phase offset %d, admitted %b settled %d proofs %d failed %b ready %b rx %b uv %b seen %d",difference,dry.phase.admit,dry.phase.core.settled,dry.phase.core.proofs,dry.phase.failed,dry.aligned,dry.rx_valid,UVLO_CMD,dry.phase.core.since_launch);
            $display("Failure at %t  %s  halted=%b order=%b bad=%b expiry=%b retained=%b e=%b sent=%b invalid=%b",
                $time,label,dry.halted,dry.bad_order,dry.pwm_bad,dry.timeout,dry.retained,dry.evidence,
                dry.bits,dry.invalid);
            $fatal(1);
        end
    endtask
    task automatic shutdown;
        wait_n(8);
        require(!(SEQUENCE_OK || LIVE || KEY_HW || LOAD_REQUEST || PWM_GATE || MAIN_CMD ||
            JOIN_CMD || PRE_CMD || K_OUT_CMD || CLK_DE || UVLO_CMD ||
            FPGA_SAFE_KICK || TEST_FIRE || CMD_OK || SYNC_GATE || RUN_GRANTED ||
            PWM_AND || CMD_DIG),"withdrawal");
    endtask
    // The physical buffer shares OUTPUT_DISABLE. These exclusions
    // belong to the sequencer and must also hold during overlapping pickup.
    always @(posedge XO_100M) if(CLK_RST_N) begin
        if(PRE_CMD || JOIN_CMD)
            require(!(PRE_CMD && JOIN_CMD) && !RUN_GRANTED && !PWM_GATE &&
                    !PWM_AND && !TEST_FIRE && !LOAD_REQUEST,"resistor conflict");
        if(MAIN_CMD) require(dry.match_in,"main without match");
        if(K_OUT_CMD) require(dry.out_match,"output without match");
        if(RUN_GRANTED) require(MAIN_CMD && K_OUT_CMD && dry.main && dry.out_made &&
            !TEST_MODE && !dry.window,"run before pickup or during test");
        if(PWM_AND) require(RUN_GRANTED && PWM_GATE && EN_PWM && CMD_PWM,"unmasked PA8");
    end
    task automatic cold(input bit key, input bit pilot, input integer pos);
        CLK_RST_N=0;
        {K1_NC,K1_NO,K2_NC,K2_NO}=key ? 5 : 10;
        RAILS_OK=1; PORT_LOCKED=1; CLIP_OK=1; N_WINDOW_OK=1; CHECK_SEAT=1;
        FAULT_N=1; EXT_OK=1; AUX_HOLD=1; LEG_VALID=1; STOP_N=1; COMP_OK=1;
        break_test=0; stuck_test=0;
        WD_KICK=0; AUX_ARM=0; ENROLLED=0; CLOCK_ARM=0; PWM_REQ=0;
        INTERLOCK_OK=0; CMD_FRESH=0; BIAS_OK=0; DRIVE_OK=0;
        OUT_MATCH=0; PILOT_OK=pilot; MEMBER_OK=!pilot;
        LV_MATCH=0; MAIN_VERIFIED=0; OUT_VERIFIED=0; CMD_PWM=0;
        CS_N_P=1; SCLK_P=0; DIN_P=0;
        BR_CLEAR=0; {SLOT1,SLOT0}=pos; ADC_PROGRESS=0; RECOVERED=0; EN_PWM=0;
        entry=0; rx_loss=0; fb_loss=0; feed_cpu=0; break_uv=0; break_cmd=0;
        shutdown();
        CLK_RST_N=1;
    endtask
    task automatic start(input bit key,input bit pilot,input integer pos);
        cold(key,pilot,pos); wait_n(8);
        BR_CLEAR=1; wait_n(6);
        require(SEQUENCE_OK && dry.leader==key && !UVLO_CMD,"fresh manual start");
        WD_KICK=1; wait_n(4);
        require(FPGA_SAFE_KICK,"advancing heartbeats");
        wait_n(8); require(!FPGA_SAFE_KICK,"static kick"); WD_KICK=0;
        feed_cpu=1; AUX_ARM=1; wait_n(8);
        require(LIVE && KEY_HW==key,"held manual clear and watchdog-qualified arm");
        BR_CLEAR=0;
    endtask
    task automatic power(input bit key,input bit pilot,input integer pos);
        start(key,pilot,pos);
        BIAS_OK=1; INTERLOCK_OK=key;
        wait_n(8); ENROLLED=1; wait_n(3050); CLOCK_ARM=1;
        wait_n(24); entry=1;
        wait_n(17500);
        require(!UVLO_CMD && dry.rx_valid && !DRIVE_OK,"late reset keeps UVLO down");
        wait_n(16100);
        require(UVLO_CMD && CLK_DE==key && !CMD_OK && !dry.allowed,"valid received clock before lock");
        DRIVE_OK=1;
        wait_n(224000);
        require(dry.allowed && SEQUENCE_OK && !CMD_OK && !LOAD_REQUEST,"clock feedback");
    endtask
    task automatic packet(input [7:0] mode,input [31:0] ordinal,input integer length,
                          input bit corrupt,input bit permit);
        reg [39:0] word;
        reg [79:0] transfer;
        integer i;
        begin
            word={mode,ordinal}; transfer={word,~word}; reply=0;
            if(corrupt) transfer[24]=~transfer[24];
            CMD_FRESH=permit; wait_n(5); CS_N_P=0; wait_n(5);
            for(i=0;i<length;i=i+1) begin
                DIN_P=transfer[79-(i%80)]; wait_n(5);
                SCLK_P=1;
                if(i<16) reply={reply[14:0],STATUS_P};
                wait_n(10); SCLK_P=0; wait_n(5);
            end
            CS_N_P=1; wait_n(5); CMD_FRESH=0; wait_n(5);
        end
    endtask
    task automatic write_word(input [7:0] mode,input [31:0] ordinal);
        packet(mode,ordinal,80,0,1);
    endtask
    task automatic pickup(input bit test);
        write_word(test ? 8'hd0 : 8'hd2,1);
        require(CMD_OK && !LOAD_REQUEST && TEST_MODE==test,"local grant");
        if(PILOT_OK) begin
            require(!PRE_CMD && !K_OUT_CMD,"pilot waits for measured dead bus");
            OUT_MATCH=1; wait_n(7); require(K_OUT_CMD && !PRE_CMD,"pilot first");
            wait_n(36);
        end
        require(PRE_CMD && !MAIN_CMD && !JOIN_CMD,"input charge");
        ADC_PROGRESS=1; wait_n(6);
        if(PILOT_OK) begin OUT_VERIFIED=1; wait_n(6); end
        LV_MATCH=1; wait_n(6);
        require(PRE_CMD && MAIN_CMD,"maintain input overlap");
        MAIN_VERIFIED=1; wait_n(8);
        require(!PRE_CMD && MAIN_CMD && K_OUT_CMD==PILOT_OK,"main pickup");
    endtask
    task automatic finish;
        if(!PILOT_OK) begin
            require(JOIN_CMD && !K_OUT_CMD,"output charge");
            ADC_PROGRESS=0; wait_n(6);
            OUT_MATCH=1; wait_n(6);
            require(JOIN_CMD && K_OUT_CMD,"maintain output overlap");
            OUT_VERIFIED=1; wait_n(6);
        end
        require(!JOIN_CMD && !PRE_CMD && MAIN_CMD && K_OUT_CMD && RUN_GRANTED && !LOAD_REQUEST,"both contacts");
        PWM_REQ=1; wait_n(6); require(PWM_GATE,"clean PA8 acceptance");
        EN_PWM=1; wait_n(5); CMD_PWM=1; wait_n(32);
        require(PWM_AND && CMD_DIG,"forward pulse through fabric");
        CMD_PWM=0; wait_n(10);
        require(dry.clean_pulse,"pulse readback");
    endtask
    task automatic oscillator_stall;
        integer cpu_before,tests_before;
        time edge_at_stop;
        power(0,1,2); pickup(1);
        tests_before=test_edges;
        write_word(8'hd1,2);
        // Stop during a high kick while the pilot holds both relays and
        // TEST_REQ is active. Keep the MCU running through the whole stall.
        feed_cpu=0; WD_KICK=0; wait_n(8); WD_KICK=1; wait_n(4);
        require(FPGA_SAFE_KICK && PROGRESS_OK && TEST_REQ && MR_OK &&
                buffered==8'b01011001,"pilot test and edge before stall");
        stop_xo=1; feed_cpu=1; cpu_before=cpu_edges; edge_at_stop=last_edge;
        #(edge_at_stop+WATCHDOG_NS-$time-1);
        require(!XO_100M && FPGA_SAFE_KICK && last_edge==edge_at_stop &&
                cpu_edges>=cpu_before+2 && TEST_REQ && MR_OK,"no early expiry or new kick");
        #4;
        require(!XO_100M && !PROGRESS_OK && OUTPUT_DISABLE && buffered==0 &&
                !MR_OK && !TEST_REQ && !LIVE && !dry.armed,"withdrawal with no XO edges");
        stop_xo=0; wait_n(11000);
        write_word(8'hd1,3); shutdown();
        require(dry.halted && !MR_OK && OUTPUT_DISABLE && buffered==0 &&
                test_edges==tests_before+1,"no rearm or second pulse after clock recovery");
        $display("Stopped XO during D1, independent 256 us expiry and no restart passed");
    endtask
    // Separate test of the unscaled dwell. Each tick represents 4096
    // local cycles. Challenge a 28 ms reset withdrawal and partial restart.
    reg start_good=0,settle_rst=0;
    wire settled;
    c2_settle actual(XO_100M,settle_rst,start_good,1'b1,settled);
    integer k;
    initial begin
        cold(1,0,3); settle_rst=1; start_good=1;
        wait_n(684); require(!settled,"28 ms end of MR delay");
        start_good=0; wait_n(2); start_good=1;
        wait_n(1023); require(!settled,"dwell restarted on bias dip");
        wait_n(1); require(settled,"1024 ticks of continuous good bias");
        $display("Full 4096-cycle tick count held UVLO past 28 ms and reset on a dip");
        for(k=0;k<16;k=k+1) begin
            cold(1,0,1); {K1_NC,K1_NO,K2_NC,K2_NO}=k;
            wait_n(8); BR_CLEAR=1; wait_n(8);
            require(SEQUENCE_OK==(k==5 || k==10),"key truth table");
        end
        cold(1,1,2); BR_CLEAR=1; shutdown();
        cold(1,1,2); wait_n(8); CMD_PWM=1; BR_CLEAR=1; shutdown();
        cold(0,0,1); wait_n(8); MEMBER_OK=0; BR_CLEAR=1; shutdown();
        cold(1,1,3); wait_n(8); BR_CLEAR=1; wait_n(8);
        require(SEQUENCE_OK,"cold retained");
        RAILS_OK=0; shutdown(); RAILS_OK=1; shutdown();
        cold(1,1,3); wait_n(8); BR_CLEAR=1; wait_n(8);
        STOP_N=0; shutdown(); STOP_N=1; shutdown();
        $display("16 key codes, dark and stale arm, pilot loss and no automatic restart passed");
        cold(1,1,3); wait_n(8); BR_CLEAR=1; wait_n(8); AUX_ARM=1; shutdown();
        for(k=0;k<10;k=k+1) begin
            start(1,0,3);
            case(k)
                0: RAILS_OK=0; 1: PORT_LOCKED=0; 2: CLIP_OK=0; 3: N_WINDOW_OK=0;
                4: CHECK_SEAT=0; 5: FAULT_N=0; 6: EXT_OK=0; 7: AUX_HOLD=0;
                8: LEG_VALID=0; 9: AUX_ARM=0;
            endcase
            shutdown();
        end
        start(1,0,3); #1 COMP_OK=0; #1 require(!LIVE,"asynchronous clear");
        COMP_OK=1; shutdown();
        $display("Every contact, stale arm and direct sub-cycle veto rejected");
        oscillator_stall();
        power(1,0,3);
        packet(0,0,16,0,0);
        require(reply[15:9]==7'b1101111 && !dry.left,"SPI status only");
        pickup(0); finish(); write_word(8'hd3,2);
        require(LOAD_REQUEST && CMD_OK,"keyed enable after export");
        rx_loss=1; wait_n(1100); shutdown();
        $display("Keyed reference, phase slot 3, low D2 then live D3, return loss passed");
        power(0,1,2); pickup(1);
        require(!JOIN_CMD && MAIN_CMD && K_OUT_CMD,"pilot retains both for testing");
        write_word(8'hd1,2); require(TEST_FIRE && TEST_MODE,"pulse grant");
        wait_n(38*128+8); require(!TEST_FIRE && dry.finished,"bounded pulse");
        RECOVERED=1; wait_n(8); write_word(8'hd2,3);
        require(!TEST_FIRE && !TEST_MODE && CMD_OK,"post-pulse release");
        finish();
        write_word(8'hd3,4); shutdown();
        $display("Pilot, phase slot 2, measured test and follower D3 rejection passed");
        power(0,0,1); pickup(1); write_word(8'hd1,2);
        wait_n(40); break_test=1; shutdown(); break_test=0; shutdown();
        $display("Slot 1, follower isolated test and truncated pulse passed");
        power(1,1,3); packet(8'hd2,1,80,1,1); shutdown();
        power(0,0,1); write_word(8'hd2,1); write_word(8'hd2,1); shutdown();
        power(0,0,1); write_word(8'hd2,1); wait_n(14020); shutdown();
        power(0,0,1); write_word(8'hd2,1); LV_MATCH=1; wait_n(6); shutdown();
        $display("Corrupt word, replay, stagnant resistor and uncorroborated pickup rejected");
        power(1,0,3); pickup(0); finish(); fb_loss=1; wait_n(1600); shutdown();
        $display("Missing LM5170 return rejected");
        power(0,1,2); write_word(8'hd2,1);
        feed_cpu=0; WD_KICK=0; wait_n(25605); shutdown();
        require(!PROGRESS_OK && OUTPUT_DISABLE && !MR_OK && buffered==0,"stopped CPU");
        $display("Stalled MCU and hardware expiry revoked the arm");
        power(0,1,2); write_word(8'hd2,1);
        wait_n(159970); require(CMD_OK,"early expiry");
        wait_n(30); shutdown();
        $display("1.6 ms grant expiry without a fresh ordinal passed");
        power(0,0,1); write_word(8'hd2,1);
        LV_MATCH=1; MAIN_VERIFIED=1; wait_n(6); shutdown();
        power(0,0,1); pickup(0);
        OUT_MATCH=1; OUT_VERIFIED=1; wait_n(6); shutdown();
        $display("Equal-voltage simultaneous pickup assertions rejected on both relays");
        power(0,0,1); pickup(1); write_word(8'hd1,2);
        wait_n(38*128+8); require(!TEST_FIRE && dry.finished,"bounded pulse");
        RECOVERED=1; wait_n(8);
        fork
            write_word(8'hd2,3);
            begin wait_n(400); RECOVERED=0; wait_n(20); RECOVERED=1; end
        join
        shutdown();
        $display("Loss of recovery within D2 revoked release");
        power(0,0,1); write_word(8'hd2,1);
        require(PRE_CMD,"precharge active"); PWM_REQ=1; shutdown();
        power(0,0,1); pickup(0);
        require(JOIN_CMD,"join active"); stuck_test=1; shutdown();
        power(0,0,1); pickup(0); LV_MATCH=0; shutdown();
        power(1,0,3); pickup(0); finish(); INTERLOCK_OK=0; shutdown();
        $display("Precharge, join, pickup and keyed loop withdrawal passed");
        power(0,0,1); pickup(0); finish();
        @(posedge SYNC_GATE); #1 break_uv=1; #1 require(!SYNC_GATE,"UVLO cuts sync within a cycle");
        wait_n(1600); shutdown();
        power(0,0,1); pickup(0); finish(); wait_n(4958);
        CMD_PWM=1; #3 require(CMD_DIG,"second pulse");
        EN_PWM=0; #3 require(!CMD_DIG,"EN cuts command within a cycle"); shutdown();
        power(0,0,1); pickup(0); finish(); wait_n(4958);
        break_cmd=1; CMD_PWM=1; wait_n(10);
        require(PWM_AND && !CMD_DIG,"open CMD_DIG return");
        wait_n(10); shutdown();
        $display("Asynchronous SYNC and PA8 masking and broken command return passed");
        power(0,0,1); pickup(1); write_word(8'hd1,2);
        write_word(8'hd1,3); write_word(8'hd1,4);
        require(TEST_FIRE,"D1 renewal during pulse"); wait_n(1700);
        require(!TEST_FIRE && dry.finished,"D1 renewal did not extend pulse");
        write_word(8'hd1,5); require(!TEST_FIRE,"no retrigger on D1");
        power(0,0,1); pickup(1); write_word(8'hd1,2);
        stuck_test=1; wait_n(43*128); shutdown();
        $display("No retrigger and stuck test wire checked");
        $finish;
    end
endmodule
`default_nettype wire
