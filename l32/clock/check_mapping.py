"""Cross-check physical interfaces and veto nets against the L3.2 capture."""
from pathlib import Path
import csv
root=Path(__file__).resolve().parents[1]/'electrical'
with (root/'intended_nets.csv').open() as f:
    header,*rows=csv.reader(f)
nets={(ref,int(pin)):net for _,ref,pin,fn,net in rows if pin.isdigit()}
def verify(ref,vector):
    for pin,net in enumerate(vector.split(),1):
        assert nets[ref,pin]==net,(ref,pin,net,nets[ref,pin])
for j in ['J3801','J1801','J1802']:verify(j,'CLK5_ISO CLK_A CLK_B CLK_R_ISO')
verify('J1803','NC CLK_A CLK_B NC')
verify('U1801','V3V3 PGND CLK_RX PGND PGND PGND NC PGND CLK_R_ISO NC NC CLK_A CLK_B NC CLK_R_ISO CLK5_ISO')
verify('U3801','CLK3_H HEAD_RET NC CLK3_H CLK3_H CLK_TX NC HEAD_RET CLK_R_ISO NC NC CLK_A CLK_B NC CLK_R_ISO CLK5_ISO')
verify('U1807','NC SYNCOUT PGND CLK_FB V3V3')
verify('U1803','PGND SYNCIN CLK_RST_N PGND CK_WD_OK WD_C WD_RC V3V3')
verify('U1804','CK_PHASE_OK CK_WD_OK PGND CLK_OK V3V3')
verify('U1805','NC CLK_OK PGND CLK_BAD V3V3')
verify('R1801','CLK_TX_S SYNCIN')
for r,p,n in [('U501',40,'SYNCIN'),('U501',41,'SYNCOUT'),('U617',11,'CLK_OK'),('U632',9,'CLK_BAD')]:
    assert nets[r,p]==n
with (root/'population.csv').open() as f:
    bom={row[1]:row for row in csv.reader(f)}
assert bom['R523'][3:7]==['DNP','omit','omit','omit']
assert bom['R521'][2]=='10k'
print('Sidecar mappings, isolated links, watchdog, feedback, output veto and R523 DNP PASS')
