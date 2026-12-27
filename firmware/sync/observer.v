`timescale 1ns/1ps
`default_nettype none

// Offline witness interface, no fitted pins. All event inputs are single
// 100 MHz pulses after independent capture, qualification and CDC. tx is
// the edge AT U501, independent of the local pre-resistor feedback.
// Tokens carry the result for the PRECEDING cycle of each leg, emitted
// only after its complete waveform, signed current and off interval pass.
// This circuit cannot authorize initial pulses or replace a hard trip.
module observer #(
    parameter integer COUNT=0, POS=0
)(
    input wire clk, reset_n, retained_ok, clock_ok,
    input wire enter, head, rx, tx, leg1, leg2,
    output wire agree, output reg failed
);
    localparam N = COUNT>0 ? COUNT : 1;
    localparam OFFSET = (((N%2 ? 1000 : 500)*(POS-1))+N/2)/N;
    localparam VALID = (COUNT==1 || COUNT==3 || COUNT==4 || COUNT==6) &&
                       POS>0 && POS<=COUNT;
    reg active, have_rx, started, seen1, seen2, proven;
    reg [10:0] h_age, r_age, t_age;
    reg [4:0] count;
    // Ages represent elapsed ticks minus one. Each new event must satisfy
    // its own interval, even if the other channels remain coherent.
    wire bad_head = (head && (h_age<994 || h_age>1004)) || (!head && h_age>=1004);
    wire bad_rx = (rx && (have_rx || h_age<1 || h_age>12)) ||
                  (!rx && !have_rx && h_age>=12);
    wire awaiting_tx = have_rx && r_age!=1500;
    wire bad_tx = (tx && (!awaiting_tx || r_age<OFFSET+3 || r_age>OFFSET+12 ||
                          (started && (t_age<989 || t_age>1009)))) ||
                  (!tx && awaiting_tx && r_age>=OFFSET+12);
    wire bad1 = (leg1 && (!started || seen1 || t_age<114 || t_age>134)) ||
                (!leg1 && started && !seen1 && t_age>=134);
    wire bad2 = (leg2 && (!started || seen2 || t_age<597 || t_age>651)) ||
                (!leg2 && started && !seen2 && t_age>=651);
    // The retained hard veto also bypasses this clocked logic externally.
    assign agree = VALID && proven && !failed && retained_ok && clock_ok && reset_n;
    always @(posedge clk or negedge reset_n) begin
        if(!reset_n) begin
            active<=0; failed<=0; proven<=0; count<=0;
            h_age<=0; r_age<=1500; t_age<=0;
            have_rx<=0; started<=0; seen1<=0; seen2<=0;
        end else if(!failed) begin
            if(!active) begin
                if(enter) begin
                    if(VALID && retained_ok && clock_ok && head && !(rx || tx || leg1 || leg2))
                        active<=1;
                    else failed<=1;
                end
            end else if(enter || !clock_ok || !retained_ok || bad_head ||
                        bad_rx || bad_tx || bad1 || bad2) begin
                failed<=1; proven<=0;
            end else begin
                if(head) begin h_age<=0; have_rx<=0; end
                else h_age<=h_age+1'b1;
                if(rx) begin r_age<=0; have_rx<=1; end
                else if(r_age!=1500) r_age<=r_age+1'b1;
                if(tx) begin
                    started<=1; seen1<=0; seen2<=0; t_age<=0; r_age<=1500;
                end else if(started) t_age<=t_age+1'b1;
                if(leg1) seen1<=1;
                if(leg2) begin
                    seen2<=1;
                    // First pair synchronizes history. Require sixteen complete
                    // comparisons after that, including both actual legs.
                    if(count<16) count<=count+1'b1;
                    else proven<=1;
                end
            end
        end
    end
endmodule
`default_nettype wire
