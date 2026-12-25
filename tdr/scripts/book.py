"""Export review tables to one filtered workbook. Run from tdr."""
import csv, textwrap, re
import xlsxwriter as xw
from collect import rows
w=xw.Workbook('L3_register.xlsx',{'strings_to_urls':False,'strings_to_formulas':False})
navy='#103046';teal='#006B6F';pale='#F1F6F7'
def style(**kw):return w.add_format({'font_name':'Calibri','font_size':11,'font_color':navy,'valign':'vcenter','indent':1,'text_wrap':True}|kw)
hero=style(font_size=17,bold=True,bg_color=navy,font_color='#FFFFFF')
hint=style(font_size=10,bg_color='#DDF2EF',font_color=teal)
head=style(bold=True,bg_color=teal,font_color='white')
link=style(bold=True,underline=1,font_color=teal,bg_color=pale)
warn=style(bold=True,bg_color='#FCE6DA',font_color='#893417')
edit=style(bg_color='#EBF1FF',font_color='#174ABD')
fm={(j,p):style(bg_color=pale if p else 'white',bold=j==0,font_color=teal if j==0 else navy,num_format='#,##0.0000' if j==2 else 'General') for j in range(3) for p in [0,1]}
def prep(s,t,end,sub):
    s.hide_gridlines(2);s.set_zoom(80);s.set_row(0,38);s.set_row(1,38)
    s.merge_range(0,0,0,end,t,hero)
    s.merge_range(1,0,1,end,sub,hint);s.set_row(2,10)
    s.set_landscape();s.set_paper(8);s.fit_to_pages(1,0);s.repeat_rows(0,3)
    s.set_margins(.3,.3,.47,.46);s.set_tab_color(teal)
    s.set_footer('&LL3.01    /    PRELIMINARY REVIEW&R&A     •     &P / &N')
index=w.add_worksheet('Start')
nav=[]
def table(name,file,widths,note,nums=()):
    s=w.add_worksheet(name)
    vals=list(csv.reader(open(file+'.csv')))
    cols=vals.pop(0)
    assert len(cols)==len(widths),(name,cols)
    prep(s,'L3   /   '+name,len(cols)-1,note)
    s.set_row(3,49);s.freeze_panes(4,1)
    for j,k in enumerate(widths):
        s.set_column(j,j,k)
        s.write(3,j,cols[j],head)
    for r,line in enumerate(vals,4):
        n=1
        for j,v in enumerate(line):
            n=max(n,len(textwrap.wrap(v,width=max(5,int(widths[j]*.85)-3))))
            k=0 if j==0 else 1
            if j in nums and re.fullmatch('-?[0-9]+(?:[.][0-9]+)?',v):
                v=float(v)
                if v.is_integer():v=int(v)
                else:k=2
            sty=warn if v in ['P0','HOLD','Conflict'] else edit if name=='Actions' and j>=8 else fm[k,r%2]
            s.write(r,j,v,sty)
        s.set_row(r,max(28,min(n*16+10,400)))
    s.autofilter(3,0,len(vals)+3,len(cols)-1)
    if name=='Actions':
        s.data_validation(4,8,len(vals)+3,8,{'validate':'list','source':['OPEN','IN REVIEW','RETEST','CLOSED']})
        s.conditional_format(4,8,len(vals)+3,8,{'type':'formula','criteria':'=AND(I5="CLOSED",OR(J5="",K5=""))','format':warn})
    nav.append((name,len(vals),note))
table('Actions','decisions/Actions',[10,11,18,26,43,56,32,24,16,32,25],'Blue fields are editable. Record evidence and approval before marking CLOSED. Orange closure fields lack records.')
table('Findings','decisions/Findings',[13,21,12,30,55,49,58,20],'Individual findings. Filter by discipline or priority. See Actions for the chair’s disposition.')
table('Votes','decisions/Votes',[14,26,30,19,63,68],'Each reviewer judged a design freeze. No vote authorizes hardware.')
table('Chair checks','decisions/Checks',[14,37,18,12,64],'Independent calculations. Each scenario has its own bounds. No hardware test is implied.',[2])
table('Source order','decisions/Order_check',[25,19,20,18,22,22,19,28],'All 91 placements of two L sources at 0.40 mΩ per segment and head. 1 means the modeled ceiling reaches 1,500 W. No transfer proof.',range(1,8))
table('Cable crossing','decisions/Self_clearance',[13,29]+[17]*10,'Negative gap means an overlap. Measurements are computed in FreeCAD on separate subpaths of the same cable.',range(2,12))
table('Coil option','decisions/Coil_option',[22,12,28,27,28,25],'Exploratory route only. The code uses −1 for the red positive lead and +1 for the black negative lead. OD = 6.5 mm.',range(1,6))
table('Dock offset','decisions/Approach_offset',[17,18,19,19,18,18],'FreeCAD interference volumes at hypothetical lateral shifts. Rigid parked latches and straight axial motion. Real float, capture and motion remain open.',range(6))
table('Requirements','brief/Requirements',[11,51,26,43,18,25,12,53],'L3 targets and inherited Rev D requirements. Test identifiers point to Verification.')
table('Changes','brief/Changes',[10,15,49,52,52],'Proposed deviations and assumptions require explicit disposition.')
table('Risks','brief/Risks',[11,15,12,50,12,55,39],'P0 blocks the affected commitment. P1 requires closure before the indicated later gate.')
table('FMEA','brief/FMEA',[9,15,39,40,41,48,16,17],'Failure modes, effects and proposed controls. No validated protection or numeric risk scores.')
table('Verification','brief/Verification',[10,10,22,18,21,25,47,73,17,14],'V01–V38 retain the Rev D criteria. L01–L06 address L3. All are open. Phase is a planning assignment.')
table('Critical BOM','brief/BOM',[10,25,36,18,36,29,54],'Sizes in mm. Distinguish part dimensions from CAD reservations. No order approval.')
table('Reference BOM','brief/Reference_BOM',[13,15,41,20,14,16,18,19,14],'Logical references. Occurrences describe the baseline three-source hierarchy before omissions.',[6])
table('Geometry','brief/Envelope',[16,16,57,13,15,15,15],'Axis-aligned CAD feature extents in mm, including placeholders and grouped solids.',range(3,7))
table('Heat','brief/Heat',[20,16,15,16,18,21,66],'P × (1/η − 1). 30 K rise is illustrative. Stage and AC rows describe separate assumptions.',range(1,6))
table('Joint','brief/Joint',[19,20,26,18,22],'I²R for one pole. Paired segment values must be assessed separately.',range(5))
table('Energy','brief/Energy',[14,15,15,15,16,19,51],'Ideal bus energy between limits at constant net power. No timing margin is established.',range(5))
table('Power','../chain/review/budget_power',[24]+[21]*20,'H represents the 24 V example and L the 12 V example. Dash means empty. Values are conditional.',range(1,21))
table('Lengths','../chain/review/budget_span',[14]+[21]*8,'Joined row in mm. Add room for leads, cooling and service. Choose one inverter.',range(9))
table('Legacy issues','../verification/issues',[10,23,22,24,22,49,57,25,18],'D.01 holds remain applicable pending an approved L3 delta review.')
prep(index,'L3   /   Technical review register',3,'Architecture freeze on hold. Open a sheet using the links below. Filter the header row on each sheet. Snapshot 2607cd4.')
for j,size in enumerate([28,13,49,53]):index.set_column(j,j,size)
index.freeze_panes(4,0)
index.write_row(3,0,['Worksheet','Rows','Purpose and limits',''],head)
for i,(name,n,note) in enumerate(nav,4):
    index.write_url(i,0,"internal:'"+name+"'!A1",link,name)
    index.write(i,1,n,fm[1,i%2])
    index.merge_range(i,2,i,3,note,fm[1,i%2])
    index.set_row(i,34)
i=len(nav)+5
index.set_row(i,30)
index.write(i,0,'Recorded closures',head)
index.write_formula(i,1,'=COUNTIF(Actions!I5:I'+str(nav[0][1]+4)+',"CLOSED")',warn,0)
index.merge_range(i,2,i,3,'A recorded closure requires evidence and approval. The count alone cannot release a design.',hint)
w.close()
