"""Test routed references and map PGND stitching. Distances in mm."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import math
import numpy as np

from substrate import k,F,B,I,G1,G2,P,V3,V5,GND,VIN,point,HERE
from layers import mask_zone
from planes import portals


FAST=set("""
CLK_A CLK_B CLK_D CLK_DE CLK_FB CLK_RX XO_100M OSC_IN
SCLK_P DIN_P STATUS_P CS_N_P CANH CANL TX_Y TX_Z FDCAN_RX FDCAN_TX
RECOVERED WD_KICK SYNCIN SYNCOUT CMD_DIG EN_PWM PWM_DRV CK_TCK
""".split())
QUIET=set("""
POST_I POST_ADC BR_I BR_ADC PACK_SET PACK_DAC SET_ADC END_ADC T_AMB
VHV_A VBUS_A VLV_A VRAW_A_IN SNS_HI SNS_LO OUT_KN OUT_KP MAIN_P MAIN_N BR_IN_P BR_IN_N
""".split())
POWER={GND,V3,V5,VIN,'BUCK_12','FAN12'}


def screen(pcb,scale,detail=False):
    ports=portals(pcb)
    traces=defaultdict(list)
    for track in pcb.GetTracks():
        if isinstance(track,k.PCB_VIA):continue
        net=track.GetNetname().rsplit('/',1)[-1]
        if net in POWER:continue
        traces[track.GetLayer()].append((net,point(track.GetStart()),point(track.GetEnd())))
    assert set(traces)=={F,B,I}
    failed=defaultdict(float)
    for ref,signals in ((G1,[F]),(G2,[B,I]),(P,[I])):
        zone,=[z for z in pcb.Zones() if z.GetLayer()==ref and not z.GetIsRuleArea()]
        layer=pcb.GetLayerName(ref)
        mask=np.asarray(mask_zone(pcb,zone,scale))
        for signal in signals:
            checked=ignored=0.
            for net,a,b in traces[signal]:
                length=math.dist(a,b)
                count=math.ceil(length*scale)
                pos=(np.arange(count)+.5)/count
                x=a[0]+(b[0]-a[0])*pos
                y=a[1]+(b[1]-a[1])*pos
                valid=mask[np.rint(y*scale).astype(int),np.rint(x*scale).astype(int)]
                checked+=length
                if valid.all():continue
                missing=np.count_nonzero(~valid)
                for u,v in ports.get(net,{}):
                    valid|=np.hypot(x-u,y-v)<.70
                remaining=np.count_nonzero(~valid)
                ignored+=length*(missing-remaining)/count
                if remaining:
                    failed[pcb.GetLayerName(signal),layer,net]+=length*remaining/count
            print(f'{pcb.GetLayerName(signal)} over {layer}   total {checked:.2f} mm   '
                  f'own transitions {ignored:.2f} mm')
    groups=defaultdict(list)
    for n,holes in ports.items():
        if n in POWER:continue
        group='Fast' if n in FAST else 'Quiet' if n in QUIET else 'Other'
        for p in holes:
            d,close=min((math.dist(p,q),q) for q in ports[GND])
            groups[group].append((round(d,4),n,p,close))
    for group,cases in sorted(groups.items()):
        print(group,len(cases),'transition vias, farthest PGND via',max(cases))
        if detail:
            for r in sorted(cases,reverse=True):
                print(group,*r)
    assert max(groups['Fast'])[0]<=3.1
    assert max(groups['Quiet'])[0]<=2.5
    assert not failed,failed


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--board',type=Path,default=HERE/'Control.kicad_pcb')
    ap.add_argument('--scale',type=int,default=50,help='Pixels per mm')
    ap.add_argument('--detail',action='store_true')
    args=ap.parse_args()
    screen(k.LoadBoard(str(args.board.resolve())),args.scale,args.detail)
