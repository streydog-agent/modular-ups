`timescale 1ns/1ps
`default_nettype none

// Only the station clock fabric under synthetic 100 kHz RX and U501 FB.
// Maintain the phase roster across the entire 20 ms electrical test window.
// No converter, analog, gate, rail regulator or plant model is present here.
module transfer_tb;
    reg xo = 0, reference = 0, reset_n = 0, bias = 0;
    reg observe = 0, disturb = 0;
    wire [2:0] tx, proof;
    always #5 xo = !xo;
    always #5000 reference = !reference;

    genvar i;
    generate for (i=0; i<3; i=i+1) begin: station
        localparam offset = i==0 ? 0 : i==1 ? 3330 : 6670;
        reg fb = 0;
        integer count = 0;
        time last, rise;
        // At the end challenge the three profiles with distinct losses.
        wire rx = reference && !(i==0 && disturb);
        wire uvlo = bias && !(i==1 && disturb);
        wire clock_return = fb && !(i==2 && disturb);
        station_dp #(3,i+1,253,1) dut(xo, rx, clock_return, uvlo, reset_n, tx[i], proof[i]);

        always @(posedge tx[i]) begin
            rise = $time;
            if (observe) begin
                if ($time-last != 10000) $fatal(1,"station %d period",i+1);
                if ($time%10000 != ((5085+offset)%10000))
                    $fatal(1,"station %d phase at %0d",i+1,$time);
                count = count+1;
            end
            last = $time;
            #2501 fb = 1;
            #300 fb = 0;
        end
        always @(negedge tx[i])
            if (observe && $time-rise != 250) $fatal(1,"station %d width",i+1);
        always @(negedge proof[i])
            if (observe) $fatal(1,"station %d lost proof",i+1);
    end endgenerate

    initial begin
        #120 reset_n = 1;
        #400 bias = 1;
        #2200000;
        if (proof !== 3'b111) $fatal(1,"no proof before first boost");
        observe = 1;
        #50000;
        if (proof !== 3'b111) $fatal(1,"loss in open interval");
        #19950000;
        observe = 0;
        if (station[0].count!=2000 || station[1].count!=2000 || station[2].count!=2000)
            $fatal(1,"missing pulses");
        if (proof !== 3'b111) $fatal(1,"loss during recharge");
        $display("HOLD simulation: 2000 pulses per slot, fixed phases, continuous proof");
        disturb = 1;
        #30000;
        if (proof !== 3'b000) $fatal(1,"loss ignored");
        disturb = 0;
        #200000;
        if (proof !== 3'b000) $fatal(1,"ungated recovery");
        $display("HOLD simulation: missing reference, bias and return revoke qualification");
        $finish;
    end
endmodule
`default_nettype wire
