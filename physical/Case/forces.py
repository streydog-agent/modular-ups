"""Cold screens only. Friction, ratings and source compatibility remain open."""
from math import pi,atan,cos,radians,tan,sin,asin,sqrt


def spindle(torque,mu):
    """Constant pressure on the annular thrust washer, single-start 60° thread."""
    pitch=1.
    d=6.-.64951905*pitch
    inner,outer=6.25/2.,7.
    radius=(2./3.)*(outer**3-inner**3)/(outer**2-inner**2)
    lead=atan(pitch/(pi*d))
    friction=atan(mu/cos(radians(30.)))
    arm=.5*d*tan(lead+friction)+mu*radius
    assert lead<friction
    return torque*1000./arm


def design():
    print('Torque N m / mu / axial N / per flank N / yoke MPa / root shear MPa')
    torques=(.04,.08,.12)
    for t in torques:
        for mu in (.10,.20,.30):
            force=spindle(t,mu)
            normal=force/(2.*sin(radians(60.)))
            bend=6.*(force*24./4.)/((15.-6.35)*3.70**2)
            shear=force/(4.*.50*pi*1.40*2.80)
            print(' '.join(f'{a:.3f}' for a in (t,mu,force,normal,bend,shear)))
    force=spindle(max(torques),.10)
    shear=force/(.5*.65*pi*5.35*4.8)
    print('Conservative loaded 65% nut shear',round(shear,3),'MPa')
    # Spiral spring in a compressed annulus. Assume 16 active, two dead.
    # No credit for a catalogue allowable or preload after cyclic set.
    G=70000.
    wire=.20
    mean=1.80
    turns=16.
    rate=G*wire**4/(8*mean**3*turns)
    index=mean/wire
    wahl=(4*index-1.)/(4.*index-4.)+.615/index
    assert wire*(turns+2.)<6.50
    for h in [11.,6.50]:
        load=(14.-h)*rate
        stress=8.*load*mean*wahl/(pi*wire**3)
        print('Spring',h,round(rate,4),'N/mm',round(load,3),'N',round(stress,1),'MPa')
    # Upper bound if someone pushes the locked nut instead of releasing it.
    for torque,d,span in ((.08,1.40,37.40-27.60),(.08,1.66,37.40-33.50),
                          (.12,1.66,37.40-33.50)):
        f=torque*1000./10.45
        bending=32.*span*f/(pi*d**3)
        print('Blocked',torque,'N m',d,'x',round(span,1),'pin',round(bending,1),'MPa')
        if d==1.40:
            assert bending>200.
    for d in (6.,10.,20.):
        # Full-diameter compliant face clipped against the post. Integrate
        # projected area and dry mean strain. Force per MPa of effective E.
        dx=10./12000.
        area=load=0.
        for j in range(12000):
            x=(j+.5)*dx-5.
            r=.5*d
            if abs(x)>=r:
                continue
            crush=max(0.,.25-r+sqrt(r*r-x*x))
            if crush==0.:
                continue
            piece=2.*sqrt(25.-x*x)*dx
            area+=piece
            load+=piece*crush/.95
        print('D',d,'pressure area',round(area,3),'mm²',round(load,3),'N per MPa')
    test=100.
    adhesion=test/(pi*6.8*12.)
    rim=test/(pi*(11.8**2-10.4**2)/4.)
    neck=test/(pi*10.40*1.50)
    print('Pull',test,'N bond, flange, root',*[round(x,3) for x in (adhesion,rim,neck)],'MPa')
    for span,r,min_excess,max_excess in [(24.,19.1,.09,.2771865623),(27.,8.,.20,4.388790205)]:
        a=asin(span/(4.*r))
        limit=span*(a/sin(a)-1.)
        assert limit>max_excess
        print('Bow',span,'R',r,'permitted length change',-min_excess,round(limit-max_excess,4))


if __name__=='__main__':
    design()
