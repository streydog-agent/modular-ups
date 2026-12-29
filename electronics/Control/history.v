`timescale 1ns/1ps
`default_nettype none
// Offline resource and behavior witness for U1802. No top-level image.
// STEP_TOGGLE must be generated inside U1802 by an actual completed check.
// POWER_OK, RX_VALID, CLK_OK and HARD_OK are internal readbacks of
// existing output reservations. They must have no combinational dependence
// on SEQUENCE_OK or FPGA_SAFE_KICK.
module c2_history #(parameter TRIAL=0, parameter integer TRANSFER_TICKS=100_000_000, parameter integer PILOT_DWELL_BIT=22, parameter integer TEST_UNIT=18) (
    input wire XO_100M, CLK_RST_N,
    input wire K1_NC, K1_NO, K2_NC, K2_NO,
    input wire RAILS_OK, EXT_OK, RET_OK, AUX_HOLD, LIVE,
    input wire MAIN_PEAK, BR_PEAK, BR_REVERSE, FAST_TRIP, INPUT_LOSS,
    input wire WD_KICK, AUX_ARM, ENROLLED, CLOCK_ARM, PWM_REQ,
    input wire LINK_OK, INTERLOCK_OK, CMD_FRESH, BIAS_OK, DRIVE_OK,
    input wire LV_MATCH, MAIN_VERIFIED, OUT_VERIFIED, CMD_PWM, CMD_DIG,
    input wire OUT_MATCH, PILOT_OK, MEMBER_OK,
    input wire TEST_REQ,
    input wire CS_N_P, SCLK_P, DIN_P,
    input wire POWER_OK, RX_VALID, CLK_OK, HARD_OK, STEP_TOGGLE,
    output wire PRE_CMD, MAIN_CMD, JOIN_CMD, K_OUT_CMD,
    output wire TEST_MODE, TEST_FIRE,
    output wire CMD_OK, LOAD_REQUEST, SEQUENCE_OK, FPGA_SAFE_KICK
);
    // Asynchronous protections remain independent on the board. Only the
    // synchronized counterparts and internal readbacks enter this contract.
    (* ASYNC_REG="TRUE" *) reg [32:0] meta, sample;
    // PA10 frames an SPI1 station write ONLY with the jaw deselected.
    // Sample mode 0 signals at XO_100M. Timing constraints remain a C5 task.
    (* ASYNC_REG="TRUE" *) reg [2:0] serial_meta, serial;
    reg [15:0] retained;
    reg pilot_at_reset, main_was_ready, pilot_elapsed;
    reg [26:0] transfer_age;
    wire pilot=sample[30], follower=sample[29], out_match=sample[31];
    reg framed, last_clock, invalid, load, testing;
    reg seen_req, finished, was_firing, complete_before_word;
    wire request=sample[32];
    wire firing=testing && load;
    reg [6:0] bits;
    reg [39:0] shift;
    reg advanced;
    reg [17:0] left;
    // B5 scale retained only as an offline stimulus, not an extinction bound.
    localparam [17:0] LEASE=18'd160000;
    reg accepted, leader, halted, used, cpu_last, return_was_low;
    reg [3:0] pulse;
    wire key=sample[28:25]==4'b0101;
    wire member=sample[28:25]==4'b1010;
    wire rails=sample[24] && sample[23] && sample[22] && sample[21];
    wire wake=sample[20];
    wire alarm=|sample[19:15];
    wire cpu=sample[14], cold=sample[13], roster=sample[12], arm=sample[11], pwm=sample[10];
    wire link=sample[9], interlock=sample[8], frame=sample[7], bias=sample[6], drive=sample[5];
    wire lv_match=sample[4], main=sample[3], export_made=sample[2];
    wire pa8=sample[1], stream=sample[0];
    wire jaw_idle=serial[2], sclk=serial[1], data_in=serial[0];
    wire allowed=roster && arm && wake && link && bias && drive &&
                 POWER_OK && RX_VALID && CLK_OK && (!key || interlock);
    wire command=(|left) && allowed && !invalid;
    wire [15:0] evidence={cold,wake,POWER_OK,roster,bias,arm,RX_VALID,
                         drive,CLK_OK,command,HARD_OK,lv_match,main,export_made,out_match,
                         key && POWER_OK && interlock};
    wire lost=|(retained & ~evidence);
    wire ready=(key || member) && rails && !alarm && (pilot ^ follower);
    wire initial_clear=!request && !cold && !wake && !pa8 && !stream && !pwm &&
                       !out_match && !lv_match && !main && !export_made && !arm && !roster && !frame &&
                       (!key || !interlock); // key cannot already see a live loop in the dark
    // One enrollment path per cold stroke. The first D2 (load still
    // inhibited) may release normal operation only after measured recovery.
    wire bad_order=(testing && (pwm || (follower && out_match))) ||
                   (request && (!firing || finished)) ||
                   (wake && !cold) || (roster && (!POWER_OK || !link)) ||
                   (key && POWER_OK && !interlock) || (arm && !(wake && roster && bias)) ||
                   ((lv_match || out_match) && !(HARD_OK && CLK_OK && command)) ||
                   (main && !lv_match) || (export_made && !out_match) ||
                   (pilot && (lv_match || export_made) && !pilot_elapsed) ||
                   (pilot && lv_match && !export_made) ||
                   (follower && out_match && !main_was_ready) ||
                   (pwm && !(export_made && main)) || ((pa8 || stream) && !pwm);
    // Counterexample budget only. Derive a real deadline from resistor energy,
    // ADC uncertainty, overlap and contact bounce before any target build.
    // Study windows only. With TEST_UNIT=18, one bin is 2.62144 ms.
    // Require a high witness in the first bin, between 36 and 42 bins
    // before its falling edge and a D2 recovery verdict within 64 bins.
    wire [6:0] age=transfer_age[TEST_UNIT+:7];
    wire bad_duration=was_firing && ((!seen_req && (|age)) ||
                       (seen_req && !request && age<36) ||
                       (!finished && age>=42) || age[6]);
    wire timeout=bad_duration || (!firing && !was_firing && transfer_age>=TRANSFER_TICKS);
    wire fault=invalid || !ready || (leader!=key) || lost || bad_order ||
               (pilot!=pilot_at_reset) || timeout;
    always @(posedge XO_100M or negedge CLK_RST_N)
        if (!CLK_RST_N) begin
            was_firing<=0; finished<=0; seen_req<=0;
            pilot_elapsed<=0; main_was_ready<=0;
            transfer_age<=0;
        end else begin
            main_was_ready<=main;
            was_firing<=firing;
            if (request) seen_req<=1;
            if (seen_req && !request) finished<=1;
            // At true zero a closed contact cannot be inferred until the
            // resistor charges the bus. Wait on the pilot request, allow PRE,
            // then seek a correlated rise before MAIN. No dwell credit in hardware.
            if (pilot && transfer_age[PILOT_DWELL_BIT]) pilot_elapsed<=1;
            if (!command || firing!=was_firing ||
                (!firing && ((pilot && !out_match) || (main && export_made)))) transfer_age<=0;
            else if (!timeout) transfer_age<=transfer_age+1'b1;
        end
    // An accepted role or shutdown cannot be changed by retrying a serial command.
    assign SEQUENCE_OK=(TRIAL==1) && CLK_RST_N && accepted && !halted && !fault;
    assign CMD_OK=SEQUENCE_OK && command;
    wire proceed=CMD_OK && HARD_OK;
    // Pilot closes at verified dead bus before input precharge. A follower
    // drops PRE and waits one cycle before opening the live join window.
    assign TEST_MODE=TRIAL && testing;
    assign TEST_FIRE=proceed && firing;
    assign PRE_CMD=proceed && (follower || (out_match && pilot_elapsed)) && !main;
    assign MAIN_CMD=proceed && lv_match && (follower || export_made);
    assign JOIN_CMD=proceed && !testing && follower && main && main_was_ready && !export_made;
    assign K_OUT_CMD=proceed && out_match && (pilot || (!testing && main && main_was_ready));
    assign LOAD_REQUEST=proceed && !testing && leader && interlock && main && export_made && load;
    assign FPGA_SAFE_KICK=SEQUENCE_OK && (|pulse);
    // The MCU is responsible for session, roster, freshness and vote checks
    // on CAN. One 40-bit grant plus its bitwise inverse, MSB first. Compare
    // the second half serially as the first shifts out. Never accept a retry,
    // a wrapped counter, a high level or an edge without the complete word.
    always @(posedge XO_100M or negedge CLK_RST_N)
        if (!CLK_RST_N) begin
            serial_meta<=0; serial<=0;
            framed<=0; last_clock<=0; bits<=0; shift<={40{1'b1}};
            complete_before_word<=0; invalid<=0; load<=0; testing<=0; advanced<=0; left<=0;
        end else begin
            serial_meta<={CS_N_P,SCLK_P,DIN_P};
            serial<=serial_meta;
            last_clock<=sclk;
            framed<=frame;
            if (left!=0) left<=left-1'b1;
            if (!accepted) begin
                bits<=0;
            end else if (left==1) begin
                // Expiry dominates a simultaneous completion and cannot rearm.
                invalid<=1;
            end else if (frame) begin
                if (!framed) complete_before_word<=finished;
                if (!allowed || !jaw_idle || (!framed && sclk)) invalid<=1;
                if (sclk && !last_clock) begin
                    if (bits>=80 || (bits>=40 && data_in==shift[39])) invalid<=1;
                    // During the first half, shift emits the prior inverse
                    // MSB first. A +1 has a common prefix, one 0->1 and a
                    // suffix of 1->0. The mandatory carry pivot rejects wrap
                    // and duplicate epochs. The initial prior epoch is zero.
                    if (bits>=8 && bits<40) begin
                        if (advanced) begin
                            if (shift[39] || data_in) invalid<=1;
                        end else if (shift[39]==data_in) begin
                            if (data_in) advanced<=1;
                            else invalid<=1;
                        end
                    end
                    shift<={shift[38:0],data_in};
                    bits<=bits+1'b1;
                end
            end else if (framed) begin
                // After the second half, shift holds the complemented word.
                if (!allowed || !jaw_idle || sclk || bits!=80 || invalid ||
                    (~shift[39:34])!=6'h34 || !advanced ||
                    // shift holds the complemented D0/D1/D2/D3 byte.
                    (shift[33] ? ((command && !testing) ||
                        (shift[32] ? firing : !(testing && main_was_ready && main && HARD_OK)))
                      : ((testing && (!complete_before_word || !shift[32])) ||
                         (key && !shift[32] && !(main && export_made && HARD_OK))))) begin
                    invalid<=1;
                end else begin
                    advanced<=0;
                    left<=LEASE;
                    testing<=shift[33];
                    load<=!shift[32];
                end
                bits<=0;
            end
        end

    always @(posedge XO_100M or negedge CLK_RST_N)
        if (!CLK_RST_N) begin
            meta<=0; sample<=0; retained<=0; accepted<=0; halted<=0;
            pilot_at_reset<=0; leader<=0; used<=0; cpu_last<=0; pulse<=0; return_was_low<=0;
        end else begin
            meta<={TEST_REQ,OUT_MATCH,PILOT_OK,MEMBER_OK,K1_NC,K1_NO,K2_NC,K2_NO,
                   RAILS_OK,EXT_OK,RET_OK,AUX_HOLD,LIVE,
                   MAIN_PEAK,BR_PEAK,BR_REVERSE,FAST_TRIP,INPUT_LOSS,
                   WD_KICK,AUX_ARM,ENROLLED,CLOCK_ARM,PWM_REQ,
                   LINK_OK,INTERLOCK_OK,CMD_FRESH,BIAS_OK,DRIVE_OK,
                   LV_MATCH,MAIN_VERIFIED,OUT_VERIFIED,CMD_PWM,CMD_DIG};
            sample<=meta;
            cpu_last<=cpu;
            pulse<={pulse[2:0],1'b0};
            if (!accepted) begin
                used<=STEP_TOGGLE;
                // Count a low only after rails and hold. POR zeros cannot prime P2.
                if (sample[24] && sample[21] && !sample[22]) return_was_low<=1;
                if (return_was_low && ready && initial_clear && !bad_order) begin
                    accepted<=1;
                    leader<=key; pilot_at_reset<=pilot;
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
