`timescale 1ns/1ps
`default_nettype none
module c2_history_tb;
    reg XO_100M=0, CLK_RST_N;
    reg K1_NC,K1_NO,K2_NC,K2_NO;
    reg RAILS_OK,EXT_OK,SUPPLY_OK,AUX_HOLD,LIVE;
    reg MAIN_PEAK,BR_PEAK,BR_REVERSE,FAST_TRIP,INPUT_LOSS;
    reg WD_KICK,AUX_ARM,ENROLLED,CLOCK_ARM,PWM_REQ;
    reg LINK_OK,INTERLOCK_OK,CMD_FRESH,BIAS_OK,DRIVE_OK;
    reg LV_MATCH,MAIN_VERIFIED,OUT_VERIFIED,CMD_PWM,CMD_DIG;
    reg OUT_MATCH,PILOT_OK,MEMBER_OK,BR_CLEAR;
    reg SLOT1,SLOT0,ADC_PROGRESS,RECOVERED,EN_PWM;
    reg TEST_REQ, CS_N_P,SCLK_P,DIN_P;
    reg CK_WD_OK;
    wire PRE_CMD,MAIN_CMD,JOIN_CMD,K_OUT_CMD,TEST_MODE,TEST_FIRE;
    wire LEADER_CMD,CLK_TX_S,UVLO_CMD,PWM_GATE,DE_REQ,CLK_D,STATUS_P;
    wire CMD_OK,LOAD_REQUEST,SEQUENCE_OK,FPGA_SAFE_KICK;
    reg entry,rx_loss,fb_loss;
    reg feed_cpu;
    integer kick_count,dog_age;
    // CPU events every 100 us. The board replay covers U1859 and U1852
    // explicitly. Here the same nominal retrigger time controls LIVE.
    always @(negedge XO_100M) begin
        if(!CLK_RST_N) begin kick_count=0; dog_age=0; end
        else begin
            if(feed_cpu) begin
                kick_count=kick_count==9999 ? 0 : kick_count+1;
                WD_KICK=kick_count>=9980;
            end
            if(FPGA_SAFE_KICK) dog_age=0;
            else if(dog_age<25600) dog_age=dog_age+1;
            if(dog_age>=25600 || !SEQUENCE_OK) LIVE<=0;
        end
    end
    integer period;
    wire CLK_RX=rx_loss ? 1'b1 : K1_NO ? (!DE_REQ || CLK_D) : (!entry || period<400);
    always @(posedge XO_100M) period<=(!entry || period==999) ? 0 : period+1;
    reg CLK_FB=0;
    always @(CLK_TX_S or fb_loss) CLK_FB<=#2500 CLK_TX_S && !fb_loss;
    c2_history #(.TRIAL(1),.TRANSFER_TICKS(40000),.PROGRESS_TICKS(14000),
        .PILOT_DWELL_BIT(5),.TEST_UNIT(7),.TX_WAIT(5000),.SLOW_BITS(3),.SUPERVISOR_BIT(15)) dry (.*);
    always #5 XO_100M=~XO_100M;
    reg [15:0] reply;
    integer last_rx,difference;
    always @(posedge CLK_RX) last_rx=$time;
    always @(posedge CLK_TX_S) begin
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
        require(!(SEQUENCE_OK || LOAD_REQUEST || PWM_GATE || MAIN_CMD ||
            JOIN_CMD || PRE_CMD || K_OUT_CMD || DE_REQ || UVLO_CMD ||
            FPGA_SAFE_KICK || TEST_FIRE || CMD_OK || CLK_TX_S),"withdrawal");
    endtask
    task automatic cold(input bit key, input bit pilot, input integer pos);
        CLK_RST_N=0;
        {K1_NC,K1_NO,K2_NC,K2_NO}=key ? 5 : 10;
        RAILS_OK=1; EXT_OK=1; SUPPLY_OK=1; AUX_HOLD=1; LIVE=0;
        MAIN_PEAK=0; BR_PEAK=0; BR_REVERSE=0; FAST_TRIP=0; INPUT_LOSS=0;
        WD_KICK=0; AUX_ARM=0; ENROLLED=0; CLOCK_ARM=0; PWM_REQ=0;
        LINK_OK=0; INTERLOCK_OK=0; CMD_FRESH=0; BIAS_OK=0; DRIVE_OK=0;
        TEST_REQ=0; OUT_MATCH=0; PILOT_OK=pilot; MEMBER_OK=!pilot;
        LV_MATCH=0; MAIN_VERIFIED=0; OUT_VERIFIED=0; CMD_PWM=0; CMD_DIG=0;
        CS_N_P=1; SCLK_P=0; DIN_P=0; CK_WD_OK=0;
        BR_CLEAR=0; {SLOT1,SLOT0}=pos; ADC_PROGRESS=0; RECOVERED=0; EN_PWM=0;
        entry=0; rx_loss=0; fb_loss=0; feed_cpu=0;
        shutdown();
        CLK_RST_N=1;
    endtask
    task automatic power(input bit key,input bit pilot,input integer pos);
        cold(key,pilot,pos); wait_n(8);
        BR_CLEAR=1; wait_n(6);
        require(SEQUENCE_OK && LEADER_CMD==key && !UVLO_CMD,"fresh manual start");
        WD_KICK=1; wait_n(4);
        require(FPGA_SAFE_KICK,"advancing heartbeats");
        wait_n(8); require(!FPGA_SAFE_KICK,"static kick"); WD_KICK=0;
        feed_cpu=1; AUX_ARM=1; wait_n(8); LIVE=1; BR_CLEAR=0; BIAS_OK=1; LINK_OK=1; INTERLOCK_OK=key;
        wait_n(8); ENROLLED=1; wait_n(3050); CLOCK_ARM=1;
        wait_n(24); entry=1;
        wait_n(17500);
        require(!UVLO_CMD && dry.rx_valid && !DRIVE_OK,"late reset keeps UVLO down");
        wait_n(16100);
        require(UVLO_CMD && DE_REQ==key && !CMD_OK && !dry.allowed,"valid received clock before lock");
        DRIVE_OK=1; CK_WD_OK=1;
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
        require(!JOIN_CMD && !PRE_CMD && MAIN_CMD && K_OUT_CMD && !LOAD_REQUEST,"both contacts");
        PWM_REQ=1; wait_n(6); require(PWM_GATE,"clean PA8 acceptance");
        EN_PWM=1; wait_n(5); CMD_PWM=1; CMD_DIG=1; wait_n(32);
        CMD_PWM=0; CMD_DIG=0; wait_n(10);
        require(dry.clean_pulse,"pulse readback");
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
        SUPPLY_OK=0; shutdown(); SUPPLY_OK=1; shutdown();
        $display("16 key codes, dark and stale arm, pilot loss and no automatic restart passed");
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
        TEST_REQ=1; wait_n(38*128); TEST_REQ=0; wait_n(8);
        RECOVERED=1; wait_n(8); write_word(8'hd2,3);
        require(!TEST_FIRE && !TEST_MODE && CMD_OK,"post-pulse release");
        finish();
        write_word(8'hd3,4); shutdown();
        $display("Pilot, phase slot 2, measured test and follower D3 rejection passed");
        power(0,0,1); pickup(1); write_word(8'hd1,2);
        TEST_REQ=1; wait_n(40); TEST_REQ=0; shutdown();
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
        TEST_REQ=1; wait_n(38*128); TEST_REQ=0; wait_n(8);
        RECOVERED=1; wait_n(8);
        fork
            write_word(8'hd2,3);
            begin wait_n(400); RECOVERED=0; wait_n(20); RECOVERED=1; end
        join
        shutdown();
        $display("Loss of recovery within D2 revoked release");
        $finish;
    end
endmodule
`default_nettype wire
