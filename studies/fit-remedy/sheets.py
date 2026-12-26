"""FM01 drawing sheets, separate from all K01 and P01 documents."""
from data import *
from plate import *
doc=Drawing(HERE/'Review.pdf','FM01    /    Interface and fit')
def draw(name,x,y,w,h):
    doc.c.drawImage(str(HERE/'views'/(name+'.png')),x,y,w,h,preserveAspectRatio=True,anchor='c')
def notes(heading,a,b):
    doc.frame(heading,a,'Separate engineering alternative')
    doc.text(46,686,b,13,teal,'B')
notes('Where the extra components would go','01    /    05','Transit view    •    all 1,964 current body envelopes    •    replacement switches at the key')
draw('Loose',44,211,554,445)
draw('Stow',609,211,540,445)
doc.note(46,195,'336 with proposed locations','Teal marks 334 assigned bodies. Two proof contacts sit in the keyed cassette. Proposed leadframes, partitions and substrates still need detail, as do joints, wires and barriers.')
doc.note(420,195,'1,010 in the correct housing only','Amber bodies use available spaces without respecting all circuit boundaries. These locations are for storage only. The CAD omits their interconnects, isolation, clips and cooling.')
doc.note(794,195,'618 outside their functional unit','Red bodies must leave their storage locations. The right view adds one upper harness and the appliance for context. Hidden shelves, case and cables still count in the fit check.')
doc.end()
notes('Compact-only M3501 and two proof targets','02    /    05','Exploded along X    •    remove H04-side J406 shutter and shroud proxies only    •    H10 stays closed')
draw('Key',44,304,565,357)
doc.text(653,636,'BACK OF BLANK     /     Y right, Z upward',12,ink,'B')
X=lambda y:689+(y-220)*9.7
Y=lambda z:355+(z-36)*9.7
doc.rect(X(220),Y(36),388,232.8,pale)
for y in (223,257):
    doc.dot(X(y),Y(48),2.2*9.7,white)
    doc.dot(X(y),Y(48),1.4*9.7,pale)
for y,z,w,d in [(224,50,4,3),(248,41,6,2)]:
    doc.rect(X(y),Y(z),w*9.7,d*9.7,teal)
for y,z,name in [(229,42,'A'),(250,54,'B')]:
    doc.dot(X(y),Y(z),1.6*9.7,orange,orange)
    doc.text(X(y),Y(z)-4,name,12,white,'B','mid')
doc.dim(X(220),608,388,'40')
doc.dim(672,Y(36),232.8,'24',True)
doc.text(656,313,'Retainer Y223 and 257 at Z48     /     two Ø2.8 holes',11,ink,'B')
doc.note(46,254,'Closed backing and asymmetric guides','Back X−78 to −77, 44 × 30 at Y217 Z33. Guide X−82.4 to −78. Proposed insulating blank 40 × 24 × 1.6. Rear ribs at Y224 Z50 and Y248 Z41 are 4 × 3 and 6 × 2, projecting 3. Nominal side gap 0.20.')
doc.note(420,254,'Independent spring returns needed','Bosses Ø3.2 project 1.4 at Y229 Z42 and Y250 Z54. Seated dry-switch RFQs 2.5 × 11 × 8. Verify independent opening before release. Flat counterbores Ø4.4 × 0.7. Thread, locking and seals remain open.')
doc.note(794,254,'No approval by flags alone','Reversed and Y+0.55 entries foul at 2.5 gap. Normal approach clears in the sampled positions. A duplicate or two falsely high channels can mimic seating. Independent key custody, trapping and defeat tests are required.')
doc.end()
notes('Functional positions in the open row','03    /    05','Cutaway    •    controller at left of S1    •    two source PCBs each remain in K01    •    power assemblies hidden')
draw('Row',44,317,1103,354)
doc.note(46,272,'A09 appliance bay','The blue shelf, protected outlet body and 48 more boxes use the original guard volume. The aperture stays closed. The parked travel tray at far left is separate from the operating row.')
doc.note(420,272,'Head collector','Three central positions align F2101, R2101 and R2102 with their existing allowances. Two compact-key switches sit on J406. No change to the stop, dead-check caps or bank vent. The brake and bias hardware remain open.')
doc.note(794,272,'Three stations at 86 pitch','Each teal group proposes two isolated jaw acquisition carriers and two fuse envelopes. Moving the remaining 387 items per source into working locations is still required. Keep the fan path, exits and wire reserves clear.')
doc.end()
notes('Two independent package proposals','04    /    05','Separated for viewing    •    estimated body geometry only    •    no wire, thermal or dielectric acceptance')
draw('Jaws',44,272,525,387);draw('Bay',598,272,548,387)
doc.note(46,229,'Jaw carriers    /    46 items per side','Each station uses the M02/M03 space at X10–40, Y19–39, Z16.6–79.6. Add 86 per station. The continuous 1 mm divider leaves 14.5 per side. No conductive support across the two channels. Raw sensing still needs a location.',500)
doc.note(609,229,'A09    /    49 items per inverter','Preserve a 2.5 outer skin. Place the outlet axis at X−356.5 Z60. Two relays lie beneath. Six isolated functional blocks take three rear layers. The meter substrate lifts for this view. The independent physical protective paths, air, plug reach and creepage are unresolved.',500)
doc.end()
notes('Keeping the functions beside their hosts','05    /    05','Separate raised-base candidate    •    fails the compact volume and gauge    •    no 20 L product claim')
draw('Base',44,320,650,340)
doc.text(724,633,'REFERENCE UPPER DIMENSIONS',12,teal,'B')
for i,(tag,value) in enumerate([('FM01 nominal','19.578338 L'),('Independent stack','19.810666 L'),('Stack + U + 20 K','19.916245 L'),('Stack + U + 40 K','fails gauge'),('Raised carrier nominal','26.526625 L')]):
    y=588-49*i
    doc.text(725,y,tag,13,ink);doc.text(1135,y,value,15,orange if i>2 else teal,'B','right')
    doc.line(724,y-12,1135,y-12,pale,1.5)
doc.note(46,265,'Remove the loose arrangement','Use the 336-position alternate only. Put the remaining 1,628 envelopes in four divided bases. Teal indicates front bays, amber rear. The plate above each base is hidden. No battery or expansion hardware included.')
doc.note(420,265,'79 extra height','Common 73 clear plus 6 for plates and setbacks, preserving 86 pitch. Replacing the transit storage with this study gives 313 × 281 × 301.6 nominal. Raised feet, support and revised cable paths remain open.')
doc.note(794,265,'Critical redesign needed','The 35% allowance is a geometric sensitivity. A usable design must keep local fuses, shunts, brake, sensing and cutoff paths near the protected nodes and retain installed cooling. No unrelated storage location can serve this role.')
doc.end();doc.finish()
