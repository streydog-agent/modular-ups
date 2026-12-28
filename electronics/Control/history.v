`timescale 1ns/1ps
`default_nettype none
// Offline resource and behavior witness for U1802. No top-level image.
// STEP_TOGGLE must be generated inside U1802 by an actual completed check.
// POWER_OK, RX_VALID, CLK_OK, RUN_OK and HARD_OK are internal readbacks of
// existing output reservations. They must have no combinational dependence
// on SEQUENCE_OK or FPGA_SAFE_KICK.
module c2_history #(parameter TRIAL=0) (
    input wire XO_100M, CLK_RST_N,
    input wire K1_NC, K1_NO, K2_NC, K2_NO,
    input wire RAILS_OK, EXT_OK, RET_OK, POST_VALID, WAKE_EDGE,
    input wire BR_HOT, BR_PEAK, BR_REVERSE, FAST_TRIP, INPUT_LOSS,
    input wire WD_KICK, AUX_ARM, ENROLLED, RUN_ARM, PWM_REQ,
    input wire LINK_OK, DOCK_OK, S7_ACTIVE, BIAS_OK, DRIVE_OK,
    input wire FRONT_MADE, MAIN_FB, K_OUT_FB, CMD_PWM, CMD_DIG,
    input wire POWER_OK, RX_VALID, CLK_OK, RUN_OK, HARD_OK, STEP_TOGGLE,
    output wire SEQUENCE_OK, FPGA_SAFE_KICK
);
    // Asynchronous protections remain independent on the board. Only the
    // synchronized counterparts and internal readbacks enter this contract.
    (* ASYNC_REG="TRUE" *) reg [28:0] meta, sample;
    reg [15:0] retained;
    reg accepted, leader, halted, used, cpu_last, return_was_low;
    reg [3:0] pulse;
    wire key=sample[28:25]==4'b0101;
    wire member=sample[28:25]==4'b1010;
    wire rails=sample[24] && sample[23] && sample[22] && sample[21];
    wire wake=sample[20];
    wire alarm=|sample[19:15];
    wire cpu=sample[14], cold=sample[13], roster=sample[12], arm=sample[11], pwm=sample[10];
    wire link=sample[9], dock=sample[8], active=sample[7], bias=sample[6], drive=sample[5];
    wire front=sample[4], main=sample[3], export_made=sample[2];
    wire pa8=sample[1], stream=sample[0];
    wire [15:0] evidence={cold,wake,POWER_OK,roster,bias,arm,RX_VALID,
                         drive,CLK_OK,RUN_OK,HARD_OK,front,main,export_made,
                         key && active,key && POWER_OK && dock};
    wire lost=|(retained & ~evidence);
    wire ready=(key || member) && rails && !alarm;
    wire initial_clear=!cold && !wake && !pa8 && !stream && !pwm &&
                       !front && !main && !export_made && !arm && !roster;
    wire bad_order=(wake && !cold) || (roster && (!POWER_OK || !link)) ||
                   (key && POWER_OK && !dock) || (arm && !(wake && roster && bias)) ||
                   (front && !(HARD_OK && CLK_OK && RUN_OK)) ||
                   (main && !front) || (export_made && !main) ||
                   (pwm && !export_made) || ((pa8 || stream) && !pwm);
    wire fault=!ready || (leader!=key) || lost || bad_order;
    // An accepted role or shutdown cannot be changed by retrying a serial command.
    assign SEQUENCE_OK=(TRIAL==1) && CLK_RST_N && accepted && !halted && !fault;
    assign FPGA_SAFE_KICK=SEQUENCE_OK && (|pulse);
    always @(posedge XO_100M or negedge CLK_RST_N)
        if (!CLK_RST_N) begin
            meta<=0; sample<=0; retained<=0; accepted<=0; halted<=0;
            leader<=0; used<=0; cpu_last<=0; pulse<=0; return_was_low<=0;
        end else begin
            meta<={K1_NC,K1_NO,K2_NC,K2_NO,
                   RAILS_OK,EXT_OK,RET_OK,POST_VALID,WAKE_EDGE,
                   BR_HOT,BR_PEAK,BR_REVERSE,FAST_TRIP,INPUT_LOSS,
                   WD_KICK,AUX_ARM,ENROLLED,RUN_ARM,PWM_REQ,
                   LINK_OK,DOCK_OK,S7_ACTIVE,BIAS_OK,DRIVE_OK,
                   FRONT_MADE,MAIN_FB,K_OUT_FB,CMD_PWM,CMD_DIG};
            sample<=meta;
            cpu_last<=cpu;
            pulse<={pulse[2:0],1'b0};
            if (!accepted) begin
                used<=STEP_TOGGLE;
                // Count a low only after supply and post validity. POR zeros cannot prime P2.
                if (sample[24] && sample[21] && !sample[22]) return_was_low<=1;
                if (return_was_low && ready && initial_clear && !bad_order) begin
                    accepted<=1;
                    leader<=key;
                end
            end else begin
                retained<=retained | evidence;
                if (fault) halted<=1;
                if (SEQUENCE_OK && cpu && !cpu_last && used!=STEP_TOGGLE) begin
                    used<=STEP_TOGGLE;
                    pulse<=4'b0001;
                end
            end
        end
endmodule
`default_nettype wire
