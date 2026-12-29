"""Small unambiguous handoffs for the wire and packing owners."""
from io import StringIO
import sys
from datums import HERE, PITCH_UP, BOOT, BOOT_HEIGHT, BATTERY, boot_point
from boot import feeds,breakout,C,S
from key import cables
import csv


def checkfile(filename,rows,save):
    text=StringIO()
    csv.writer(text,lineterminator='\n').writerows(rows)
    p=HERE/filename
    if save:
        p.write_text(text.getvalue())
    else:
        assert p.read_text()==text.getvalue(),filename


def tables(save=False):
    m,wire,paths=cables()
    checkfile('KeyHarness.csv',[
        ['Net','Crimp','To','Branch','AWG','NominalCut_mm','StripCrimp_mm','StripEnd_mm',
         'ResistorLead_mm','Join','Allowance_mm','State','Wire','Terminal','Tool','JacketRange_mm'],
        *[r+['C3-FLEX-24','43030-0002','63901-8800','1.10..1.30'] for r in wire]],save)
    rows=[['Frame','Role','Ref','Step','R_mm','Angle_deg','X_mm','Y_mm','Z_mm',
           'TX','TY','TZ','Cumulative_mm','State']]
    for name,kind,table in (('Station','reserve',feeds()[1]),('Plug','reserve',breakout()[1]),
                            ('Cap','wire',paths)):
        rows.extend([[name,kind,*r,'HOLD'] for r in table])
    checkfile('Bends.csv',rows,save)
    rows=[['Frame','Point','x','y','z','TX','TY','TZ','Use','State']]
    for i,(y,z) in enumerate(BATTERY):
        ref='JBAT1.'+str(i+1)
        rows.append(['Plug',ref,-43.6,y,-.715,-1,0,0,'OD6.8 composite rear tangent','HOLD'])
        rows.append(['Station',ref,*[round(a,6) for a in boot_point(-43.6,y,-.715)],
                     round(-C,8),0,round(S,8),'Same tangent, mated','HOLD'])
        rows.append(['Plug',ref+' force',-37.40,y,0.,-1,0,0,'OD3.46 core at jacket mouth','HOLD'])
        rows.append(['Plug',ref+' sensor A',-37.40,y+.80,-2.315,-1,0,0,
                     'OD1.30 maximum. Contact 4 or 9','HOLD'])
        rows.append(['Plug',ref+' sensor B',-37.40,y-.80,-2.315,-1,0,0,
                     'OD1.30 maximum. Contact 5 or 10','HOLD'])
    for i,(x,y) in enumerate(((114.15,86.70),(109.8,92.20))):
        rows.append(['Station','X101'+str(i+1),x,y,40.425,0,0,-1,
                     'Virtual boundary in grip. One continuous 10 AWG feed','HOLD'])
    checkfile('Boot.csv',rows,save)
    print('Checked',len(wire),'key leads, battery exits, radius and cut ledgers')


if __name__=='__main__':
    tables('--write' in sys.argv)
