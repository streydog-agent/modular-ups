"""Schedule remaining low-current nets, after explicit layout and reservations."""
from substrate import (Routing,F,B,I,GND,V3,V5,WIDTH,HEIGHT,ORIGIN,rect)

CRITICAL=set('CLK_FB CLK_RX CLK_D CLK_DE SCLK_P STATUS_P DIN_P CS_N_P'.split())
QUIET=set('POST_I POST_ADC BR_I BR_ADC PACK_SET PACK_DAC SET_ADC END_ADC T_AMB'.split())


def tasks(b,pitch=.1):
    layers=('F.Cu','B.Cu','In3.Cu')
    route=Routing(b.pcb,WIDTH,HEIGHT,origin=ORIGIN,layers=layers,pitch=pitch,
                  width=.18,clearance=.175,via=(.55,.25),via_mask=.215,
                  via_spacing=.25,via_pitch=.20,edge=.55)
    for net,poly,cut in b.planes:
        route.plane(b.name(net),poly,cut=cut)
    for poly,ids,net,gap,vias in b.blocks:
        selected=tuple(b.pcb.GetLayerName(l) for l in ids if l in (F,B,I))
        route.block(poly,layers=selected,net=b.name(net) if net else '',
                    clearance=gap,vias=vias)
    for short,pins in sorted(b.pins.items()):
        if short in b.complete or len(pins)<2:
            continue
        net=b.name(short)
        todo=sorted(pins-b.partial[short])+b.branch[short]
        if not todo:
            continue
        if net not in route.planes and b.partial[short]:
            assert b.branch[short],short
        if short in (GND,V3,V5):
            route.rule(net,width=.24,turn_cost=.75,priority=3)
        elif short in CRITICAL|QUIET:
            route.rule(net,layers=('F.Cu','B.Cu'),via_cost=9,turn_cost=1.4,priority=4)
        else:
            route.rule(net,via_cost=7.75,turn_cost=1.35)
        route.connect(net,todo)
    return route
