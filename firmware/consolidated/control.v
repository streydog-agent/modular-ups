`timescale 1ns/1ps
`default_nettype none
// U1802, offline only. Asynchronously block a grant, synchronize release.
// Initialize history HIGH so a line already high cannot create an arm event.
module ctrl_edge(input wire xo, clear_n, level, output wire pulse);
    (* ASYNC_REG="TRUE" *) reg [2:0] history;
    always @(posedge xo or negedge clear_n)
        if (!clear_n) history <= 3'b111;
        else history <= {history[1:0],level};
    assign pulse = history[1] && !history[2];
endmodule

module ctrl_timeout #(parameter integer TICKS=300000)
    (input wire xo, clear_n, kick, output wire alive);
    wire pulse;
    ctrl_edge capture(xo,clear_n,kick,pulse);
    reg [$clog2(TICKS+1)-1:0] left;
    reg valid;
    always @(posedge xo or negedge clear_n)
        if (!clear_n) begin left<=0; valid<=0; end
        else if (pulse) begin left<=TICKS; valid<=1; end
        else if (valid) begin
            left<=left-1'b1;
            if (left==1) valid<=0;
        end
    assign alive=valid;
endmodule

// PROFILE=1 is ONLY for dry simulations and sizing. No image is produced.
// CLK_RX and CLK_FB use the existing phase and capture implementation.
// CLK agreement alone cannot establish winding current or leg health.
module control #(
    parameter integer COUNT=0, POS=0, FB=0, PROFILE=0,
    parameter integer CPU_TICKS=300000, CMD_TICKS=182000,
    parameter integer MAX_HIGH=0, MIN_PERIOD=0, ACQUIRE_TICKS=0
)(
    input wire XO_100M, CLK_RX, CLK_FB, CLK_RST_N, CK_WD_OK, DRIVE_OK,
    input wire FAST_TRIP, EXT_OK, RET_OK, INPUT_LOSS, BR_CLEAR, PWM_REQ,
    input wire ENROLLED, RAILS_OK, WD_KICK, CMD_FRESH, BIAS_OK,
    input wire AUX_ARM, RUN_ARM, BR_HOT, BR_PEAK, BR_REVERSE, TAP_OK, TAP_PARK, CMD_DIG,
    output wire CLK_TX_S, UVLO_D, PWM_GATE, BRANCH_TRIP, HARD_OK, RUN_OK,
    output wire CK_PHASE_OK, CLK_OK, CLK_HELD, CK_LOST, POWER_OK, BR_LATCH
);
    localparam DRY = PROFILE==1 && (COUNT==1 || COUNT==3) &&
                      POS>=1 && POS<=COUNT && FB>=251 && FB<=262 &&
                      MAX_HIGH>0 && MAX_HIGH<MIN_PERIOD && MIN_PERIOD<=1000 &&
                      ACQUIRE_TICKS>0;
    wire bad_current = FAST_TRIP || BR_HOT || BR_PEAK || BR_REVERSE;
    assign POWER_OK = CLK_RST_N && RAILS_OK && RET_OK;
    wire stable_n = POWER_OK && !INPUT_LOSS && !bad_current;
    wire accepted_clear;
    ctrl_edge clear_edge(XO_100M,stable_n,BR_CLEAR,accepted_clear);

    wire cpu_live, command_live;
    // Require new pulses after the local reset button has been released.
    wire timer_reset_n = stable_n && !BR_CLEAR;
    ctrl_timeout #(CPU_TICKS) cpu(XO_100M,timer_reset_n,WD_KICK,cpu_live);
    ctrl_timeout #(CMD_TICKS) cmd(XO_100M,timer_reset_n,CMD_FRESH,command_live);
    assign HARD_OK = DRY && stable_n && EXT_OK && TAP_OK && TAP_PARK &&
                     BIAS_OK && cpu_live && command_live;
    // Sample the digital command at the Control launch. A high level during
    // disarm, a too-wide high or too-short period latches off. This does not
    // see the remote end of an open cable or a short beyond the series part.
    (* ASYNC_REG="TRUE" *) reg [2:0] samples;
    reg [9:0] high_count, period;
    wire rise = samples[1] && !samples[2];
    wire bad_width = samples[1] && (high_count>=MAX_HIGH || !PWM_GATE);
    wire bad_period = rise && period<MIN_PERIOD-1;
    always @(posedge XO_100M or negedge stable_n)
        if (!stable_n) begin
            samples<=0; high_count<=0; period<=1023;
        end else begin
            samples<={samples[1:0],CMD_DIG};
            if (!samples[1]) high_count<=0;
            else if (high_count<1023) high_count<=high_count+1'b1;
            if (rise) period<=0;
            else if (period<1023) period<=period+1'b1;
        end
    wire retired,lock_lost,acquisition_failed;
    reg latched;
    always @(posedge XO_100M or negedge stable_n)
        if (!stable_n) latched <= 1;
        else if (retired || lock_lost || acquisition_failed ||
                 bad_width || bad_period) latched <= 1;
        else if (accepted_clear && BR_CLEAR && !ENROLLED && !AUX_ARM &&
                 !RUN_ARM && !PWM_REQ && !CMD_DIG) latched <= 0;
    assign BR_LATCH = !DRY || latched;
    assign BRANCH_TRIP = BR_LATCH || !stable_n;

    wire standby_n = HARD_OK && ENROLLED && !BRANCH_TRIP && !BR_CLEAR;
    wire arm_edge;
    ctrl_edge aux(XO_100M,standby_n,AUX_ARM,arm_edge);
    reg standby;
    always @(posedge XO_100M or negedge standby_n)
        if (!standby_n) standby <= 0;
        else if (arm_edge && !RUN_ARM && !PWM_REQ) standby <= 1;
    assign UVLO_D = DRY && standby && standby_n;

    // Drop and reacquire the entire 1.31 ms dwell and 81-cycle clock proof.
    // Include the external retriggerable U1803 and actual converter nFAULT.
    station_timing #(COUNT,POS,FB,DRY) clock_logic(
        XO_100M,CLK_RX,CLK_FB,UVLO_D,UVLO_D,CLK_TX_S,CK_PHASE_OK);
    assign CLK_OK = CK_PHASE_OK && CK_WD_OK && UVLO_D;
    assign RUN_OK = CLK_OK && DRIVE_OK;

    // A failed phase search can stop launching before the first good
    // clock. Bound the entire UVLO -> ready wait, including the dwell.
    // RUN_OK at the last sample wins. Neither heartbeat reloads this timer.
    localparam ACQ_WIDTH = ACQUIRE_TICKS>1 ? $clog2(ACQUIRE_TICKS) : 1;
    reg [ACQ_WIDTH-1:0] acquiring;
    reg acquired;
    always @(posedge XO_100M or negedge UVLO_D)
        if (!UVLO_D) begin acquiring<=0; acquired<=0; end
        else if (RUN_OK) acquired<=1;
        else if (!acquired) acquiring<=acquiring+1'b1;
    assign acquisition_failed = UVLO_D && !acquired && !RUN_OK &&
                                acquiring==ACQUIRE_TICKS-1;
    wire run_edge;
    ctrl_edge run(XO_100M,RUN_OK,RUN_ARM,run_edge);
    reg permitted;
    always @(posedge XO_100M or negedge RUN_OK)
        if (!RUN_OK) permitted <= 0;
        else if (run_edge && !PWM_REQ) permitted <= 1;

    // Fresh request must follow a separate RUN_ARM event. A falling request
    // also aborts asynchronously, even when XO freezes with PWM_GATE high.
    wire request_n = RUN_OK && permitted;
    wire request_edge;
    ctrl_edge request(XO_100M,request_n,PWM_REQ,request_edge);
    wire enable_n = request_n && PWM_REQ;
    reg active;
    always @(posedge XO_100M or negedge enable_n)
        if (!enable_n) active <= 0;
        else if (request_edge && !CMD_DIG && !samples[1]) active <= 1;
    assign PWM_GATE = DRY && active && enable_n;
    assign CLK_HELD = active;

    // An interrupted run, including loss of the tap after standby, consumes
    // this session. A withdrawn request by itself can idle a valid session.
    reg had_aux, had_run, had_clock, lost;
    always @(posedge XO_100M or negedge stable_n)
        if (!stable_n) begin
            had_aux<=0; had_run<=0; had_clock<=0; lost<=0;
        end else begin
            had_aux<=standby;
            had_run<=permitted;
            had_clock<=CLK_OK;
            if (lock_lost) lost<=1;
            else if (BR_LATCH && accepted_clear && BR_CLEAR &&
                     !ENROLLED && !AUX_ARM && !RUN_ARM && !PWM_REQ) lost<=0;
        end
    // Deliberate UVLO withdrawal also resets CLK_OK. Report actual clock
    // failures, including no clock at the end of the acquisition window.
    assign lock_lost = UVLO_D && !CLK_OK && (had_clock || acquisition_failed);
    assign retired = (had_aux && !standby) || (had_run && !permitted);
    assign CK_LOST = lost || lock_lost;
endmodule
`default_nettype wire
