"""Route the remaining small signals around the fixed force and drive paths."""
from board import *


# Everything outside this set is already connected in the placed copper.
SMALL = """
AUX_HOLD BLOCK CMD_DIG
EN_REQ_IN FAST_TRIP HOLD_G IOUT_PROBE JOIN_REQ
K_OUT_REQ LEG1_I LEG2_I LEG_2V5 LEG_2V5_ESR LEG_HI LEG_LO LEG_OK MAIN_REQ
MR_OK PERMIT PRE_REQ REMOTE_N START_N SYS5 TEST_REQ
TRIP_G VBUS_A VHV_A VLV_A VRAW_A_IN
""".split()
DONE_GND = set("""
C502 C504 C505 C506 C507 C508 C509 C510 C518 C524 C527 C551 C552 C553
C554 C555 D501 D502 D506 D602 D415 Q502 Q602 Q415 R514 R614 R529 U501
C415 C416 U415 R418 R419 C90191 C90192 C90201 C90202 U90137 U90138
C9652 C9653 C9654 C9655 U9652 D8103 J554 J7841 J7816
U8201 C91706 C91710 R91706 R607
U310 U311 U312 U313 C310 C311 C312 C313 C320 C321 C322 C323 R314 R317 R320 R323
""".split())
DONE_AGND = set("""
U501 R529 C522 C523 C622 C623 C511 C513 C514 C515 C516 C517 C519 C520
C525 C526 C601 C615 C616 R1802 R516 R517 R518 R519 R520 R521 R526
R527 R610 R627
""".split())


def configure(d, pitch=.1):
    def net(name):
        return d.net[name].GetNetname() if name else ''
    r = Routing(d.board, WIDTH, HEIGHT, pitch=pitch, width=.20,
                clearance=.2, via=(.65,.30), via_pitch=.20, via_mask=.33, edge=.5)
    r.plane(net('PGND'),rect(.5,.5,159.5,99.5),inset=.45)
    for name,pts in d.rails:
        r.plane(net(name),pts,inset=.6)
    for name,layers,pts,gap,drills in d.blocks:
        r.block(pts,layers=[d.board.GetLayerName(i) for i in layers],
                vias=drills,net=net(name),clearance=gap)
    for name,done in [('AGND',DONE_AGND),('PGND',DONE_GND)]:
        pins = [label for label in sorted(d.pads)
                if d.n(label)==name and label.split('.')[0] not in done]
        r.connect(net(name),pins,width=.25,priority=30)
    r.connect(net('VINX'),['R525.1','R570.1'])
    r.connect(net('BIAS_OK'),['J570.1','R8206.2'])
    r.connect(net('NFAULT_D'),['J574.1','Q570.3','Q7804.3','U5804.4',
                                 (68.65,37.8,r.layers)])
    r.connect(net('EN_PWM'),['Q7805.3','R7807.2',(58.85,41.85,r.layers)])
    r.connect(net('SYNCIN'),['J575.1',(59.9,42.475,r.layers)])
    r.connect(net('SYNCOUT'),['J581.1',(58.85,43.1,r.layers)])
    r.connect(net('UVLO_D'),['J572.1',(69.20,56.,r.layers)])
    r.connect(net('V10_AUX'),[(83.9,43.025,r.layers),(65.65,32.75,r.layers),'R7806.1'],width=.25,priority=8)
    r.connect(net('V3V3'),[p+'.1' for p in [
        'C305','C310','C311','C312','C313','C90191','C90201','R8206']],
        width=.30, priority=8, via_cost=8., turn_cost=2.)
    for name in SMALL:
        pins = sorted({label for label in d.pads if d.n(label)==name and label!='J583.1'})
        assert len(pins)>=2, (name,pins)
        r.rule(net(name),width=.25 if name=='SYS5' else .20,
               via_cost=7., turn_cost=2.,priority=8 if name=='SYS5' else 0)
        r.connect(net(name),pins)
    return r
