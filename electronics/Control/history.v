`timescale 1ns/1ps
`default_nettype none
// Integrated dry U1802 model. The default build is inert. Timing intervals,
// monitor thresholds and the 3-position profile below are bench hypotheses.
module c2_history #(
    parameter integer TRIAL=0, START_TICKS=2_093_000_000,
    parameter integer LOCK_TICKS=4_948_000, TRANSFER_TICKS=300_000_000,
    parameter integer PROGRESS_TICKS=25_000_000, PILOT_DWELL_BIT=22,
    parameter integer TEST_UNIT=18, FB_TICKS=253, TX_WAIT=50000, SLOW_BITS=12, SUPERVISOR_BIT=22
)(
    input wire XO_100M, CLK_RST_N, CLK_RX, CLK_FB, OUTPUT_DISABLE,
    input wire K1_NC, K1_NO, K2_NC, K2_NO,
    input wire RAILS_OK, PORT_LOCKED, CLIP_OK, N_WINDOW_OK, CHECK_SEAT,
    input wire FAULT_N, EXT_OK, AUX_HOLD, LEG_VALID, STOP_N, UVLO_D,
    input wire WD_KICK, AUX_ARM, ENROLLED, CLOCK_ARM, PWM_REQ,
    input wire INTERLOCK_OK, CMD_FRESH, BIAS_OK, DRIVE_OK,
    input wire LV_MATCH, MAIN_VERIFIED, OUT_VERIFIED, CMD_PWM, CMD_DIG,
    input wire OUT_MATCH, PILOT_OK, MEMBER_OK, TEST_REQ, BR_CLEAR,
    input wire SLOT1, SLOT0, ADC_PROGRESS, RECOVERED, EN_PWM,
    input wire CS_N_P, SCLK_P, DIN_P,
    output wire PRE_CMD, MAIN_CMD, JOIN_CMD, K_OUT_CMD,
    output wire KEY_HW, TEST_FIRE, SYNC_GATE, UVLO_CMD,
    output wire PWM_GATE, PWM_AND, CLK_DE, CLK_D, STATUS_P,
    output wire LIVE, LOAD_REQUEST, FPGA_SAFE_KICK
);
    // The physical enable acts on U711 directly. The arm latch below
    // also clears asynchronously. Sample other proofs before use. Raw
    // PA8, EN_PWM and UVLO_D are used only on the final waveform masks.
    (* ASYNC_REG="TRUE" *) reg [41:0] meta, sample;
    wire disabled,clear,adc,restored,en,cs,sclk,mosi,request,out_match,pilot,follower;
    wire rails,locked,clip_p,clip_n,seat,thermal,external_ok,hold12,leg,stop_n;
    wire cpu,cold,roster,arm,pwm,interlock,fresh,bias,drive;
    wire match_in,main,out_made,pa8,stream;
    wire [1:0] slot;
    wire [3:0] contacts;
    assign {disabled,clear,slot,adc,restored,en,cs,sclk,mosi,
            request,out_match,pilot,follower,contacts,
            rails,locked,clip_p,clip_n,seat,thermal,external_ok,hold12,leg,stop_n,
            cpu,cold,roster,arm,pwm,interlock,fresh,bias,drive,
            match_in,main,out_made,pa8,stream}=sample;
    always @(posedge XO_100M or negedge CLK_RST_N)
        if(!CLK_RST_N) begin meta<=0; sample<=0; end
        else begin
            meta<={OUTPUT_DISABLE,BR_CLEAR,SLOT1,SLOT0,ADC_PROGRESS,RECOVERED,EN_PWM,
                   CS_N_P,SCLK_P,DIN_P,TEST_REQ,OUT_MATCH,PILOT_OK,MEMBER_OK,
                   K1_NC,K1_NO,K2_NC,K2_NO,RAILS_OK,PORT_LOCKED,CLIP_OK,N_WINDOW_OK,
                   CHECK_SEAT,FAULT_N,EXT_OK,AUX_HOLD,LEG_VALID,STOP_N,
                   WD_KICK,AUX_ARM,ENROLLED,CLOCK_ARM,PWM_REQ,
                   INTERLOCK_OK,CMD_FRESH,BIAS_OK,DRIVE_OK,
                   LV_MATCH,MAIN_VERIFIED,OUT_VERIFIED,CMD_PWM,CMD_DIG};
            sample<=meta;
        end

    reg accepted,leader,pilot_saved,halted,clear_low,old_cpu,old_clear,old_cold,armed;
    wire SEQUENCE_OK,CMD_OK;
    reg [1:0] position;
    reg [13:0] retained;
    reg [3:0] kick;
    // A single enable for coarse timers. The first interval in each stage
    // can be shorter by one prescaler cycle. SPI expiry stays on XO_100M.
    reg [SLOW_BITS-1:0] divider;
    wire slow=&divider;
    always @(posedge XO_100M or negedge CLK_RST_N)
        if(!CLK_RST_N) divider<=0;
        else divider<=divider+1'b1;
    localparam START_LIMIT=START_TICKS >> SLOW_BITS;
    localparam LOCK_LIMIT=LOCK_TICKS >> SLOW_BITS;
    localparam STAGE_LIMIT=TRANSFER_TICKS >> SLOW_BITS;
    localparam STALL_LIMIT=PROGRESS_TICKS >> SLOW_BITS;
    reg [30-SLOW_BITS:0] start_age;
    reg [22-SLOW_BITS:0] lock_age;
    wire key=contacts==4'b0101, member=contacts==4'b1010;
    wire healthy=rails && locked && clip_p && clip_n && seat && thermal &&
                 external_ok && hold12 && leg && stop_n;
    // U1880 holds the latch cleared during reset, configuration, direct
    // veto or missing progress. A restored enable is never a new arm edge.
    wire arm_edge=cold && !old_cold && clear && !disabled;
    always @(posedge XO_100M or posedge OUTPUT_DISABLE)
        if(OUTPUT_DISABLE) armed<=0;
        else if(SEQUENCE_OK && healthy && arm_edge) armed<=1;
    wire live=SEQUENCE_OK && healthy && armed && cold && !disabled;
    assign LIVE=live;
    wire identity=(key || member) && (pilot ^ follower);
    wire changed=leader!=key || pilot_saved!=pilot || (retained[11] && (position!=slot));
    wire idle=!cold && !live && !arm && !roster && !pwm && !pa8 && !en &&
              !main && !out_made && !match_in && !out_match && !stream &&
              !request && !restored && !fresh && cs && !sclk;
    wire session=live && roster && (!key || interlock);

    // The keyed reference owns the only DE request. Every node, including
    // the key, must see the returning clock on the RX pair.
    wire rx_valid,rx_fault,driver,tx;
    reference #(.TRIAL(TRIAL),.DC_TICKS(TX_WAIT)) source (
        XO_100M,CLK_RST_N,healthy && accepted && !halted,session,arm,
        CLK_RX,contacts,driver,tx,rx_valid,rx_fault);
    assign KEY_HW=live && key && leader;
    assign CLK_DE=KEY_HW && driver;
    assign CLK_D=CLK_DE && tx;
    // U7803 holds NFAULT_D low while its reset delay elapses. Keep UVLO
    // inactive even if the link locks first. DRIVE_OK is a *later* proof.
    wire bias_settled;
    c2_settle #(.BITS(SUPERVISOR_BIT-SLOW_BITS)) settle (
        XO_100M,CLK_RST_N,live && bias,slow,bias_settled);
    assign UVLO_CMD=SEQUENCE_OK && session && bias && rx_valid && arm && bias_settled;

    // All modules run one image. Offset a validated input edge by 0, 333
    // or 667 ticks before the single station timing core. A missing edge
    // cannot free-run the delay. Other roster sizes have no released profile.
    (* ASYNC_REG="TRUE" *) reg [2:0] rx;
    reg [9:0] delay_count;
    reg [8:0] high_left;
    wire [9:0] offset=position==1 ? 0 : position==2 ? 333 : 667;
    always @(posedge XO_100M or negedge CLK_RST_N)
        if(!CLK_RST_N) begin rx<=0; delay_count<=0; high_left<=0; end
        else begin
            rx<={rx[1:0],CLK_RX};
            if(!UVLO_CMD) begin delay_count<=0; high_left<=0; end
            else begin
                if(rx[1] && !rx[2]) delay_count<=offset+1'b1;
                else if(|delay_count) delay_count<=delay_count-1'b1;
                if(delay_count==1) high_left<=400;
                else if(|high_left) high_left<=high_left-1'b1;
            end
        end
    wire aligned,sync;
    station_timing #(.COUNT(3),.POS(1),.FB(FB_TICKS),.PROFILE(TRIAL)) phase (
        XO_100M,|high_left,CLK_FB,UVLO_CMD,CLK_RST_N,sync,aligned);
    assign SYNC_GATE=UVLO_CMD && UVLO_D && sync;
    wire allowed=arm && session && rx_valid && aligned && bias && drive;

    // SPI1, MSB first. PB0 is active low. A PA10 rise marks one new grant.
    // A 16-bit status-only read cannot refresh the lease. A grant exchanges
    // 40 data bits followed by the inverse and returns the same snapshot.
    reg last_cs,last_sclk,last_fresh,grant,fresh_token,invalid,advanced;
    reg [6:0] bits;
    reg [39:0] shift;
    reg [15:0] report;
    reg [17:0] left;
    reg testing,load,release_seen;
    reg was_firing,finished,seen_req,main_ready;
    reg [28-SLOW_BITS:0] transfer_age;
    reg [24-SLOW_BITS:0] stagnant;
    reg progressed,adc_last,join_last,pre_last,main_issued,out_issued;
    reg [13:0] width,period;
    reg [3:0] mismatch;
    reg previous_pa8,first_edge,clean_pulse,pwm_active;
    wire firing=testing && load;
    wire command=(|left) && allowed && !invalid;
    wire local_ready=main && (pilot ? out_made : !out_match);
    wire picked_up=main && out_made && !testing && !request;
    wire exported=picked_up && clean_pulse && pwm && en;
    wire [15:0] status={accepted,leader,pilot_saved,live,rx_valid,aligned,
                        allowed,command,testing,seen_req,finished,main,out_made,
                        clean_pulse,LOAD_REQUEST,halted};
    assign STATUS_P=(TRIAL==1) && !cs && report[15];
    always @(posedge XO_100M or negedge CLK_RST_N)
        if(!CLK_RST_N) begin
            last_cs<=1; last_sclk<=0; last_fresh<=0; fresh_token<=0; grant<=0;
            report<=0; bits<=0; shift<={40{1'b1}}; release_seen<=0;
            invalid<=0; load<=0; testing<=0; advanced<=0; left<=0;
        end else begin
            last_cs<=cs; last_sclk<=sclk; last_fresh<=fresh;
            if(|left) left<=left-1'b1;
            if(!accepted) begin bits<=0; fresh_token<=0; end
            else if(left==1) invalid<=1; // expiry wins over a simultaneous word
            else begin
                if(fresh && !last_fresh && cs) fresh_token<=1;
                if(!fresh) fresh_token<=0;
                if(!cs && last_cs) begin
                    grant<=fresh;
                    release_seen<=finished && restored;
                    fresh_token<=0;
                    report<=status;
                    advanced<=0;
                    bits<=0;
                    if(sclk || (fresh && (!fresh_token || !allowed))) invalid<=1;
                end else if(!cs) begin
                    if(grant!=fresh || (grant && !allowed)) invalid<=1;
                    if(!restored) release_seen<=0;
                    if(!sclk && last_sclk) report<={report[14:0],1'b0};
                    if(sclk && !last_sclk) begin
                        if(bits>=80) invalid<=1;
                        if(grant) begin
                            if(bits>=40 && mosi==shift[39]) invalid<=1;
                            // Compare against the previous inverse serially.
                            // A +1 has exactly one carry pivot and no wrap.
                            if(bits>=8 && bits<40) begin
                                if(advanced) begin
                                    if(shift[39] || mosi) invalid<=1;
                                end else if(shift[39]==mosi) begin
                                    if(mosi) advanced<=1;
                                    else invalid<=1;
                                end
                            end
                            shift<={shift[38:0],mosi};
                        end
                        bits<=bits+1'b1;
                    end
                end else if(!last_cs) begin
                    if(sclk || fresh!=grant) invalid<=1;
                    if(!grant) begin
                        if(bits!=16) invalid<=1;
                    end else if(!allowed || bits!=80 || invalid ||
                        (~shift[39:34])!=6'h34 || !advanced ||
                        (shift[33] ? ((command && !testing) ||
                            (shift[32] ? firing : !(testing && main_ready && local_ready)))
                         : ((testing && (!release_seen || !restored || !shift[32])) ||
                            (!shift[32] && !(key && exported))))) invalid<=1;
                    else begin
                        left<=18'd160000;
                        testing<=shift[33];
                        load<=!shift[32];
                    end
                end
            end
        end

    // The two precharge stages use separate elapsed windows. A PB10 edge
    // counts only inside a requested stage. Timer expiry always withdraws.
    wire pilot_elapsed=|(transfer_age >> (PILOT_DWELL_BIT-SLOW_BITS));
    // One stage at a time. Test preparation may use PRE but the pulse
    // itself, a live PWM path or a nonzero PA8 return excludes both.
    wire quiet=command && !(firing || request || pwm || pwm_active || pa8 || stream || en);
    wire pre=quiet && !main && (follower || (out_match && pilot_elapsed));
    wire joining=quiet && follower && main && main_ready && !testing && !out_made;
    wire [6:0] age=transfer_age[TEST_UNIT-SLOW_BITS+:7];
    // One bounded D1 interval. Ordinal renewals do not reset transfer_age.
    // Require the gate return to rise and fall. An interrupted attempt
    // cannot resume, even if PA10 or the requested test level stays high.
    localparam integer PULSE_UNITS=38;
    wire window=firing && was_firing && !finished && age<PULSE_UNITS;
    wire pulse_bad=was_firing && ((!seen_req && (|age)) ||
                    (seen_req && !request && age<PULSE_UNITS) ||
                    (!finished && age>=42) || age[6]);
    wire stage_bad=(!firing && !was_firing && transfer_age>=STAGE_LIMIT) ||
                   stagnant>=STALL_LIMIT;
    always @(posedge XO_100M or negedge CLK_RST_N)
        if(!CLK_RST_N) begin
            was_firing<=0; finished<=0; seen_req<=0; main_ready<=0;
            main_issued<=0; out_issued<=0;
            progressed<=0; adc_last<=0; join_last<=0; pre_last<=0;
            transfer_age<=0; stagnant<=0;
        end else begin
            main_issued<=MAIN_CMD; out_issued<=K_OUT_CMD;
            main_ready<=main;
            was_firing<=firing;
            pre_last<=pre; join_last<=joining; adc_last<=adc;
            if(request) seen_req<=1;
            if(seen_req && !request) finished<=1;
            if(!(pre || joining) || (joining && !join_last) || (pre && !pre_last)) begin
                progressed<=0; stagnant<=0;
            end else if(adc_last!=adc) begin
                progressed<=1; stagnant<=0;
            end else if(slow && !stage_bad) stagnant<=stagnant+1'b1;
            if(!command || firing!=was_firing || (joining && !join_last) ||
                (!firing && ((pilot && !out_match) || (main && out_made) ||
                (testing && main)))) transfer_age<=0;
            else if(slow && !stage_bad) transfer_age<=transfer_age+1'b1;
        end

    // Check stale PA8 and compare the hard-gated return. The command is a
    // 20 kHz stream. All count windows here are timing-study inputs only.
    wire pulse_rise=pa8 && !previous_pa8;
    wire pwm_bad=(!pwm && (pa8 || stream || en)) ||
        (pwm && (!picked_up || !command)) ||
        ((pa8 || stream) && (!pwm_active || !en)) ||
        (pwm_active && (!pwm || mismatch==15 || period>=10000 || width>=4998)) ||
        (pulse_rise && first_edge && (period<4994 || period>5004)) ||
        (!pa8 && previous_pa8 && width<2);
    always @(posedge XO_100M or negedge CLK_RST_N)
        if(!CLK_RST_N) begin
            pwm_active<=0; width<=0; period<=0; previous_pa8<=0;
            mismatch<=0; first_edge<=0; clean_pulse<=0;
        end else begin
            previous_pa8<=pa8;
            if(pwm && picked_up && command && !pa8) pwm_active<=1;
            if(pwm_active) begin
                mismatch<=pa8!=stream ? mismatch+1'b1 : 0;
                width<=pa8 ? width+1'b1 : 0;
                period<=pulse_rise ? 0 : period+1'b1;
                if(pulse_rise) first_edge<=1;
                if(previous_pa8 && !pa8 && mismatch==0) clean_pulse<=1;
            end
        end

    // Cold role, roster, timing, grant and transfers cannot roll back.
    wire [13:0] evidence={cold,live,roster,bias,arm,rx_valid,drive,aligned,
                          command,match_in,main,out_made,out_match,allowed};
    wire bad_order=(cold && !armed && !arm_edge) || (armed && !live) ||
                   (roster && (!live || slot==0 ||
                      (key && !interlock))) || (arm && !(live && roster && bias)) ||
                   (testing && (pwm || (follower && out_match))) ||
                   (request && (!firing || finished)) || (restored && !finished) ||
                   ((match_in || out_match) && !command) ||
                   (main && (!match_in || !main_issued)) ||
                   (out_made && (!out_match || !out_issued)) ||
                   (pilot && ((match_in && !out_made) || (out_made && !main && !progressed))) ||
                   (follower && out_match && !(main && main_ready)) ||
                   (match_in && !main && !progressed) ||
                   (follower && out_match && !out_made && !progressed);
    wire timeout=(!command && start_age>=START_LIMIT) ||
                 (arm && !allowed && lock_age>=LOCK_LIMIT) || stage_bad || pulse_bad;
    wire fault=invalid || !identity || !healthy || changed || rx_fault ||
               |(retained & ~evidence) || bad_order || pwm_bad || timeout;
    assign SEQUENCE_OK=(TRIAL==1) && CLK_RST_N && accepted && !halted;
    assign CMD_OK=SEQUENCE_OK && command && !fault;
    assign TEST_FIRE=CMD_OK && window && local_ready;
    assign PRE_CMD=SEQUENCE_OK && pre && !fault;
    assign MAIN_CMD=CMD_OK && match_in && (progressed || main_issued) && (follower || out_made);
    assign JOIN_CMD=SEQUENCE_OK && joining && !fault;
    assign K_OUT_CMD=CMD_OK && out_match && (pilot || (!testing && main && main_ready && (progressed || out_issued)));
    assign LOAD_REQUEST=CMD_OK && !testing && leader && interlock && exported && load;
    assign FPGA_SAFE_KICK=SEQUENCE_OK && (|kick);
    wire run_granted=CMD_OK && picked_up;
    assign PWM_GATE=run_granted && pwm_active && pwm;
    assign PWM_AND=PWM_GATE && EN_PWM && CMD_PWM;
    always @(posedge XO_100M or negedge CLK_RST_N)
        if(!CLK_RST_N) begin
            retained<=0; accepted<=0; halted<=0; clear_low<=0; old_clear<=0; old_cold<=0;
            pilot_saved<=0; leader<=0; old_cpu<=0; kick<=0; start_age<=0;
            lock_age<=0; position<=0;
        end else begin
            old_cpu<=cpu; old_clear<=clear; old_cold<=cold; kick<={kick[2:0],1'b0};
            if(!accepted) begin
                if(healthy && identity && !clear && idle) clear_low<=1;
                if(clear_low && !old_clear && clear && healthy && identity && idle) begin
                    accepted<=1; leader<=key; pilot_saved<=pilot;
                end
            end else begin
                if(slow && !command && start_age<START_LIMIT) start_age<=start_age+1'b1;
                if(slow && arm && !allowed && lock_age<LOCK_LIMIT) lock_age<=lock_age+1'b1;
                if(roster && !retained[11]) position<=slot;
                retained<=retained | evidence;
                if(fault) halted<=1;
                if(cpu && !old_cpu && !fault && !halted) kick<=4'b0001;
            end
        end
endmodule

// Pre-UVLO supervisor dwell on a coarse clock enable, no generated clock.
module c2_settle #(parameter integer BITS=10) (
    input wire clk, reset_n, powered, tick,
    output wire settled
);
    reg [BITS:0] age;
    always @(posedge clk or negedge reset_n)
        if(!reset_n) age<=0;
        else if(!powered) age<=0;
        else if(tick && !age[BITS]) age<=age+1'b1;
    assign settled=powered && age[BITS];
endmodule
`default_nettype wire
