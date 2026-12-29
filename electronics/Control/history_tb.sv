`timescale 1ns/1ps
`default_nettype none
module c2_history_tb;
    reg XO_100M=0, CLK_RST_N;
    reg K1_NC,K1_NO,K2_NC,K2_NO;
    reg RAILS_OK,EXT_OK,RET_OK,POST_VALID,WAKE_EDGE;
    reg BR_HOT,BR_PEAK,BR_REVERSE,FAST_TRIP,INPUT_LOSS;
    reg WD_KICK,AUX_ARM,ENROLLED,CLOCK_ARM,PWM_REQ;
    reg LINK_OK,INTERLOCK_OK,CMD_FRESH,BIAS_OK,DRIVE_OK;
    reg FRONT_MADE,MAIN_FB,K_OUT_FB,CMD_PWM,CMD_DIG;
    reg POWER_OK,RX_VALID,CLK_OK,HARD_OK,STEP_TOGGLE;
    reg CS_N_P, SCLK_P, DIN_P;
    wire CMD_OK, LOAD_REQUEST, no_grant, no_load;
    wire SEQUENCE_OK,FPGA_SAFE_KICK,parked,no_kick;
    c2_history #(.TRIAL(1)) dry (.*);
    c2_history inhibited (.CMD_OK(no_grant),.LOAD_REQUEST(no_load),.SEQUENCE_OK(parked),.FPGA_SAFE_KICK(no_kick),.*);
    always #5 XO_100M=~XO_100M;
    always @(negedge XO_100M)
        if (parked!==0 || no_kick!==0 || no_grant!==0 || no_load!==0) $fatal(1,"Default must stay low");

    task automatic tick;
        repeat(5) @(negedge XO_100M);
    endtask
    task automatic expect_level(input bit level);
        tick();
        if (SEQUENCE_OK!==level) $fatal(1,"Unexpected sequence permission at %t",$time);
        if (!level && (FPGA_SAFE_KICK!==0 || CMD_OK!==0 || LOAD_REQUEST!==0)) $fatal(1,"Unsafe progress");
    endtask
    task automatic reset(input [3:0] role);
        CLK_RST_N=0;
        {K1_NC,K1_NO,K2_NC,K2_NO}=role;
        RAILS_OK=1; EXT_OK=1; RET_OK=1; POST_VALID=1; WAKE_EDGE=0;
        BR_HOT=0; BR_PEAK=0; BR_REVERSE=0; FAST_TRIP=0; INPUT_LOSS=0;
        WD_KICK=0; AUX_ARM=0; ENROLLED=0; CLOCK_ARM=0; PWM_REQ=0;
        LINK_OK=0; INTERLOCK_OK=0; CMD_FRESH=0; BIAS_OK=0; DRIVE_OK=0;
        FRONT_MADE=0; MAIN_FB=0; K_OUT_FB=0; CMD_PWM=0; CMD_DIG=0;
        CS_N_P=1; SCLK_P=0; DIN_P=0;
        POWER_OK=0; RX_VALID=0; CLK_OK=0; HARD_OK=0; STEP_TOGGLE=0;
        expect_level(0);
        CLK_RST_N=1;
        // A permanently affirmative return proof must block the very first attempt.
        expect_level(0);
        RET_OK=0; expect_level(0);
        RET_OK=1;
    endtask
    task automatic write_word(input [7:0] mode,input [31:0] epoch,
                              input integer length,input bit corrupt);
        reg [39:0] word;
        reg [79:0] packet;
        integer n;
        begin
            word={mode,epoch};
            packet={word,~word};
            if (corrupt) packet[21]=~packet[21];
            CMD_FRESH=1; tick();
            for(n=0;n<length;n=n+1) begin
                DIN_P=packet[79-(n%80)]; tick();
                SCLK_P=1; tick(); tick();
                SCLK_P=0; tick();
            end
            CMD_FRESH=0; tick();
        end
    endtask
    task automatic powered(input [3:0] role);
        reset(role);
        expect_level(1);
        STEP_TOGGLE=1; WD_KICK=1;
        expect_level(1);
        if (!FPGA_SAFE_KICK) $fatal(1,"Progress not seen");
        WD_KICK=0; tick(); WD_KICK=1; tick();
        if (FPGA_SAFE_KICK) $fatal(1,"Progress reused");
        STEP_TOGGLE=0; tick();
        if (FPGA_SAFE_KICK) $fatal(1,"Held high CPU");
        AUX_ARM=1; expect_level(1);
        WAKE_EDGE=1; LINK_OK=1; INTERLOCK_OK=(role==5); BIAS_OK=1; expect_level(1);
        POWER_OK=1; expect_level(1);
        ENROLLED=1; expect_level(1);
        CLOCK_ARM=1; expect_level(1);
        RX_VALID=1; DRIVE_OK=1; expect_level(1);
        CLK_OK=1; HARD_OK=1; expect_level(1);
        if (CMD_OK || LOAD_REQUEST) $fatal(1,"Missing grant accepted");
    endtask
    task automatic acquired(input [3:0] role);
        powered(role);
        write_word(8'hd2,1,80,0); expect_level(1);
        if (!CMD_OK || LOAD_REQUEST) $fatal(1,"First grant invalid");
        FRONT_MADE=1; expect_level(1);
        MAIN_FB=1; expect_level(1);
        K_OUT_FB=1; expect_level(1);
        PWM_REQ=1; expect_level(1);
        CMD_PWM=1; CMD_DIG=1; expect_level(1);
        if (LOAD_REQUEST) $fatal(1,"Export alone enabled load");
        write_word(8'hd3,2,80,0); expect_level(1);
        if (!CMD_OK || LOAD_REQUEST!==(role==5)) $fatal(1,"Key gate invalid");
    endtask
    integer i;
    initial begin
        for (i=0;i<16;i=i+1) begin
            reset(i[3:0]);
            expect_level(i==5||i==10);
        end
        reset(5); CMD_PWM=1; expect_level(0);
        reset(5); WAKE_EDGE=1; expect_level(0);
        reset(5); expect_level(1); CLOCK_ARM=1; expect_level(0);
        reset(5); expect_level(1); K_OUT_FB=1; expect_level(0);
        // Dark sense stuck high cannot qualify. An arbitrary turn-on delay
        // before POWER_OK is harmless, but early enrollment cannot recover.
        reset(5); INTERLOCK_OK=1; expect_level(0);
        reset(5); expect_level(1); AUX_ARM=1; expect_level(1);
        WAKE_EDGE=1; LINK_OK=1; BIAS_OK=1; repeat(200) tick();
        if (CMD_OK || LOAD_REQUEST || !SEQUENCE_OK) $fatal(1,"Slow sensor");
        INTERLOCK_OK=1; expect_level(1); POWER_OK=1; expect_level(1);
        reset(5); expect_level(1); AUX_ARM=1; expect_level(1);
        WAKE_EDGE=1; LINK_OK=1; BIAS_OK=1; tick();
        POWER_OK=1; expect_level(0); INTERLOCK_OK=1; expect_level(0);
        for (i=0;i<23;i=i+1) begin
            acquired(5);
            case(i)
                0: K2_NO=0;
                1: RET_OK=0;
                2: INPUT_LOSS=1;
                3: BR_HOT=1;
                4: BR_REVERSE=1;
                5: WAKE_EDGE=0;
                6: LINK_OK=0;
                7: BIAS_OK=0;
                8: CLK_OK=0;
                9: ENROLLED=0;
                10: FRONT_MADE=0;
                11: MAIN_FB=0;
                12: K_OUT_FB=0;
                13: RAILS_OK=0;
                14: HARD_OK=0;
                15: INTERLOCK_OK=0;
                16: POWER_OK=0;
                17: PWM_REQ=0;
                18: FAST_TRIP=1;
                19: EXT_OK=0;
                20: DRIVE_OK=0;
                21: RX_VALID=0;
                22: POST_VALID=0;
            endcase
            expect_level(0);
            K2_NO=1; RET_OK=1; INPUT_LOSS=0; BR_HOT=0; BR_REVERSE=0; WAKE_EDGE=1;
            LINK_OK=1; BIAS_OK=1; CLK_OK=1; ENROLLED=1; FRONT_MADE=1; MAIN_FB=1;
            K_OUT_FB=1; RAILS_OK=1; HARD_OK=1; INTERLOCK_OK=1; POWER_OK=1; PWM_REQ=1;
            FAST_TRIP=0; EXT_OK=1; DRIVE_OK=1; RX_VALID=1; POST_VALID=1;
            expect_level(0);
        end
        powered(5); write_word(8'hd3,1,80,0); expect_level(0); // load before export
        for (i=0;i<8;i=i+1) begin
            acquired(5);
            case(i)
                0: write_word(8'hd3,2,80,0); // duplicate
                1: write_word(8'hd3,4,80,0); // skipped
                2: write_word(8'hd3,3,80,1); // corrupted copy
                3: write_word(8'hd3,3,79,0);
                4: write_word(8'hd3,3,81,0);
                5: begin CS_N_P=0; write_word(8'hd3,3,80,0); CS_N_P=1; end
                6: write_word(8'hd4,3,80,0); // unknown type
                7: write_word(8'hd3,0,80,0);
            endcase
            expect_level(0);
            write_word(8'hd3,3,80,0); expect_level(0);
        end
        acquired(5);
        CS_N_P=0; SCLK_P=1; tick(); SCLK_P=0; tick(); CS_N_P=1; // jaw traffic
        write_word(8'hd2,3,80,0); expect_level(1);
        if (!CMD_OK || LOAD_REQUEST) $fatal(1,"Load inhibit also revoked station");
        // No message or a stuck command wire at either role must expire.
        // The finish edge is synchronized over two registers then committed.
        for (i=0;i<4;i=i+1) begin
            acquired((i<2)?5:10);
            repeat(149000) @(negedge XO_100M);
            write_word(8'hd3,3,80,0);
            if (!CMD_OK || LOAD_REQUEST!==(i<2)) $fatal(1,"Timely renewal failed");
            CMD_FRESH=i[0];
            repeat(159997) @(negedge XO_100M);
            if (!CMD_OK) $fatal(1,"Early expiry");
            @(negedge XO_100M);
            if (CMD_OK || LOAD_REQUEST || SEQUENCE_OK) $fatal(1,"Expiry missed");
            CMD_FRESH=0; tick();
            write_word(8'hd3,4,80,0); expect_level(0);
        end
        // One completion on the exact expiry edge. 1605 external ticks from
        // frame assertion to deassertion plus 3 ticks to synchronized capture.
        acquired(5);
        repeat(158385) @(negedge XO_100M);
        if (dry.left!==1608) $fatal(1,"Expiry collision timing");
        write_word(8'hd3,3,80,0);
        expect_level(0);
        $display("16 roles, dark and delayed interlock, 4 bad starts, 23 retained losses, framing, replay, exact expiry passed");
        $finish;
    end
endmodule
`default_nettype wire
