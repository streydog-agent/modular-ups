"""First-pulse current and direction screen. SI units, linear off-board coupler, perfect dielectric."""
from math import log,pi
from itertools import product

# Air former inner and outer radii 3.5, 8.5 mm. Uniform 220 turns over 10 mm height.
M=2e-7*.010*220*log(8.5/3.5)
L=220*M


def trace(*,drive=11.8,rise=14e-9,line=.17e-6,cal=.05e-6,leak=.2e-6,
          magnet=250e-6,rline=.01,turn=1.,step=1.,coupling=1.,resistance=1.,cap=1.,
          sense_load=1.,cal_turn=1.,dv=0.,open_line=False,sense=True):
    # 1:1 primary and secondary, total series leakage, equal secondary voltage.
    # Sense winding assumed not to perturb the much larger driving current.
    la,lb,lm,lt=line,cal,magnet,leak
    ra,rb=39*resistance+rline,75/resistance
    ca,cb=16.5e-9*cap,8.2e-9/cap
    xa=0 if open_line else 1/la
    xb=1/lb
    factor=1/(1+lt*(xa+xb+1/lm))
    dt=.5e-9
    # Time is from the UCC output edge. A foreign inductor below the pickup
    # with di/dt=dv has the same coupling as the actual force cable.
    def f(t,v):
        a,b,m,u,w,e,i,y=v
        source=drive*min(1,t/rise)*step-e-6.1*(a+b+m)
        x1=u+ra*a
        x2=w+rb*b
        winding=(source+lt*(x1*xa+x2*xb))*factor
        da=(winding-x1)*xa
        db=(winding-x2)*xb
        emf=M*coupling*(turn*da-cal_turn*db+dv) if sense else 0.
        return da,db,winding/lm,a/ca,b/cb,(a+b+m)/1e-6,(emf-1012*i-y)/L,i/(330e-12*sense_load)
    state=[0.]*8
    snapshots={}
    for j in range(1,601):
        t=(j-1)*dt
        a=f(t,state)
        b=f(t+dt/2,[x+y*dt/2 for x,y in zip(state,a)])
        state=[x+y*dt for x,y in zip(state,b)]
        if j%20==0:
            snapshots[j//2]=state
    return snapshots


def evaluate(out):
    tests=[
        ("nominal",{}),("dark neighbor",{"rline":.015}),("zero net current",{"rline":.002}),
        ("open",{"open_line":True}),("broken secondary",{"step":0.}),
        ("foreign milliohm instead",{"rline":.002,"turn":0.}),
        ("alternate 60 ohm only",{"rline":60,"turn":0.}),
        ("open calibration",{"cal_turn":0.}),("broken receiver",{"sense":False}),
        ("shorted line capacitor",{"cap":2.}),("large leakage",{"leak":1.5e-6}),
        ("high lead",{"line":1e-6}),("DC 17.511 A",{}),
        ("secondary bypass after pickup",{"turn":1.,"rline":.002}),
        ("open with stray current",{"open_line":True,"dv":.9e6}),
        ("coupled wrong way",{"turn":-1.}),("low rail",{"drive":9.8})]
    rows=[]
    for label,args in tests:
        result=trace(**args)
        for delay in [60,90,120,150,180,220,260,300]:
            a,b,m,_,_,_,_,signal=result[delay]
            state="positive" if signal>.01634 else "negative" if signal<-.01634 else "invalid"
            rows.append([label,delay,round(a*1000,4),round(b*1000,4),round(signal*1000,4),state,"HOLD"])
    out("Impulse","Case Sample_ns Force_mA CAL_mA Difference_mV Indication State",rows)


if __name__=="__main__":
    print(M,L)
    evaluate(lambda n,h,rows:[print(r) for r in rows if r[1] in [150,220]])
