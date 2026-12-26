from plan import HERE, reach
from plate import *
p=Drawing(HERE/'Fixtures.pdf','IE01     /     58')
p.frame('Dock comparison stand and registration','F01   /   05')
p.text(52,686,'TOP VIEW     /     DM-02 at Z0 over F01 support',13,teal,'B')
s=1.61;X=lambda x:142+s*x;Y=lambda y:250+s*y
p.rect(X(-48),Y(-42),344*s,254*s,pale)
p.rect(X(-42),Y(-22),332*s,218*s,white)
for x,w,name in [(0,86,'S1'),(86,86,'S2'),(172,26,'J107')]:
    p.rect(X(x),Y(0),w*s,174*s,pale,teal)
    p.text(X(x+w/2),Y(94),name,10 if w==26 else 16,ink,'B','mid')
    if w==86:
        for i in (10,58):
            for j in (18,132):p.rect(X(x+i),Y(j),18*s,24*s,white,grey)
for x in (86,172):
    p.rect(X(x-8),Y(-35),16*s,242*s,None,orange)
    p.line(X(x),Y(-35),X(x),Y(207),orange)
    for y in (-35,199):p.rect(X(x-8),Y(y),16*s,8*s,teal)
    p.text(X(x),Y(-16),'X'+str(x),10,ink,'B','mid')
p.dim(X(-48),Y(225),344*s,'344')
p.dim(X(-61),Y(-42),254*s,'254',True)
p.text(709,686,'B FACE     /     looking toward −X, +Y right',13,teal,'B')
# Show Y increasing to the right in a view looking along -X.
s=2.23;X=lambda t:726+s*t;Y=lambda t:380+s*t
p.rect(X(0),Y(0),174*s,112*s,pale)
p.rect(X(36),Y(16),102*s,76*s,white,teal)
p.rect(X(41),Y(21),92*s,66*s,pale,teal)
for y in (11,156):
    for z in (16,85):p.rect(X(y),Y(z),7*s,7*s,ink)
for y,z,r in [(23,79,4.2),(151,28,3.4)]:p.dot(X(y),Y(z),r*s,orange)
for i,(y,z) in enumerate([(40,90),(87,90),(134,90),(136,54),(134,18),(87,18),(40,18),(38,54)]):
    p.dot(X(y),Y(z),3,teal,teal)
    p.text(X(y),Y(z)+(10 if i<4 else -16),str(i+1),9,ink,'B','mid')
p.dim(X(0),Y(120),174*s,'174')
p.dim(X(-6),Y(0),112*s,'112',True)
p.text(710,340,'Orange pilots     /     Y23 Z79 and Y151 Z28',12,orange,'B')
p.text(710,310,'D10 starts at Y11 or 156 × Z16 or 85, square 7.',12)
p.text(710,284,'D17 samples 1–8 follow the seated perimeter.',12)
p.note(50,152,'Independent supports','F01 at (−48, −42, −18), thickness 10. DM-02 thickness 8 on top, at (−42, −22, −8). Verify flatness ≤0.05 and loaded foot step ≤0.12.')
p.note(422,152,'Two removable optical bridges','16 × 242 × 8 underside Z126. Pillars 16 × 8 × 134 at Y−35 and 199. Centre on the two seams. Lift clear before article loading.')
p.note(794,152,'Four stops, both diagonals','Compare independent latch and seated flags with the lock still trapped. No sensor, rail or handle load through the contacts.')
p.end()
p.frame('Jaw entry and keeper challenge','F02   /   05')
p.text(52,681,'TOP VIEW     /     J1 centred gauge',13,teal,'B')
s=3.5;X=lambda t:231+s*t;Y=lambda t:465+s*t
p.rect(X(-45),Y(-40),165*s,80*s,pale)
p.rect(X(-20),Y(-3.5),28*s,7*s,white)
for x in (-20,8):p.dot(X(x),Y(0),3.5*s)
p.dot(X(-20),Y(0),12.5*s,pale,grey)
p.rect(X(-3),Y(-14),22*s,28*s,teal)
p.dot(X(8),Y(0),12.5*s,white,orange)
p.dot(X(48),Y(0),10.5*s,white)
for sign in (-1,1):
    p.line(X(0),Y(16*sign),X(48),Y(0),teal,2)
    p.line(X(48),Y(0),X(98),Y(-16*sign),teal,2)
p.text(X(48),Y(-8),'pivot',10,ink,'B','mid')
p.dim(X(-45),Y(46),165*s,'165')
p.dim(X(-49),Y(-40),80*s,'80',True)
p.dim(X(-20),Y(-25),28*s,'28')
p.dim(X(8),Y(26),40*s,'40')
p.text(753,681,'SECTION     /     simulated post through Z0',13,teal,'B')
for z,w,h,c in [(-34,74,8,ink),(-26,22,6,teal),(-20,16,3,ink),(-17,25,34,orange)]:
    p.rect(905-w*2.05,532+z*4.1,w*4.1,h*4.1,c)
p.dim(990,532-17*4.1,34*4.1,'34',True)
p.dim(905-12.5*4.1,625,25*4.1,'Ø25')
p.line(770,532,1056,532,white,1)
p.text(1016,530,'Z0',11)
p.text(752,352,'Slot width 7   /   stud Ø6.7 × 7   /   bed 8',12,grey,'B')
p.text(752,326,'Measure actual X and Y, including guide play.',12)
p.note(50,244,'Three independent stations','Local origins X0, X180 and X360. One Ø25 post centred and two Ø25.5 posts at Y+0.45 and −0.45. Cylinders are challenges only. Actual post limits require profile drawings.')
p.note(422,244,'Keep hands outside the sweep','Trace the approach from X−20 to X8. Monitor both arms about pivot X48. Compare 17°, 18° and 19° per arm only inside approved travel. Stop before fouling. Remove wedge only in an independently approved cold state.')
p.note(794,244,'Unresolved interlocks','The two lines locate the rotation axis only. Inspect both insulated halves, boot, post top and neighbouring pole under a separate guarded fixture. Confirm retention after challenge. No contact-force specification exists.')
p.end()
p.frame('Reach comparator for six leads','F03   /   05')
p.text(52,681,'R01    /    deployed frame, nominal cuts, 560 × 120 × 12 plate at X−90 Y−660 Z−24',13,teal,'B')
s=1.82;X=lambda t:78+s*(t+90);Y=lambda t:382+s*(t+660)
p.rect(X(-90),Y(-660),560*s,120*s,pale)
for r in reach():
    if float(r[2])!=0:continue
    x,y=map(float,r[7:9]); tag=r[0][-1]+r[1]
    p.dot(X(x),Y(y),12.5*s,white,orange if tag[-1]=='P' else ink)
    p.text(X(x),Y(y)-4,tag,11,ink,'B','mid')
    p.text(X(x)+12*(tag=='1P'),Y(-554),f'{x:.3f}   /   {y:.3f}',10,ink,'B','mid')
p.dim(X(-90),Y(-527),560*s,'560')
p.dim(X(-102),Y(-660),120*s,'120',True)
p.text(78,346,'Ø8.2 bore through       /       Ø8 × 11 stem       /       Ø20 × 6 collar       /       Ø25 × 34 post       /       Z−6 to +28',12,ink,'B')
p.note(50,264,'Transfer the correct datum','The jaw datum at local X0 is not the post. Rotate (8, 0) by the specified yaw, then translate to the deployed jaw. Z11 marks the horizontal midplane. Use ReachTargets.csv for the 18 cut cases.')
p.note(422,264,'Interchange control','Use only the nominal six positions on this plate. A different post, yaw, cut or boot needs its own registered gauge. The actual centre must be remeasured after any movement. No socket play credit.')
p.note(794,264,'Route evidence','Capture each three-dimensional jacket axis through the full free path. Check the 25 minimum radius, maximum 6.65 OD and restraint reaction with uncertainty. Quarantine any residual set, lifted keeper or insulation mark.')
p.end()
p.frame('Closed, loaded set with all projections','F04   /   05')
for left,span,other,name in [(83,314.6,282.6,'TOP   /   Y toward rear'),(655,314.6,224.6,'FRONT   /   Z upward')]:
    s=1.37;x=left;y=265
    p.text(x,693,name,13,teal,'B')
    edge=12 if name.startswith('TOP') else 10
    p.rect(x-s*12,y-s*edge,(span+24)*s,(other+edge*2)*s,pale)
    p.rect(x,y,span*s,other*s,white,teal,2)
    p.dim(x,y-31,span*s,'314.60')
    p.dim(x-26,y,other*s,f'{other:.2f}',True)
    p.text(x+span*s/2,y+other*s/2+12,'FREE SPAN',15,teal,'B','mid')
    p.text(x+span*s/2,y+other*s/2-16,'No closure force on sample',12,ink,'D','mid')
p.note(50,179,'Six independent surfaces','Bed and roof 338.6 × 306.6 × 10. Both side cheeks 306.6 × 224.6 × 12. Front and rear cheeks 314.6 × 224.6 × 12. Verify separation after support, bow and temperature.')
p.note(422,179,'Complete packout only','Measure extrema including restored strap, lid, clips, labels and deflection after conditioning. No extra bag, detached hardware, battery or expansion parts. Never press into a smaller volume.')
p.note(794,179,'Numerical test','Add positive uncertainty independently to each largest span. Require all three gauge bounds and a product strictly below 20,000,000 mm³. An empty or incompletely populated replica cannot qualify.')
p.end()
p.frame('Blank mechanical witness card','F05   /   05')
p.text(48,682,'Make a separate controlled copy per trial. Link the digital cards, trace and independent decision.',14,teal,'B')
for i,(a,b) in enumerate([
 ('Entry gate ID and signed scope','Build authority and witness ID'),
 ('Trial ID, repeat and time UTC','Fixture, guards and article serials'),
 ('Design hashes, process and substitutions','Calibration IDs and expiry'),
 ('Zero energy exclusion record','Force, travel, reach and stop limits'),
 ('Reference frame and conditions','Raw filename and SHA-256 record'),
 ('Observed extrema and units','Expanded uncertainty and coverage'),
 ('Abort, deviation or missing data','Quarantine location and key holder'),
 ('Disposition and corrective owner','Re-entry decision and retest IDs'),
 ('Independent witness and date','Controlled signature reference')]):
    y=636-i*61
    p.text(50,y,a,12,ink,'B');p.text(618,y,b,12,ink,'B')
    p.line(50,y-30,563,y-30,grey,.7);p.line(618,y-30,1141,y-30,grey,.7)
p.end();p.finish()
