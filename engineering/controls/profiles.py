"""Compile an RTL bench from the cold slot table, independently checked."""
from pathlib import Path
import csv, tempfile, subprocess, os
clock = Path(__file__).resolve().parents[2]/'l32/clock'
rows = list(csv.DictReader((clock/'Profiles.csv').open()))
assert len(rows)==136
tb = ['''`timescale 1ns/1ps
module all_profiles;
reg xo=0, rst=0, master=0, enrolled=1;
always #5 xo=~xo;
initial #119 rst=1;
initial begin #251; forever #5000 master=~master; end
time edge_at;
always @(posedge master) edge_at=$time;
wire [135:0] fault, ready, pulse;
reg [135:0] fb;
''']
for index,row in enumerate(rows):
    n,pos=map(int,(row['n'],row['position']))
    assert 1<=pos<=n<=16 and n*(n-1)//2+pos-1==index
    slot=(pos-1)*(5 if n==14 else 1)%n
    tick=int(1000*slot/n+0.5)+6
    assert [int(row[k]) for k in ('slot','reference_to_launch_ticks','PROFILE')]==[slot,tick,0]
    assert row['FB']=='MEASURE'
    tb.append(f'''
always @(pulse[{index}]) fb[{index}]<=#3300 pulse[{index}];
phase #({n},{pos},333,1) u{index}(xo,rst,master,fb[{index}],enrolled,pulse[{index}],ready[{index}],fault[{index}]);
time stamp{index};
always @(posedge pulse[{index}]) begin
    if ($time-edge_at!={10*tick+24}) $fatal(1,"wrong launch {n}/{pos}");
    stamp{index}=$time;
end
always @(negedge pulse[{index}]) if(rst && $time>30000 && $time-stamp{index}!=250)
    $fatal(1,"pulse length {n}/{pos}");''')
tb.append('''
initial begin
    #600000; if (ready!==0 || fault!==0) $fatal(1,"early");
    #300000; if (&ready!==1 || fault!==0) $fatal(1,"acquisition");
    enrolled=0; #50;
    if (ready!==0 || &fault!==1) $fatal(1,"loss of enrollment");
    enrolled=1; #32000;
    if (ready!==0 || &fault!==1 || pulse!==0) $fatal(1,"relock");
    $display("PASS 136/136 simulated profiles, offsets, widths, acquisition, enrollment loss and latch");
    $finish;
end
endmodule''')
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'profiles.sv'
    path.write_text(''.join(tb))
    flags=['-B'+os.environ['IVL_PATH']] if os.getenv('IVL_PATH') else []
    subprocess.run(['iverilog',*flags,'-g2012','-Wall','-s','all_profiles','-o','sim',clock/'phase.v',path],cwd=d,check=True)
    subprocess.run(['vvp','sim'],cwd=d,check=True)
