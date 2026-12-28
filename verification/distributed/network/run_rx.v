`timescale 1ns/1ps
`default_nettype none
// Receive-only dry detector. One externally scheduled appointment opens
// 7 us before RUN_A. Ordinary values outside that aperture never qualify.
module run_rx #(parameter TRIAL=0) (
    input wire xo, clear_n, window_start, run_a_n, run_b_n,
    output wire receipt, output reg fault
);
    (* ASYNC_REG="TRUE" *) reg [2:0] aa, bb;
    reg [12:0] tick;
    reg [10:0] width;
    localparam IDLE=0, AWAIT_A=1, HIGH_A=2, AWAIT_B=3, HIGH_B=4, DONE=5, VOTE=6;
    reg [2:0] state;
    wire a=!aa[2], b=!bb[2];
    wire late=tick>=5900 && state!=DONE && state!=VOTE && state!=IDLE;
    assign receipt=(TRIAL==1) && clear_n && !fault && state==VOTE && !a && !b;
    always @(posedge xo or negedge clear_n)
        if (!clear_n) begin
            aa<=7; bb<=7; tick<=0; width<=0; state<=IDLE; fault<=0;
        end else begin
            aa<={aa[1:0],run_a_n};
            bb<={bb[1:0],run_b_n};
            if (tick<5901) tick<=tick+1'b1;
            if (TRIAL!=1 || late || (a && b)) fault<=1;
            if (window_start) begin
                if (a || b || (state!=IDLE && state!=VOTE)) fault<=1;
                state<=AWAIT_A; tick<=0;
            end else case (state)
                IDLE,VOTE: if (a || b) fault<=1;
                AWAIT_A: if (b) fault<=1; else if (a) begin
                    if (tick<600 || tick>800) fault<=1;
                    width<=1; state<=HIGH_A;
                end
                HIGH_A: if (b || width>1070) fault<=1;
                    else if (a) width<=width+1'b1;
                    else begin if (width<930) fault<=1; state<=AWAIT_B; end
                AWAIT_B: if (a) fault<=1; else if (b) begin
                    if (tick<3600 || tick>3800) fault<=1;
                    width<=1; state<=HIGH_B;
                end
                HIGH_B: if (a || width>1270) fault<=1;
                    else if (b) width<=width+1'b1;
                    else begin if (width<1130) fault<=1; state<=DONE; end
                DONE: if (a || b) fault<=1; else if (tick==5900) state<=VOTE;
                default: fault<=1;
            endcase
        end
endmodule
`default_nettype wire
