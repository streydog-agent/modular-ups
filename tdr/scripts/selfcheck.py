"""Independent nonlocal cable check. Run from tdr."""
import sys,csv
sys.path.insert(0,'../chain/source')
import harness as h
def piece(e,a,b):
    t=e.FirstParameter;u=e.LastParameter-t
    return e.Curve.toShape(t+u*a,t+u*b)
out=[]
for sign in (-1,1):
    e,c,f,l=h._stored(sign,0)
    for name,s,t in [('entry vs late turn',e,piece(c,.70,1)),('exit vs early turn',f,piece(c,0,.30)),('turn vs turn',piece(c,0,.35),piece(c,.65,1))]:
        d,pts,_=s.distToShape(t)
        a,b=h._wire([s]),h._wire([t])
        volume=a.common(b).Volume
        print(sign,name,d,pts[0],volume,flush=True)
        out.append(['+' if sign==-1 else '−',name,d,h.RAD*2,d-2*h.RAD,volume,*pts[0][0],*pts[0][1]])
with open('decisions/Self_clearance.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('Pole|Pair|Distance mm|OD mm|Gap mm|Overlap mm3|X1|Y1|Z1|X2|Y2|Z2'.split('|'))
    w.writerows(out)
