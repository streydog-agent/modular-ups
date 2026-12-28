"""Appointments, analog corner cases and loss energy for B6. Unit suffixes in CSV."""
from csv import DictReader
from itertools import product
from math import ceil, sqrt
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SLOW=1-103e-6
FAST=1+103e-6
GAIN_HI=31.88/31.25*20.3/20/.9725
VPOST=26.8
CLOW=6*.0068*.8
DROP=1.55


def appointment(n):
    assert n in (3,4)
    return (1500,1360) if n==3 else (2000,1660)


def delays():
    # Use independently variable capture, appointment and PWM phase. These
    # endpoints describe support, not a probability law. Aperture jitter
    # is the *total* input-time uncertainty relative to the epoch.
    table=ROOT/"firmware/controls/network/SPI.csv"
    with table.open() as rows:
        taps={int(r["channel"]):-float(r["aperture_us"]) for r in DictReader(rows)}
    assert taps=={0:68,1:123,2:43,3:95.5}
    for n in (3,4):
        length,act=appointment(n)
        for index,label in enumerate(("bank","SUM","LOAD","AUX","pilot_VBUS")):
            lookback=taps[index] if index<4 else 68
            support=[(lookback+offset+act+timing+phase)/rate for
                     offset,timing,phase,rate in product((-1,1),(-2,2),(0,10),(SLOW,FAST))]
            # Global freshness additionally reserves a 125 us aggregate age.
            longest=(125+act+2+10+length)/SLOW
            assert max(support)<longest-length
            yield (n,label,length,act,lookback,1,2,10,min(support),max(support),
                   max(support)+length/SLOW,longest,"HOLD")


def energy():
    with (HERE.parent/"limits/Pending.csv").open() as stream:
        cases=list(DictReader(stream))
    base=next(r for r in cases if float(r["initial_V"])==48 and
              float(r["path_and_step_V"])==DROP)
    ov=float(base["OVPA_low_V"])
    assert abs(float(base["input_W"])-3*VPOST*(10*GAIN_HI+.60))<1e-6
    # Use B1's low-voltage caps and winding-tail allowance per station.
    # Verify its 3.69 ms nominal crossing independently at the stale vector.
    residual=float(base["residual_J"])
    remain=CLOW*((ov-DROP)**2-48**2)/2-residual
    assert abs(remain*1000/float(base["input_W"])-float(base["room_ms"]))<.00001
    for n,duty in ((3,640),(3,600),(4,400),(4,640)):
        length,act=appointment(n)
        current=25*duty/1600
        watts=n*VPOST*(current*GAIN_HI+.60)
        stale=(125+act+2+10+length)/SLOW
        # Reset after a ballot. A prior appointment can be at its earliest
        # possible boundary and the missing successor at the latest one.
        exposure=(length+4+10)/SLOW
        step=16/1600*25*GAIN_HI*VPOST*exposure/1e6
        tail=n*residual/3
        assert 0<step<.015
        for vi in (48,50):
            troom=(CLOW*((ov-DROP)**2-vi**2)/2-tail)*1e6/watts
            joules=stale*watts/1e6+tail
            local=sqrt(vi**2+2*joules/CLOW)+DROP
            assert (troom>stale)==(vi==48 and (n==3 or duty==400))
            yield (n,duty,current,watts,vi,tail,stale,joules,local,ov,troom-stale,
                   exposure,step,"HOLD")


def phase():
    for n in (3,4):
        span=1000 if n==3 else 500
        edges=sorted(((10*((i*span+n//2)//n+leg*500))%10000,i+1,leg+1)
                     for i,leg in product(range(n),range(2)))
        line=5.205 if n==3 else 7.580
        smallest=10000
        for i,(nom,station,leg) in enumerate(edges):
            following=edges[(i+1)%(2*n)]
            delta=(following[0]-nom)%10000
            # Pairwise sensitivity. Deduct 5 degrees only for CH2 in the pair.
            penalty=242+line+(int(leg==2)+int(following[2]==2))*10000*5/360
            guard=delta-penalty
            smallest=min(smallest,guard)
            yield n,station,leg,nom,following[1],following[2],delta,penalty,guard,"HOLD"
        assert smallest>0
        print(f"N={n} differential phase gap after pairwise allowance {smallest:.2f} ns")


def pulse_cases(n):
    # Timing in microseconds. 0.60 us one-way is an allocation, not a
    # data-sheet guarantee. Include independent edge and receive offsets.
    shift=200*(n-3)
    accepted=0
    for drift,start,a0,a1,b0,b1 in product((-.20,.20),(-.20,.20),*((0,.60),)*4):
        a=960+shift+start+a0
        b=990+shift+start+b0
        width_a=10+a1-a0+drift*.001
        width_b=12+b1-b0+drift*.001
        assert abs(a-(960+shift))<=1 and abs(b-(990+shift))<=1
        assert abs(width_a-10)<=.7 and abs(width_b-12)<=.7
        assert b+width_b+1<1015+shift-2
        accepted+=1
    # Don't infer global simultaneity. Previous extra release AFTER all
    # ballots could change one member despite any other detector missing it.
    failed=[]
    for rise,blind in product(range(n),repeat=2):
        saw=set(range(n))-{blind}
        if rise in saw:
            failed.append((rise,blind))
        assert not (rise in saw and len(saw-{rise})==n-1)
    assert len(failed)==n*(n-1)
    print(f"N={n} {accepted} pulse corners. Reject extra post-vote pulse, "
          f"{len(failed)} surviving increases if another detector missed it")


def cpu(n):
    # Conservative serialized single-core reservation. Slots include external
    # service allowance, never WCET. A progress check may preempt any job.
    period,act=appointment(n)
    x=100*(n-3)
    serial=32/2.5+2
    # (open us, close us, instruction allowance, fixed overhead us)
    jobs=[(91,220,4200,10),  # OBS validation, controller, CRC, enqueue
          (327,375,1200,8),  # offer validation and own READY
          (566+x,605+x,900,9),
          (688+x,730+x,900,9),
          (913+2*x,960+2*x,450,serial+8),
          (1015+2*x,1050+2*x,550,serial+3),
          (1233+3*x,act-2,1300,serial+10)]
    # Peer replies preceding the last one. A short 9 us gap does not
    # require the CPU to finish before the next peer starts on the wire.
    for base in (466,813+x,1133+2*x):
        for i in range(n-2):
            at=base+100*i
            jobs.append((at,at+80,450,5))
    # Real-time watchdog: non-autonomous stroke at these progress appointments.
    kicks=list(range(5,period,125))
    assert len(kicks)*125==period and (125+20)/SLOW<180
    blocked=[(k,k+3) for k in kicks]
    free=[]
    for a,b,instructions,overhead in sorted(jobs):
        service=instructions*3/160+overhead
        guard=sum(3 for start,end in blocked if start<b and end>a)
        free.append(b-a-service-guard)
    assert min(free)>0
    # Background allowance for a revised current-limit/preparation stage,
    # CAN reports, measurement scans, serial alignment and scheduler work.
    prepare=26000 if n==3 else 30000
    background=prepare*3/160+4*serial+100
    load=background+sum(job[2]*3/160+job[3] for job in jobs)+3*len(kicks)
    assert load<period
    # A slow nonpreemptible block, held kick or delayed safety stroke is unsafe.
    assert prepare*3/160>256 and 550*5/160+serial+3+3>35
    print(f"N={n} CPU reservation {load:.2f}/{period} us, "
          f"tightest job margin {min(free):.2f} us. Five cycles/instr fails")
