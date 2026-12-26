"""Summarize the electrical review with vector excerpts of the generated KiCad sheet."""
import io, fitz
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
D=Path(__file__).resolve().parent
for name,weight in [('L','Regular'),('B','Bold')]:
    pdfmetrics.registerFont(TTFont(name,str(next(Path('/usr/share/fonts').rglob('LiberationSans-'+weight+'.ttf')))))
stream=io.BytesIO()
w,h=612,792
c=Canvas(stream,pagesize=(w,h))
ink='#142e40'
green='#006e66'
warn='#97351d'
gray='#465b6b'
def line(x,y,s,size=10,weight='L',color=ink):
    assert x+pdfmetrics.stringWidth(s,weight,size)<w-26,(s,x)
    c.setFillColor(HexColor(color));c.setFont(weight,size);c.drawString(x,h-y,s)
def text(y,s,sz=10.6,gap=14):
    for i,t in enumerate(s.split('\n')):line(36,y+gap*i,t,sz)
def bar(x,y,a,b,fill):
    c.setFillColor(HexColor(fill));c.rect(x,h-y-b,a,b,fill=1,stroke=0)
def title(n,s):
    line(36,31,'MODULAR UPS     /     CONTROL C                                     POWER ELECTRONICS',9,'B',green)
    line(495,31,'REVIEW HOLD',9,'B',warn)
    bar(36,41,540,1,green)
    line(36,76,s,23,'B')
    bar(36,750,540,.65,gray)
    line(36,770,'OFFLINE ENGINEERING STUDY     /     NO FABRICATION OR POWER',8.5,'B',gray)
    line(518,770,'C    /    0'+str(n),9,'B',green)
def section(y,s):line(36,y,s,13,'B',green)
title(1,'How much current can one module carry?')
text(100,'The installed continuous limits remain unmeasured. The design now measures battery, boost and\nbranch current separately. The 240 W goal is evaluated at the output of each source.',11.6,16)
section(148,'Evidence from the power path')
rows=[
('Battery posts','13.95 A nominal','U401 timed breaker pickup. Some loads bypass its shunt.\nThe actual jaw, fuse, cable and disconnect need hot tests.'),
('Boost, 90 kHz','8.89 to 10.44 A','Estimated capacitor boundary, unsorted versus matched.\nThe 100 kHz estimates are 9.48 A and 11.13 A.'),
('Output branch','10 A fuse class','J104 is rated 12 A and K501 is rated 15 A resistive.\nThe hot holder, wiring, contacts and pulse limits are open.'),
('Control B','4.63 A RMS','Earliest modeled RMS pickup on the earlier board.\nIts power circuit could also trip at about 220 W.')]
for i,(a,b,s) in enumerate(rows):
    y=162+i*45
    bar(36,y,540,43,'#edf4f5' if i%2==0 else '#f6f8f9')
    line(45,y+25,a,10,'B');line(143,y+25,b,10.2,'B',green)
    for j,t in enumerate(s.split('\n')):line(260,y+17+13*j,t,10)
section(372,'What it takes to reach 240 W')
text(393,'At 48 V the branch must deliver 5 A mean. At 46 V it must deliver 5.22 A mean. Input calculations\nbelow use 88% net efficiency and the loaded battery voltage. Add auxiliary current for total draw.')
for i,(v,r) in enumerate([(18,15.15),(24,11.36),(28,9.74),(31.5,8.66)]):
    y=461+29*i
    line(37,y,str(v)+' V',10.7,'B')
    bar(92,y-10,24*r,11,'#ba643c' if r>10.445 else '#167b77')
    line(482,y,f'{r:.2f} A',10,'B')
bar(92+24*10.445,438,1,121,ink)
line(218,433,'10.44 A   /   paired capacitors at 90 kHz',9,'B')
text(579,'The vertical line shows the estimated capacitor limit across duty cycles. Below that line, the winding,\ncopper, connections and protection circuits still need testing under load.',10)
section(628,'What changed on Control C')
text(649,'The voltage step and fixed power comparator are gone. Independent guard circuits feed the latch.\nA programmable pack trip can lower the ceiling for a specific battery. No pack is qualified yet.\nThe two-board station passes the nominal fit check. The external shunt and new leads remain open.')
bar(36,699,540,37,'#fbefe9')
line(45,715,'Keep JP602 and the four trip-setting resistors open.',10,'B',warn)
line(45,729,'Select thresholds only from verified current, ripple, temperature and interruption measurements.',9.8,'L',warn)
c.showPage()
title(2,'Where the new limits act')
text(100,'The following blocks come from the routed Control C schematic. Use the net names to trace the\nconnections in KiCad. The following sheets show the external shunt wiring and the complete board.')
section(151,'01    Total current and the pack command')
text(171,'R8400 senses all admitted loads at the battery. U8401 provides 100 mV/A. U8402 sets a separate\npack threshold at PACK_SET. U531 compares it with POST_AVG. A disconnect must stop residual loads.')
section(363,'02    Independent protection')
text(384,'U8211 retains the direct boost peak trip. Its second channel now monitors total battery draw. U8403\nchecks filtered boost current. U530 and U536 supervise output peak and true RMS on the full sheet.')
section(607,'03    Programmed battery limits')
text(630,'USE_QUALIFIED accepts the lesser of the verified hardware and battery limits. USER_LIMIT adds an\noptional lower total-current limit. A zero setting requires complete isolation. Every change requires\na new cold session and independently verified readback.')
text(688,'In the synthetic 7 A example the host calculation allows 6.1 A boost before the independent trip.\nComparator and timing uncertainty reduce the tested request to 4.762 A. The model rejects 4.763 A.\nAn abrupt load step can still exceed the limit before the filtered circuit responds.',10.1)
c.showPage()
c.save()
packet=fitz.open(stream=stream.getvalue(),filetype='pdf')
p=packet[1]
k=72/25.4
full=fitz.open(D/'Control.pdf')
for x,y,a,b,X,Y,W in [(23,748,259,64,36,208,540),(549,748,259,64,310,421,266),(286,748,259,64,310,509,266),(620,508,193,112,36,421,266)]:
    crop=fitz.Rect((x-1)*k,(y-1)*k,(x+a+1)*k,(y+b+1)*k)
    p.show_pdf_page(fitz.Rect(X,Y,X+W,Y+W*crop.height/crop.width),full,0,clip=crop)
packet.insert_pdf(fitz.open(D/'Wiring.pdf'))
packet.insert_pdf(full)
packet.set_toc([[1,s,i+1] for i,s in enumerate(['Current limits','Circuit changes','External Kelvin wiring','Control C schematic'])])
packet.set_metadata({'title':'Modular UPS • Control C current review'})
packet.save(D/'Current-review.pdf',garbage=4,deflate=True)
