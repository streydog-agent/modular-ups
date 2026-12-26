"""M01 scalar screening calculations. No measured material or connector allowables."""
from core import *

def run():
    g=P['pilot_clearance']
    err=2*(P['guide_location']+P['guide_radius'])
    loaded=g-err-P['support_error']
    travel=P['pilot_land']-1.50
    shoulder=.35
    delta=2*(P['stop_tolerance']+P['land_tolerance'])
    stroke=P['gasket_free']+P['gasket_tolerance']-(2-delta-P['axial_wear'])
    rows=[
        ('loaded pilot capture',g,err+P['support_error'],loaded,'radial mm'),
        ('pilot plus 0.2 support step',g,err+.20,g-err-.20,'radial mm'),
        ('pilot straight before nose',travel,.05+.05+2*.03,travel-.16,'axial mm'),
        ('shoulder clearance',shoulder,.05+.05+.06+.04,shoulder-.20,'axial mm'),
        ('nose to B field',.27,.05+.05+.06+.04,.27-.20,'axial mm'),
        ('pilot end to wall',.75,.05+.05+.06+.04,.75-.20,'axial mm'),
        ('needed signed connector float',0,g+err+P['pilot_wear']+2*.05,-(g+err+P['pilot_wear']+2*.05),'each radial direction mm'),
        ('available draw travel',P['latch_pull'],stroke+.1,P['latch_pull']-stroke-.1,'axial mm'),
        ('early opening proof',P['latch_lost_motion'],.1+.1,P['latch_lost_motion']-.2,'handle-equivalent mm'),
        ('carrier rear slot spare',1,.10+.10+.62,1-.82,'radial mm'),
        ('22 rear plus tee occupied',30,12,18,'axial total mm for two transitions'),
        ('assumed 25 sq mm lead radius',9,5*10,9-50,'if turned before tee mm'),
        ('Supervisor side bend',5,3*.8+.4+.2,5-3*.8-.4-.2,'lateral mm'),
        ('S18 jacket tolerance',.05,.05+.03,-.03,'radial mm'),
        ('Supervisor lid clearance at full height',99-89.6-7.5,.2+.16+.1+.15,1.39,'axial mm'),
        ('bank OD to neighbour',.5,2*.15,.2,'transverse mm'),
        ('bank OD to rear panel',.25,.10+.15,0,'transverse mm'),
        ('C502 vent to wall beyond reserved path',.60,.10+.10+.20,.20,'axial mm'),
        ('M2 clearance centre margin',.20,.05+.05+.025,.075,'radial mm'),
        ('top frame thread spare',6.50,8.10-(4.90-2.25),1.05,'engagement spare mm'),
        ('base frame thread spare',6.50,8.10-(3.90-2.25),.05,'engagement spare mm'),
        ('driver to front fan inlet',17.5-11,1.95,4.55,'lateral mm')]
    output(D/'Stacks.csv','check available demand residual units status',[[label,*[round(x,4) for x in [a,b,r]],u,'HOLD'] for label,a,b,r,u in rows])
    shop=D.parent/'housing-process'
    table=[]
    for t in [4,2.4]:
        for force in (50,250):
            # 20 mm wide simply supported strip across 42 mm. No credit for plate action.
            L=42;E=69000;b=20;I=b*t**3/12
            table.append([t,force,round(1.5*force*L/b/t**2,3),round(force*L**3/(48*E*I),5),round(t**3/64,3),'HOLD'])
    output(shop/'Floor.csv','web_mm assumed_load_N max_stress_MPa deflection_mm relative_stiffness release',table)
    therm=[]
    for n,t,k,area in [('head pocket web',2.4,167,42*79),('source full pad',1,3,15*25),('source limited tab',1,3,10*12),('source spreader',5,167,15*25)]:
        therm.append([n,t,k,area,round(t*1000/(k*area),6),'HOLD'])
    output(shop/'Thermal.csv','layer thickness_mm assumed_W_mK area_mm2 one_dimensional_K_W release',therm)
    output(D/'Proof.csv','state left_loop right_loop seat lock permit reason',[
        ['0 isolated',0,0,0,0,0,'service proof before access'],['1 pilots',0,0,0,0,0,'no closure'],['2 captured',0,0,0,0,0,'contact travel unverified'],
        ['3 seated',0,0,1,0,0,'no proof'],['4 one latch',1,0,1,0,0,'reject'],['5 both',1,1,1,0,0,'secondary not proved'],
        ['6 captive',1,1,1,1,0,'only eligible for separate electrical supervision'],['7 release challenge',0,0,1,1,0,'proof must open before any separation']])

if __name__=='__main__':run()
