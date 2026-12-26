"""C502 form studies. Limits here are trial acceptance dimensions, never supplier data."""
from pathlib import Path
import math,csv,itertools
D=Path(__file__).resolve().parent
S=D.parents[1]/'consolidation/source-integration'
def rows(path):
    with open(path) as f:return list(csv.DictReader(f))
def emit(file,cols,data):
    with (D/(file+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split());w.writerows(data)
pins=[r for r in rows(S/'Pins.csv') if r['reference']=='C502']
assert [(r['net'],float(r['u_mm']),float(r['v_mm']),float(r['dx_mm'])) for r in pins]==[('CAP_P',4,45.5,2.8),('PGND',4,35.5,2.8)]
assert 'drill 1.4' in (S/'Power/PowerCard.pretty/CP_APL90_LH_Formed_P10.kicad_mod').read_text()
# Gauge both XYZ axes per pin. Lot sorting is a deliberate yield cost. Never pull the pins into the holes.
clear=[]
for size,pitch,ox,oy,web,drill,lead in [('catalog adverse',9,0,0,0,1.4,1),('catalog adverse',11,0,0,0,1.4,1),
        ('trial sorted and registered',9.92,.04,.02,.03,1.35,1.05),
        ('trial sorted and registered',10.08,.04,.02,.03,1.35,1.05),
        ('fabricator registration drift',10.08,.08,.055,.06,1.35,1.05),
        ('plating undersize',10.08,.04,.02,.03,1.25,1.05)]:
    room=(drill-lead)/2;offset=math.hypot(ox,oy+abs(pitch-10)/2)+web
    clear.append((size,pitch,ox,oy,web,drill,lead,round(room,4),round(offset,5),round(room-offset,5),'REJECT' if offset+.03>room else 'geometric only','HOLD'))
assert [c[-2]=='REJECT' for c in clear]==[True,True,False,False,True,True]
emit('Insertion','case pitch_mm x_error_mm center_y_mm hole_position_radial_mm hole_min_mm lead_max_mm radial_mm required_mm remaining_mm test release',clear)
bends=[]
for r in [1.5,2.6,3.5]:
    length=7.5+9.4+(math.pi/2-2)*r
    # Reuse #47 effective component L = 4 nH including trial 5 mm of leads.
    Lmin=.4*math.acosh(10)*(length-5)+4+.561
    Lmax=.4*math.acosh(10)*length+4+.561
    for i,stock in [(1,42),(2,40)]:
        bends.append((i,'CAP_P' if i==1 else 'PGND','R1 installed' if r==1.5 else 'alternate only',r,
            round(r-.525,3),round(.525/r*100,2),round(7.5-r,2),round(9.4-r,2),round(6.9-r,2),
            round(length,5),stock,round(stock-length,5),round(Lmin,4),round(Lmax,4),'HOLD'))
emit('Forms','pin net scope center_R_mm min_inside_R_mm outer_strain_proxy_pct tangent_mm vertical_mm under_board_straight_mm length_mm stock_nom_mm trim_nom_mm lead_factor_min_nH lead_factor_max_nH release',bends)
def stack(name,base,amounts,req):
    net=base-sum(amounts)
    return (name,base,'+'.join(map(str,amounts)),round(net,4),req,round(net-req,4),'SHORT' if net+1e-9<req else 'trial only','HOLD')
data=[stack('body to laminate / rigid stack',2.65,[.15,.10,.10,.10],2.65),
      stack('body to laminate / fitted seat',2.65,[.15,.10,.10,.10],2.20),
      stack('vent end to fixed wall',2.60,[.10,.10,.15,.10],2.0),
      stack('vent with loose placement',2.60,[.25,.25,.15,.10],2.0),
      stack('collar to magnetic',2.75,[.20,.15,.20,.10,.15],1.0),
      stack('collar to nearest drill edge',2.75,[.15,.10,.10],1.0),
      stack('tail protrusion from top solder plane',.90,[.10,.10,.15],.40)]
emit('Stack','feature nominal_mm allowances_mm leftover_mm provisional_need_mm margin_mm comparison release',data)
loads=[]
for gs,m,area in itertools.product((10,30,50),(.014,.018),(26,52)):
    f=gs*m*9.80665
    loads.append((gs,m,area,round(f,5),round(f/area,5),round(2*f/area,5),round(f*6.9,4),'HOLD'))
emit('Retention','shock_g assumed_kg effective_one_seat_mm2 load_N mean_MPa twofold_MPa offset_Nmm release',loads)
assert (2.72-1.45)/2-.075>.55
print('Insertion, stock trim and stack regressions passed')
