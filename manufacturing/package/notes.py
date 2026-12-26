"""Typeset #25 stops and optionally prepend them to an external review copy of BT01."""
import argparse, csv, hashlib
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

root=Path(__file__).resolve().parents[2]
notes=root/'manufacturing/package/Review-notes.pdf'
book=root/'manufacturing/build-test/Bench.pdf'
source=root/'reviews/prototype/Corrections.md'
W,H=A4
INK='#193945';RED='#973413';BAND='#122E3A';GREEN='#006B6A';PALE='#EAF1F1';WHITE='#FFFFFF'

def build():
    for key,weight in [('B','Bold'),('R','Regular')]:
        pdfmetrics.registerFont(TTFont(key,'/usr/share/fonts/truetype/open-sans/OpenSans-'+weight+'.ttf'))
    c=canvas.Canvas(str(notes),pagesize=A4,pageCompression=1,invariant=True)
    c.setTitle('Review corrections before BT01 and P01 | PK01')
    c.setAuthor('Modular UPS · Release engineering')
    c.setSubject(hashlib.sha256(b''.join((source.parent/k).read_bytes() for k in ('Corrections.md','Stops.csv','GateStops.csv','PacketStops.csv'))).hexdigest())
    def paint(y,h,color):
        c.setFillColor(colors.HexColor(color));c.rect(0,H-y-h,W,h,stroke=0,fill=1)
    def text(x,y,s,z,font='R',color=INK):
        c.setFont(font,z);c.setFillColor(colors.HexColor(color))
        if x+pdfmetrics.stringWidth(s,font,z)>W-27: raise ValueError(s)
        c.drawString(x,H-y,s)
    def start(n,title):
        paint(0,91,BAND)
        text(32,29,'MODULAR UPS    /    PK01    /    REVIEW CORRECTIONS     '+n,9,'B','#8FE2D2')
        text(32,68,title,22,'B',WHITE)
        paint(790,52,PALE)
        text(32,811,'HOLD    /    0 UNITS    /    0 J    /    NO HARDWARE, PROGRAMMING OR POWER',9,'B',RED)
        text(32,828,'Read N1 to N6 before the original 53-page BT01. Use the printed BT01 page numbers.',9)
    def body(y,s,weight='R',color=INK,size=11.3):
        for line in simpleSplit(s,weight,size,W-67):
            text(33,y,line,size,weight,color)
            y+=16.4
        return y+7
    paragraphs=source.read_text(encoding='utf8').strip().split('\n\n')
    start('N1',paragraphs[0].removeprefix('# '))
    y=114
    for block in paragraphs[1:]:
        if block.startswith('## '):
            text(33,y+5,block[3:],13,'B',GREEN)
            y+=25
        else:
            y=body(y,block.replace('**',''),'B' if block.startswith('**') else 'R',RED if block.startswith('**') else INK)
    if y>777: raise ValueError(y)
    text(33,779,'Review source    /    reviews/prototype/Corrections.md    /    unsigned',8.5,'B',GREEN)
    c.showPage()
    start('N2','Account for every inhibited function')
    y=body(117,'The compact review has 61 separate exclusion checks. A planned absence is an obligation to verify. Unplaced I1 circuits have no valid physical inspection evidence.','B',RED)
    for title,s in [
        ('26 open sites on the routed boards','At each of S01, S02 and S03, omit JP602, R535, R546, R8405 and R8408 on Control. Omit R2627, R2628, R3120, R3121, R3122, R3123, R3220, R3221, R3222 and R3223 on Supervisor. Omit R2504 on Carrier. The I1 list repeats the same R2504. Count it once.'),
        ('4 additional named I1 barriers','Keep JP401 open at each source between LV_IN and BOOST_IN. Omit R5016 in the head brake between BR_DRV and BR_GATE. These four checks and the 26 above form manufacturing/package/Omissions.csv.'),
        ('30 further I1 links and one omitted interface','Per source, omit Front R90170, Station R90177, R90179, R90181 and R90182, plus Disconnect R90188, R90190 and R90198. At the head, omit Collector R90001 and R90006, Guardian R90086, R90087, R90100 and R90101. U90067 is absent. Assume no serial copper, geometry or J403 leads. See manufacturing/package/AdditionalDNP.csv.'),
        ('Preserve the population boundary','An R0 instrument mask covers its ten open sites only. A single R1 source has five Control links, JP401 and eight further station links. No other mask inherits compact approval. Service stock has no electrical population. Expansion and every changed coupon require separate mask reconciliation. Keep U90067 excluded.'),
        ('Verify separately before any physical work','G03 must name the exact lot, serial, population and process. G04 covers dry inspection only. Any isolated electrical evidence needs a separate fixture decision and record. Keep original forms blank. A drawing, empty site, measured resistance or signal label alone cannot establish safe isolation.'),
        ('Keep the manufacturing hold','Power R1 has a via at (5.55, 23.05) mm that overlaps the J7822 mask opening. A normal Supervisor R0 refill changes two inner copper layers. Keep the submitted copper frozen. L01 trial changes still need layout and process review. See studies/library-transfer/.')]:
        text(33,y+9,title,12.3,'B',GREEN)
        y=body(y+28,s)
    if y>796:raise ValueError(y)
    c.showPage()
    def read(name):
        with (source.parent/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
    def row_text(x,y,w,s,font='R',size=10.2):
        parts=simpleSplit(s,font,size,w)
        for j,part in enumerate(parts):text(x,y+j*13.5,part,size,font)
        return 13.5*len(parts)
    steps=read('Stops.csv')
    for idx,title in [(0,'Lot, boards and source hardware'),(1,'Enclosures, dock and transit')]:
        start('N'+str(idx+3),title)
        body(117,'Assembly review stops     /     BT01 sheets A%02d to A%02d     /     see reviews/prototype/Stops.csv'%(idx*10+1,idx*10+10),'B',RED,10.5)
        for j,item in enumerate(steps[idx*10:idx*10+10]):
            y=151+j*62
            paint(y-17,.8,'#D0DDDF')
            text(32,y,item['card'],11.5,'B',GREEN)
            text(32,y+17,item['owner'],8.6)
            text(110,y,item['lookup'],9.4,'B',GREEN)
            h=row_text(110,y+16,W-145,item['intervention'],size=9.9)
            if h>40.5:raise ValueError(item['card'])
        c.showPage()
    start('N5','Separate decisions for each gate')
    body(117,'Read alongside BT01 pp. 2 to 7     /     reviews/prototype/GateStops.csv','B',RED,10.5)
    for j,item in enumerate(read('GateStops.csv')):
        y=151+j*37.4
        paint(y-14,.8,'#D0DDDF')
        text(32,y,item['gate'],10.3,'B',GREEN if item['gate']!='G15' else RED)
        if row_text(85,y,W-120,item['intervention'])>27:raise ValueError(item['gate'])
    c.showPage()
    start('N6','What each supplier draft lacks')
    body(117,'No packets have been issued. Read reviews/prototype/PacketStops.csv before P01.','B',RED,10.5)
    for j,item in enumerate(read('PacketStops.csv')):
        y=149+j*45
        paint(y-14,.8,'#D0DDDF')
        text(32,y,item['packet'],10.3,'B',GREEN)
        text(32,y+14,item['owner'],8.5)
        if row_text(196,y,W-230,item['corrective_evidence'])>27:raise ValueError(item['packet'])
    c.showPage()
    c.save()
def combine(destination):
    from pypdf import PdfReader, PdfWriter
    dest=destination.resolve()
    if dest.is_relative_to(root):raise ValueError('choose an output outside the checkout')
    w=PdfWriter()
    w.append(notes,outline_item='Read first · N1 to N6')
    w.append(book,outline_item='BT01 · original printed page numbers')
    w.add_metadata({'/Title':'Modular UPS | PK01 review notes and BT01 assembly evidence | HOLD'})
    w.write(dest)
    original=PdfReader(book)
    combined=PdfReader(dest)
    assert len(original.pages)==53 and len(combined.pages)==59
    for i,page in enumerate(original.pages):
        if page.get_contents().get_data()!=combined.pages[i+6].get_contents().get_data():
            raise ValueError('BT01 differs on printed page '+str(i+1))
    print('Six review pages plus 53 original BT01 page streams checked.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--combined',type=Path)
    args=p.parse_args()
    if args.combined:
        combine(args.combined)
    else:
        build()
