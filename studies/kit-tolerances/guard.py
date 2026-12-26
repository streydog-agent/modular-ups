"""Search guard sensitivity on a 1 percentage point volume grid."""
from interleave import *
def main():
    raw=read(D/'Pockets.csv')
    slots=[(p['label'],p['zone'],tuple(float(p[k]) for k in 'x y z'.split()),
       tuple(float(p[k]) for k in 'width depth height'.split())) for p in raw]
    use=sum(math.prod(d) for _,_,_,d in slots)
    total=sum(math.prod(float(p[x]) for x in 'dx dy dz'.split()) for p in read(D/'Shelf.csv'))
    out=[];best=-1
    for n in [0,.1,.25,.5,.75]+list(range(1,13))+[15,20,25,30,35]:
        scale=(1+n/100)**(1/3)
        opts=[trial(slots,scale,0,t) for t in (0,1,2,3)]
        placed,miss=min(opts,key=lambda x:sum(r[-1] for r in x[1]))
        if not miss:
            best=n
            write('Best','owner partition reference pocket zone x y z width depth height ext_x ext_y ext_z status',placed)
        out.append([n,round(total*scale**3/1000,3),round(use/1000,3),len(placed),len(miss),round(sum(x[-1] for x in miss),3),'HOLD'])
        print(out[-1],flush=True)
    print('Best full search allocation',best)
    write('Guard','allowance_pct ideal_cm3 pockets_cm3 placed missed missed_body_cm3 status',out)
if __name__=='__main__':main()
