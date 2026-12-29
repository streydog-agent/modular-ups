"""Dimensioned job cards from the native solids. Run with details.py --views output."""
from paper import *
from collections import Counter
from math import dist

TITLES=[
    'Travel locks and inverter tongue','End and station bridges','Rail bodies and captive keeper',
    'Far side, passive cap and load interface','Shutter pair and upper support',
    'Front beam and service bits','Battery inlet and cable comb','Operator carrier and pressure arms',
    'Fuse supports, fan clip and front bridge','Uprights, driver grip and hinge foot',
    'Harness seats and detachable plug','Release tool and side grips',
    'Pressure shoe and stop supports','Threaded seats and contact adapter',
    'Clock interfaces, pilot and index pins','Pillars, hinge axle and blind ends',
    'Lock pin stack and role adjuster','Adjusters, service screw and switch insert',
    'Switch inserts by grip length','Switch inserts and hinge parts',
    'Fuse trim and lid retention','Inlet closure and insulating washers',
    'Pilot, reset and end-role control','Fuse and start controls',
    'Card step, shutters and captive barrels','Start spring, lead shield and split grips',
    'Pressure sleeve, fixed shield and cable comb','Cartridge pods and thermal backing',
    'Fan restraint, resistor glands and air probe','Sensor beds, operator shield and captive nut',
    'Reduced heads, double-ended stud and fine screws']

# Each entry describes the actual exemplar in Jobs.csv. Identical copies
# are listed in Copies.csv. Form, alloy, use and test remain job-specific.
CHECKS={
    1:'One front tongue. Keep on A in travel. Check the S90072 witness on A without the inverter present.',
    2:'Long rear tongue. Confirm the S9404 stroke after transfer to the inverter joint.',
    3:'Two extra Ø4.50 seats on the left extension for the detachable Load lock. Preserve the relieved edge.',
    4:'Short travel bridge. Confirm clearance to S9404 and reject it as the deployed rear lock.',
    5:'One tongue, opposite hand to MP-001. Test the S90071 contact with the end cap on S03.',
    6:'Rear tongue towards station. Confirm the S9405 witness and clearance to both role cams.',
    7:'Two front tongues. Test both station front levers independently against the common bridge.',
    8:'Two rear tongues. Test both rear levers. Check that no mounting boss touches a moving key.',
    9:'Receiver face. Match the two guide bores independently. Fit the Ø4.50 washer and 0.60 cheek before closing the switch pocket.',
    10:'Gauge both power shells under the keeper. Seat flush and verify spring contact travel before harness loading.',
    11:'Leave both power ways blind and every proof contact open. Check against A and detached INVguard.',
    12:'Keep the stop block relief and the 0.40 latch cheek. Gauge the C502 vent with the two short DIN 84 heads seated.',
    13:'Retain both B power shells. Check dielectric walls, true keying and release clearance at full shutter travel.',
    14:'Keep both high-current faces blank. Jig clock, two roles and end termination independently. Match to ST-09.',
    15:'Mount on the dock. Gauge all underside bush seats and two clock axes before fixing. Verify the low clip at Z58.977 in assembly.',
    16:'Keep the load key plate on the underside in travel. Check M2.5 seats at station Y136 and 154. Test paired guard fit.',
    17:'B and inverter side. Retain with the shutter pin. Match the opposite blade on the receiving web and test full isolation.',
    18:'A side, opposite hand. Confirm free sweep to 5.30 and seating on each matched web. Keep the dielectric overlap.',
    19:'Machine slot and tapped lock seat in one datum setup. Support rear ear at Z82.20. Gauge swept latch and harness access.',
    20:'Keep access to both end threads. Match rear panel before final gauging. Maintain clearance to the lower fan clip.',
    21:'Rear opposite hand. Match both end threads and the panel. Reject encroachment on the exhaust slots.',
    22:'Tie the front carrier stack before placement. Gauge all engaged lengths and end clearance at the two edge posts.',
    23:'Grind the fine end to 2.75 × 0.43. Hold relief for 1.50 before the thicker shank. Test the smallest guard recess.',
    24:'Gauge on the fuse and cover slots. Retain both bits in one grip. Proof against the maximum qualified drive torque.',
    25:'All boot features use the 15° axis. Gauge asymmetric guide, battery contacts, rear keeper and thermal latch without force.',
    26:'Retain the thin stem between the power bodies. A Ø2.50 nib acts on the upper pad. Check return and latch engagement.',
    27:'Two insulated hooks. M2 × 0.40. Place the stainless tongues from above before loading C502. Protect the case vent.',
    28:'Bolt rail before closing either half insert. Preserve the 31 registered wire axes and the arm relief over the doubler.',
    29:'Use the common bore datum for the two buttons and pilot boss. Verify shoulder depth before grading either piston.',
    30:'One hinge ear. Confirm hinge skew using the mating lug and pin. Remove burrs from the leaf seat.',
    31:'Pair of flush M2 seats. Use a measured shim over TS9413. The tongue must remain within the inner wall.',
    32:'Short post. Check thread depth and two-piece clamp clearance. Keep the FEC saddle accessible from the wiring side.',
    33:'Long post with offset flange. Keep the tab clear of the power lead gland. Do not substitute MP-032.',
    34:'Back half of the four-way clip. Preserve both shoulder lands. Verify the soft insert against actual fan wire diameter.',
    35:'Front support includes one latch seat. Fit with the stop removed. Check anti-rotation and access from the rail side.',
    36:'Match front left panel and roof seats. Retain the pocket clear of every switch mounting screw.',
    37:'Short front right post. Match roof and panel from measured faces. Check stop pan edges before final seating.',
    38:'Fit between the two tool bits. Gauge drive depth and reaction flats with both ends installed. Keep a nonconductive grip.',
    39:'Fixture weld the hinge lug before finishing the FEC plate. Use a mandrel to preserve both hinge axes.',
    40:'Gauge Micro-Fit backstop, narrow rib and the two reduced-head M1.6 screws before loading the housing.',
    41:'Plug axes. Keep guide relief and the two captive ear faces. Clear both service tips at full 6.10 lift.',
    42:'Match to MP-041 without cable squeeze at the thermal fork. Preserve the full heel relief. Inspect the withdrawal path.',
    43:'Barrel support inside fuse pod. Keep securing screws flush. Gauge handed location before moulding.',
    44:'Mate to MP-047. Match both force-wire bushes by diameter lot and proof pull without loading the circuit lands.',
    45:'Use only a dielectric article. Check the Ø2.50 nib on the boot pad and the opposite ramp on each joint release.',
    46:'Keep both role stems independent. Fit to the measured microswitch datum before selecting either travel disc.',
    47:'Fix saddle before closing the strain strap. Test the paired bores and the lowered harness exit at both lead angles.',
    48:'Fit the Ø0.70 cross pin only after inserting the service key. Stake the ends. Confirm retained travel and tip clearance.',
    49:'Check 0.10 bond to the spreader. Avoid copper contact. Measure installed height and inspect the full bearing patch.',
    50:'Fit the stop pan to the post before the wired contact body. Keep the X and Z seating faces square.',
    51:'Seat the WET hanger on the underside only. Check separation to the moving stop mechanism and both screw entries.',
    52:'Maintain shoulder contact with the sensor tab. The Ø3.62 pilot must stop 0.30 above the bed. Grade each occupied seat.',
    53:'M2.5 × 0.45. Provide 4.50 usable depth from the lower face. Load M2.5 × 6 through 2.00 enters 4.00 nominal.',
    54:'M3 × 0.50 from the base of the Ø3.55 × 4.80 counterbore. Hold flush to the top shoulder. Check release travel.',
    55:'Lap one disc to each measured switch. Never stack discs. Reject an end cam with no common operating and release window.',
    56:'Turn and plate as a separate target adapter. Check the solder cup and contact land after finishing. Protect the target face.',
    57:'Clock spring adapter. Gauge the bore on actual P70 stock and inspect the solder cup. Keep heat out of the spring.',
    58:'One keyed token. M6 × 0.75. Verify Ø1.70 pin travel and witness the seated position on S02 only.',
    59:'Large index Ø5.50. Keep distinct from the Ø4.50 mate. Confirm insertion depth and reject a reversed receiver.',
    60:'Small index Ø4.50. Gauge shoulder depth in the carrier and check both bearings against the larger guide.',
    61:'AF5.40 × 35.75 high. M2.5 male at base, M2.5 tapped 6.20 envelope at top. Check thread lengths separately.',
    62:'Ø1.25 pin. Inspect after staking. Confirm free movement through the entire 162.5° swing and no loose pin end.',
    63:'M1.6 × 0.35. Trial fit with the split retainer. Gauge the slot using the 0.43 blade. Leave both blind wells intact.',
    64:'Flush front blank at X0. Seat flange against the back wall and bond. The two positions carry no conductors.',
    65:'M2 × 0.40. Fit a captive stem and clip in each ear. Keep both installed axes vertical in station coordinates.',
    66:'Ø0.90 pilot into the Ø0.91 bore. Set the insulated tip against the measured lever. Verify release before bonding.',
    67:'Tapped lock-seat insert. M2 × 0.40. Check captive tip travel. Protect the two independent switch levers.',
    68:'M3 × 0.50. Check cam adjustment through the available gauge range then secure at final setting.',
    69:'M3 × 0.50. Keep the central insulating nose independent of the screw slot. Lock only after grading under load.',
    70:'Check the nose with its paired disc, cam and stop. Reject side contact or permanent lever overtravel.',
    71:'M3 × 0.50 captive service screw. Preserve the reduced neck and trapping collar. Test the driver at maximum extension.',
    79:'Rivet to the supported leaf before fitting the hinge pin. Verify full bearing and smooth head recess.',
    80:'Stake collar at the leaf stop after fitting the spring washer. Confirm the screw remains captive at full withdrawal.',
    81:'Maintain Ø19.85 insulating opening. Seat with a controlled panel bond. Keep the fuse handle and flange free.',
    82:'Stake the Ø2.20 spigot in the 90° seat. Test pull, actuator height and full release against S9408.',
    83:'M3 × 0.50. Blind bore for the insulating nose. Recheck remaining head and shank section after modification.',
    84:'Insulating nose with a retained pilot. Grade against S9406 at the measured lid stack. Check after locking the stem.',
    85:'M2 × 0.40 captive inlet cover screw. Gauge 2.65 lift and steady tip at Z80.05. Both boot proofs must remain open.',
    86:'Ø2.75 clearance. Confirm isolation from both copper and metal foot. Control thickness under clamp load.',
    87:'Ø2.66 clearance. Check 0.25 installed thickness and full bearing. Keep free from burrs and trapped chips.',
    88:'Use on U9652. Ø3.30 clearance. Keep the total stack below board to 2.50 nominal and check insulation after torque.',
    89:'M6 × 0.75. Two blanks only. Verify that member feedback remains true on S01 and S03 with no pilot nose.',
    90:'M6 × 0.75 through. Check 3.20 depth, insert retention and visible seating after torque. Lock clear of the switch.',
    91:'Fit the reset cap. Set after measuring switch height. Check the spring at full stroke and lock the adjusted piston.',
    92:'Shoulder stop for the end role. Use a measured disc at each position. No direct load on the plunger after hard stop.',
    93:'M3 × 0.50. Bond in the panel seat without thread contamination. Verify captive cover closure.',
    94:'M4 × 0.50 with 2.30 active length. Insert the cross pin after installation. Check the service tip in both positions.',
    95:'Keep reset and start colours distinct. Lock each cap to its graded stem. Verify side clearance and spring return.',
    96:'Gauge the start stroke separately. Set after measuring switch height. Check spring clearance and lock the piston.',
    97:'Check the 5.55 step and the bearing face against the board stack. M2 below and M2.5 above. Gauge thread transition.',
    98:'Install both blades, then upset the top of the Ø1.20 pin with Ø2 base. Confirm independent travel without a loose pin end.',
    99:'M2 × 0.40. Square flange registers on the lug. Grade neck for no more than 0.04 compression. Check end clearance.',
    100:'Wind Ø0.15 wire. Gauge the installed profile on the reset stem. Test preload, travel, solid height and return force.',
    101:'Wind Ø0.24 wire. Gauge the start stack independently. Do not interchange springs. Inspect both end seats.',
    102:'Two blind wells and a thermal recess. Verify M1.6 retention at both extremes. Check all dielectric walls after moulding.',
    103:'First cable bush half. Installed Ø3.4544. Select relaxed bore on wire lot. Check grip at full bolt load.',
    104:'Opposite half. Match the parting face to MP-103. Check lips, full wire bearing and separation to both solder joints.',
    105:'Grade to the measured C502 case. Keep the upper 10 mm vent reservation clear. Verify TS9414 bearing.',
    106:'Detached inlet guard. Gauge the two wells and confirm both proof switches open even with both short screws seated.',
    107:'Fit one side only. Verify the 31 routed jacket diameters and edge support before the mating half is loaded.',
    108:'Pair against MP-107. Adjust free bore to cable lot. Prove retention and dielectric integrity without jacket damage.',
    109:'Mould integral lead bell. Gauge the Ø2.4892 installed opening. Keep each of four exits in the handed lead path.',
    110:'FH1101. Preserve the deep low exit and the two anchored bars. Confirm actual nut clock before loading.',
    111:'FH501. Preserve the near pod geometry. Keep anchors and glands separate. Verify both withdrawal axes.',
    112:'Fit against the insulated barrel. Select heel to 0.325 at loaded centre. Keep the switch bed over its target.',
    113:'Grade the soft opposing half to four measured jackets. Proof pull after conditioning, including both unused tails.',
    114:'First resistor gland. Keep the two leads clear of panel edges. Inspect loaded relief at the bend.',
    115:'Second resistor gland. Keep the different undercut. Check the fit on the matching insulated termination.',
    116:'Seat behind the inlet grille. Leave the thermistor exposed to air. Verify strain, conduction bias and self-heating.',
    117:'Grade under the P2 housing rib. Check the assembled 0.68 reaction thickness and transfer before closing its keeper.',
    118:'Seat on the floor bond. Maintain 0.35 to Control. Check pressure and verify that both contact faces remain accessible.',
    119:'Match to the measured FEC barrel. Check the loaded thermal contact footprint. Protect all wiring from flash.',
}
for i in range(72,79):
    CHECKS[i]='M2 × 0.40. Flange toward switch. Check grip and effective thread separately. Qualify spin and axial load in the actual carrier.'
for q in rows('Fittings'):
    if q['BuyOrMake'] not in ('Make','Select'):continue
    for j in rows('Jobs'):
        if q['Part']==j['Part']:
            CHECKS[int(j['Job'][3:])]=q['ISOThread']+'   /   '+q['Drive']+'. '+q['Instruction']
CHECKS[121]='M3 × 0.50. Slot 0.80 wide × 0.70 deep as drawn. This drive supersedes the model recess. Head height 1.45. Gauge 8.00 to tip.'
assert set(CHECKS)==set(range(1,125))

JOBS={int(q['Job'][3:]):q for q in rows('Jobs')}
SURF=by('Surfaces','Job')
TAPS=by('Threads','Job')
RAW={q['Job']:q for q in rows('Blanks')}


def dimensions(b,g,x,y,d):
    lx,ly,lz=d
    sc=min(77/(lx+ly),65/(ly+lz))
    u=x+18+(77-(lx+ly)*sc)*.5
    v=y+17+(65-(ly+lz)*sc)*.5
    q=u+lx*sc+12
    h=v+lz*sc+12
    for name,a,c in (('Front',u,v),('Side',q,v),('Plan',u,h)):b.edge(g[name],a,c,sc)
    def span(cx,L):
        b.dim(cx,v,cx+L*sc,v,None,v-5.8)
        b.text(cx+L*sc*.5,v-10.1,val(L,4),8.3,'Mono',PETROL,'center')
    span(u,lx)
    span(q,ly)
    b.dim(u,v,u,v+lz*sc,val(lz,4),u-6.,True,8.3)
    b.line(x+113,y+5,x+113,y+101,LINE,.18)
    b.view(g['Axon'],x+157,y+75,30,26,True)


def detail(b,i,k,data):
    j=JOBS[k]
    ref=j['Job']
    x=14+200*(i%2)
    y=140-123*(i//2)
    qty=j['Process'].upper()+'     /     KIT '+j['QtyStationKit']+'     DOCK '+j['QtyLoadDock']
    b.register(x,y,192,ref,j['Part'],qty)
    dimensions(b,data[ref],x,y,[float(j['D'+a]) for a in 'XYZ'])
    a=x+117.3
    b.note(a,y+99,'Finished part')
    b.wrap(a,y+93,38,j['Material'],9.5,font='Bold')
    b.text(a,y+77,'V CAD   '+val(j['Volume_mm3'],2)+' mm³',8.1,'Plain',GREY,limit=39)
    b.line(a,y+72,x+188,y+72,LINE,.16)
    instance=j['Assembly']+' / '+j['Instance']
    b.text(a,y+66,instance,8.9,'Bold',DEEP,limit=70.5)
    b.text(a,y+60.5,'O   '+'   '.join(val(j[t+'0'],4) for t in 'XYZ'),8.6,'Mono',BLUE,limit=70.5)
    raw=RAW[ref]
    text='Blank   '+raw['Form']
    if raw['Unit']=='mm':text+=' × '+raw['PerPiece']+' long'
    if j['Process']=='mould':text='Mould   /   conditioned size'
    b.text(a,y+55,text,8.5,'Plain',GREY,limit=70.5)
    end=b.wrap(a,y+47.2,70.5,CHECKS[k],9.1,4.3)
    assert end>y+23.,(k,end-y)
    # Print threaded diameters first. Use the compact remaining lines for
    # one representative complete cylindrical face and axial length.
    taps=Counter((t['ISO'],t['Fit_trial']) for t in TAPS[ref])
    left=[f'{n} × {t} {fit}' for (t,fit),n in taps.items()]
    lines=['   '.join(left[i:i+2]) for i in range(0,len(left),2)]
    seen=set(t['Face'] for t in TAPS[ref])
    for f in SURF[ref]:
        if len(lines)>=2:break
        if f['Face'] in seen or f['Profile']!='Cyl' or float(f['Arc_deg'])<359.95:continue
        p,q=([float(f[n+t]) for t in 'XYZ'] for n in 'AB')
        dc='ID' if f['Side']=='Inside' else 'OD'
        axis=''.join(k for k,u,v in zip('XYZ',p,q,strict=True) if abs(u-v)>.0001)
        lines.append(f"F{f['Face']}  {dc} {val(f['DA'],4)}   {axis} span {val(dist(p,q),4)}")
    for n,t in enumerate(lines):
        b.text(a,y+18.6-n*4.7,t,8.15,'Mono',BLUE,limit=70.8)
    label='Surfaces.csv   /   '+str(len(SURF[ref]))+' faces' if SURF[ref] else 'Use indexed solid for freeform surfaces'
    if taps:label+='    •    Threads.csv'
    b.text(a,y+5.3,label,7.85,'Bold',PETROL)


def book(path):
    data=getviews(path)
    b=Sheets('Machining','Station  /  Machine shop and moulding','MP')
    for m,title in enumerate(TITLES):
        b.heading(title,'Plan X / Y above front X / Z.   Right view Y / Z.   O is the low XYZ corner in the named assembly.   Dashed edges are hidden.   Axonometric view has its own scale.',
                  'INSTALLATION GEOMETRY     /     REVIEW ONLY')
        for i in range(4):detail(b,i,4*m+i+1,data)
        b.end('Millimetres   /   Do not scale   /   Major diameters show tap envelopes   /   Jobs.csv and Copies.csv identify parts   /   See Materials.csv and Fittings.csv')
    assert b.num==31
    b.close()


if __name__=='__main__':book(Path(sys.argv[1]))
