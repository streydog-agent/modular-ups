`timescale 1ns/1ps
`default_nettype none
module c2_history_tb;
    reg XO_100M=0, CLK_RST_N;
    reg K1_NC,K1_NO,K2_NC,K2_NO;
    reg RAILS_OK,EXT_OK,RET_OK,POST_VALID,WAKE_EDGE;
    reg BR_HOT,BR_PEAK,BR_REVERSE,FAST_TRIP,INPUT_LOSS;
    reg WD_KICK,AUX_ARM,ENROLLED,RUN_ARM,PWM_REQ;
    reg LINK_OK,DOCK_OK,S7_ACTIVE,BIAS_OK,DRIVE_OK;
    reg FRONT_MADE,MAIN_FB,K_OUT_FB,CMD_PWM,CMD_DIG;
    reg POWER_OK,RX_VALID,CLK_OK,RUN_OK,HARD_OK,STEP_TOGGLE;
    wire SEQUENCE_OK,FPGA_SAFE_KICK,parked,no_kick;
    c2_history #(.TRIAL(1)) dry (.*);
    c2_history inhibited (.SEQUENCE_OK(parked),.FPGA_SAFE_KICK(no_kick),.*);
    always #5 XO_100M=~XO_100M;
    always @(negedge XO_100M)
        if (parked!==0 || no_kick!==0) $fatal(1,"Default must stay low");

    task automatic tick;
        repeat(5) @(negedge XO_100M);
    endtask
    task automatic expect_level(input bit level);
        tick();
        if (SEQUENCE_OK!==level) $fatal(1,"Unexpected sequence permission at %t",$time);
        if (!level && FPGA_SAFE_KICK!==0) $fatal(1,"Unsafe progress");
    endtask
    task automatic reset(input [3:0] role);
        CLK_RST_N=0;
        {K1_NC,K1_NO,K2_NC,K2_NO}=role;
        RAILS_OK=1; EXT_OK=1; RET_OK=1; POST_VALID=1; WAKE_EDGE=0;
        BR_HOT=0; BR_PEAK=0; BR_REVERSE=0; FAST_TRIP=0; INPUT_LOSS=0;
        WD_KICK=0; AUX_ARM=0; ENROLLED=0; RUN_ARM=0; PWM_REQ=0;
        LINK_OK=0; DOCK_OK=0; S7_ACTIVE=0; BIAS_OK=0; DRIVE_OK=0;
        FRONT_MADE=0; MAIN_FB=0; K_OUT_FB=0; CMD_PWM=0; CMD_DIG=0;
        POWER_OK=0; RX_VALID=0; CLK_OK=0; RUN_OK=0; HARD_OK=0; STEP_TOGGLE=0;
        expect_level(0);
        CLK_RST_N=1;
        // A permanently affirmative return proof must block the very first attempt.
        expect_level(0);
        RET_OK=0; expect_level(0);
        RET_OK=1;
    endtask
    task automatic acquired;
        reset(5);
        expect_level(1);
        STEP_TOGGLE=1; WD_KICK=1;
        expect_level(1);
        if (!FPGA_SAFE_KICK) $fatal(1,"Progress not seen");
        WD_KICK=0; tick(); WD_KICK=1; tick();
        if (FPGA_SAFE_KICK) $fatal(1,"Progress reused");
        STEP_TOGGLE=0; tick();
        if (FPGA_SAFE_KICK) $fatal(1,"Held high CPU");
        AUX_ARM=1; expect_level(1);
        WAKE_EDGE=1; LINK_OK=1; DOCK_OK=1; BIAS_OK=1; expect_level(1);
        POWER_OK=1; expect_level(1);
        ENROLLED=1; expect_level(1);
        RUN_ARM=1; expect_level(1);
        RX_VALID=1; DRIVE_OK=1; expect_level(1);
        CLK_OK=1; RUN_OK=1; HARD_OK=1; expect_level(1);
        FRONT_MADE=1; expect_level(1);
        MAIN_FB=1; expect_level(1);
        K_OUT_FB=1; expect_level(1);
        PWM_REQ=1; expect_level(1);
        CMD_PWM=1; CMD_DIG=1; S7_ACTIVE=1; expect_level(1);
    endtask
    integer i;
    initial begin
        for (i=0;i<16;i=i+1) begin
            reset(i[3:0]);
            expect_level(i==5||i==10);
        end
        reset(5); CMD_PWM=1; expect_level(0);
        reset(5); WAKE_EDGE=1; expect_level(0);
        reset(5); expect_level(1); RUN_ARM=1; expect_level(0);
        reset(5); expect_level(1); K_OUT_FB=1; expect_level(0);
        for (i=0;i<23;i=i+1) begin
            acquired();
            case(i)
                0: K2_NO=0;
                1: RET_OK=0;
                2: INPUT_LOSS=1;
                3: BR_HOT=1;
                4: S7_ACTIVE=0;
                5: WAKE_EDGE=0;
                6: LINK_OK=0;
                7: BIAS_OK=0;
                8: CLK_OK=0;
                9: RUN_OK=0;
                10: FRONT_MADE=0;
                11: MAIN_FB=0;
                12: K_OUT_FB=0;
                13: RAILS_OK=0;
                14: HARD_OK=0;
                15: DOCK_OK=0;
                16: POWER_OK=0;
                17: PWM_REQ=0;
                18: FAST_TRIP=1;
                19: EXT_OK=0;
                20: DRIVE_OK=0;
                21: RX_VALID=0;
                22: POST_VALID=0;
            endcase
            expect_level(0);
            K2_NO=1; RET_OK=1; INPUT_LOSS=0; BR_HOT=0; S7_ACTIVE=1; WAKE_EDGE=1;
            LINK_OK=1; BIAS_OK=1; CLK_OK=1; RUN_OK=1; FRONT_MADE=1; MAIN_FB=1;
            K_OUT_FB=1; RAILS_OK=1; HARD_OK=1; DOCK_OK=1; POWER_OK=1; PWM_REQ=1;
            FAST_TRIP=0; EXT_OK=1; DRIVE_OK=1; RX_VALID=1; POST_VALID=1;
            expect_level(0);
        end
        $display("C2 history passed all 16 role words, 4 bad starts and 23 held withdrawals");
        $finish;
    end
endmodule
`default_nettype wire
