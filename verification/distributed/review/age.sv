`timescale 1ns/1ps
`default_nettype none
// B8 host fixture. Reuse B5's real receive-only decoder. No device top,
// machine image, PLL or pin driver. The two pulse lines are active LOW.
module age;
    reg oscillator=1, xo=0, reset_n=0, window=0, a_n=1, b_n=1;
    reg post=0, wake=0, hard=1, timer=1, live=0, phase_ok=0;
    reg sticky=0, consumed=0, repeat_seen=0;
    reg [17:0] count=0;
    wire seen, bad;
    run_rx #(.TRIAL(1)) rx(xo, reset_n, window, a_n, b_n, seen, bad);
    always #5 if (oscillator) xo=~xo;
    // One reload per rising accepted pair after the expected aperture.
    // A held level and the opening of another window never renew the age.
    always @(posedge xo or negedge reset_n)
        if (!reset_n) begin count<=0; repeat_seen<=0; end
        else begin
            repeat_seen<=seen;
            if (seen && !repeat_seen) count<=18'd160000;
            else if (count!=0) count<=count-1'b1;
        end
    // Inputs post, hard, timer and live are abstract witnesses with physical
    // non-retriggerable cold acquisition and independent external withdrawal.
    // timer is *external* to xo. Never derive these proofs from the output.
    wire fresh=count!=0 && !bad;
    wire clear_n=reset_n && post && hard && timer && (!live || (phase_ok && fresh));
    always @(posedge wake or negedge clear_n)
        if(!clear_n) sticky<=0;
        else sticky<=1;
    wire local_auth=clear_n && sticky;
    wire pwm=local_auth && live && phase_ok && fresh && consumed;
    task ticks(input integer n);
        repeat(n) @(negedge xo);
    endtask
    task pair;
        begin
            window=1; ticks(1); window=0; ticks(700);
            a_n=0; ticks(1000); a_n=1; ticks(2000);
            b_n=0; ticks(1200); b_n=1; ticks(1002);
            if (!seen || !fresh || count!=160000) $fatal(1,"bad pair");
        end
    endtask
    task cold;
        begin
            live=0; phase_ok=0; reset_n=0; post=0; wake=0;
            hard=1; timer=1; consumed=0; a_n=1; b_n=1; ticks(3);
            reset_n=1; ticks(3); post=1; #2; wake=1; ticks(1);
            if (!local_auth || pwm) $fatal(1,"pre-arm dependency");
            phase_ok=1; pair(); live=1; consumed=1; #1;
            if (!pwm) $fatal(1,"appointment unavailable");
        end
    endtask
    task denied;
        begin
            #1;
            if (pwm || sticky || local_auth) $fatal(1,"rearmed");
        end
    endtask
    initial begin
        cold();
        ticks(150430-5903); pair(); // 1504.30 us accepted separation
        if (!pwm) $fatal(1,"early lapse");
        ticks(159999);
        if (!pwm || count!=1) $fatal(1,"held receipt renewed");
        ticks(1); denied();
        pair(); denied(); // benign later traffic cannot clock the latch
        cold(); a_n=0; ticks(6); denied(); a_n=1;
        cold(); hard=0; denied(); hard=1; denied();
        cold(); phase_ok=0; denied(); phase_ok=1; denied();
        cold(); reset_n=0; denied(); reset_n=1; ticks(3); denied();
        cold(); timer=0; denied(); timer=1; denied(); // CPU safety watchdog
        cold(); oscillator=0; #272906;
        if (!pwm) $fatal(1,"independent frozen-state test invalid");
        timer=0; denied(); timer=1; denied();
        oscillator=1; ticks(3); denied();
        $display("Paired RUN age, cold arm, duplicate, hard fault, clock loss, reset and external expiry passed.");
        $finish;
    end
    initial #10000000 $fatal(1,"age detector stalled");
endmodule
`default_nettype wire
