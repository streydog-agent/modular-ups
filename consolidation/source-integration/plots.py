"""KiCad review plates. Vector layer maps only, no drill, assembly or paste files."""
from common import *
import fitz,tempfile,subprocess,shutil
mm=72/25.4
pdf=fitz.open();toc=[]
for name,span,x,y,w,h in [('Power',4,0,0,68,56),('Control',6,100,50,70,106)]:
    layers=['F.Cu']+[f'In{i}.Cu' for i in range(1,span-1)]+['B.Cu']
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/name;shutil.copytree(OUT/name,dest)
        for j,layer in enumerate(layers):
            path=dest/(layer+'.pdf')
            subprocess.run(['kicad-cli','pcb','export','pdf','--mode-single','--layers',layer+',Edge.Cuts',
                 '-o',path,dest/(name+'.kicad_pcb')],cwd=dest,check=True,stdout=subprocess.PIPE)
            pages=fitz.open(path)
            assert len(pages)==1
            W,H=(842,700) if name=='Power' else (648,875)
            clip=fitz.Rect(x*mm,y*mm,(x+w)*mm,(y+h)*mm)
            page=pdf.new_page(width=W,height=H)
            page.draw_rect(fitz.Rect(0,0,W,56),color=None,fill=(.08,.21,.29))
            page.insert_text((25,35),f'{name} R1    /    {layer}    /    {w} x {h} mm',fontname='hebo',fontsize=18,color=(1,1,1))
            page.insert_text((W-165,33),f'{j+1} of {span}   |   REVIEW ONLY',fontname='hebo',fontsize=10,color=(1,.78,.45))
            page.show_pdf_page(fitz.Rect(22,73,W-22,H-45),pages,0,clip=clip)
            page.insert_text((25,H-17),'F.Cu view on all sheets    /    HOLD    /    JP602, R535, R546, R8405 and R8408 open',fontsize=10)
            toc.append([1,name+' '+layer,len(pdf)])
pdf.set_toc(toc);pdf.save(OUT/'Copper.pdf',garbage=4,deflate=True)
print('Review sheets',len(pdf))
