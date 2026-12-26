"""Derive H01 section studies, qualified-process requests and passive fixture definitions."""
from stock import *
from collections import Counter
cuts={p['ID']:p for p in rows(D/'Cuts.csv')}
parts={p['Ref']:p for p in rows(D/'Parts.csv')}
edges={p['Span']:p for p in rows(D/'Connections.csv')}
def cable():
    # Exact radial clearances at every pair phase, assuming straight pair axes.
    cases=[]
    for name,fd,sd in [('loose parallel',3.90,.80),('same cores twisted',3.90,.80),('thin wall twisted',3.1,.60)]:
        pair=sd/2 if name=='loose parallel' else sd
        radius=fd/2+pair+.05
        outer=radius+pair
        wall=3.25-outer
        count=5 if name=='loose parallel' else 3
        same=2*radius*math.sin(math.pi/count)-2*pair
        cases.append([name,fd,sd,2*pair,round(radius,3),round(same,4),round(wall,3),round(2*(outer+.45),3),
                      'fails pair twist' if count==5 else 'over diameter' if wall<.449 else 'zero wall margin'])
    assert abs(cases[-1][6]-.45)<1e-6
    out('Sections','Cross_section Force_OD_mm Signal_OD_mm Group_OD_mm Orbit_mm Pair_gap_mm Jacket_mm OD_at_0.45_mm Decision',cases)
    items=[];leads=[];trial=[]
    # Only breakout path lengths and term names are proposed. Raw manufacturer
    # stranding lay, strip, crimp, sealing and insertion lengths remain unknown.
    def length(pts):return sum(math.dist(a,b) for a,b in zip(pts,pts[1:]))
    for station in ['S01','S02','S03']:
        for pol,z in [('P',-1),('N',1)]:
            clip=station+'-'+pol
            def part(ref,stock,a,b,value):
                items.append([clip+'-'+ref,clip,stock,a,b,value])
            part('CL','H01-'+pol,'FORCE','SENSE','no connection')
            part('NTC','H01-T','B_H','B_L','10k 1% at 25 C')
            part('BOOT','H01-M','SHELL','HY6','insulated mechanical')
            if pol=='P':part('F','H01-F','FORCE','FUSE_OUT','DC breaking and size open')
            shoulder=131 if z<0 else 114
            L=float(cuts['LOOM-'+pol]['Target_mm'])
            for j,key in enumerate(['F','K','J','V','TH','TL']):
                route=station+'-CL'+pol+str(j)
                span=edges[route]
                target=span['To']
                if key in ('K','J','V'):
                    stock='H01-V' if key=='V' else 'H01-KJ'
                    tap='FORCE' if key=='J' else 'SENSE'
                    for i,(a,b) in enumerate(((tap,key+'_MID'),(key+'_MID',key)),1):
                        part(key+str(i),stock,a,b,'10k 1%' if key=='V' else '4k99 1%')
                if key in ('TH','TL'):
                    part(key,'H01-RT','B_'+key[1],key,'4k99 0.1%')
                if key=='F':
                    pts=[(12,4,0),(48,5,0),(98,22,0),(107,22,0)]
                    desc='jaw to fuse IN, separate tail' if pol=='P' else 'jaw to boot'
                elif key=='J':
                    pts=[(31,9,9.5),(48,9,9.5),(76,15,9),(98,22,0)]
                    desc='force arm pod'
                else:
                    pts=[(31,-9,12.65),(43,-9,12.65),(53,-9,12.65),(76,14,12.65),(76,14,9),(98,22,0)]
                    desc='sense arm pod via flex'
                flex=8 if key in ('K','TH','TL','V') else 0
                if key!='F' or pol=='N':pts.append((shoulder,22,0))
                branch=length(pts)+flex
                # 34 from rear shoulder to abstract mating plane minus a
                # candidate 4 mm contact recess. No cavity assignment.
                tail=30
                lay=math.hypot(1,2*math.pi*.30/16) if key in ('K','J','TH','TL') else 1
                separate=key=='F' and pol=='P'
                leads.append([route,clip,key,span['From'],target,desc,round(branch,3),flex,round(branch,3) if separate else 0,
                    L,round(lay,6),tail,round((0 if separate else branch)+lay*L+tail,3),'OPEN','OPEN'])
            for a,b,lo,hi in [('K','SENSE',9880.2,10079.8),('J','FORCE',9880.2,10079.8),
                ('V','SENSE',19800,20200),('TH','TL',19870.02,20089.98),
                ('K','V',29680.2,30279.8)]:
                trial.append([clip,a,b,lo,hi,'25 C excluding contact, lead and measurement guard bands','','',''])
            for a,b in [('FORCE','SENSE'),('TH','SENSE'),('TH','FORCE'),('TL','SENSE'),('TL','FORCE')]:
                trial.append([clip,a,b,'open','open','unmounted clip. no connection or intentional bond','','',''])
    count=Counter(p[2] for p in items)
    for part,n in count.items():assert n==int(parts[part]['Compact_qty'])
    out('Pod','ID Clip Stock End1 End2 Nominal',items)
    out('Fanouts','Span Clip Core From To Path Breakout_mm Included_flex_mm Separate_jumper_mm Jacket_mm Lay_factor Plug_budget_mm Core_estimate_mm Strip_jaw Strip_plug',leads)
    out('PodTests','Clip PointA PointB Min_ohm Max_ohm Condition Serial Reading Uncertainty',trial)
def process():
    entries=[
      ('HY6','H01-P6 H01-N6','4 + 5 x 0.09 mm2 Cu','6.50 OD','25.679 required packed','crimp both ends / two paired lays / overmold','flex bend cycles, acid, jacket peel and cut-through','L32 and Sections.csv'),
      ('Jaw','H01-P H01-N H01-T H01-F','studied 4 mm2','6 independent circuits','8 flex reserve','supported force and isolated pod','bead bond thickness, proof, insulation and full jaw travel','Rev D 04 to 07'),
      ('Plug','H01-J H01-JT H02-104','RFQ','12 ways and J104 pair','no sharp boot exit','keyed, shrouded and sequential','both sides, cavity map, keeper and shutters','K01'),
      ('Power dock','H02-AP H02-BP H03-BP','25 mm2 each','10 OD trial','50 assumed / fails 9 available','single straight barrel and flex tee','axial load, float forces and 4-wire budget','DM-02 IC-27'),
      ('Signal dock','H02-AS H02-BS H03-BS H04-TS','16 AWG','OD open','straight rear','single barrel, steps to 0.15 mm2 tails','cavity map, plating, low-level dry circuit','DM-02 IC-27'),
      ('Clock','H02-AC H02-BC H03-BC H03-26 H04-C','26 AWG proposal','0.9 OD proposal','4.5 head','front bond and isolated spring','contact pressure, travel, two-way T08 to J1806','S18'),
      ('30S','H05-30','30 AWG Cu','0.60 OD','1.8 fixed','joint overlap per Cuts.csv','land pull and indexed guide','M01'),
      ('30K','SH-LF-02','30 AWG Cu','1.00 OD','6 fixed','continuous overmold and 1.20 tower overlap','20 N tug trial, <=0.5 N terminal trial','SH-LF-02'),
      ('Stamp','H05-M* H05-L*','B32 and B50','film per W01','per Vertices.csv','formed and insulated / end weld open','dielectric, peel, web and heat rise','W01'),
      ('Head','H03-J H03-X','RFQ','rear contact keepout','pending S05 layout','protected bars and separate Kelvin fingers','service rotation, bank covers and fault deflection','I1 Collector'),
      ('Appliance','H06-401 H06-404 H06-405','RFQ','separate power and pairs','pending inlet','both sides and strain back','dead proof, connector coding and touch barriers','I1 and Common.csv'),
      ('Remote','H06-J H06-T','26 AWG trial','OD open','pending header','local NC only','JST suffix, retention, input loss','NTS-450 review'),
      ('Mains','H06-X','site review','segregation open','pending qualified design','lugs, earth and strain relief','bond, dielectric, fault and shock assessment','I1 AC review')]
    for r in entries:
        for k in r[1].split():
            assert any(p.startswith(k.rstrip('*')) for p in parts)
    out('Tooling','Process Scope Conductor Envelope_mm Bend_mm Joint Evidence_needed Basis Supplier_print Strip_mm Tool Die Crimp_height_mm Pull_N Torque_Nm',
        [list(p)+['OPEN']*7 for p in entries])
if __name__=='__main__':cable();process()
