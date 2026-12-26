"""R1-style vector KiCad plots, front projection. No production fabrication layers."""
from pathlib import Path
import fitz,tempfile,subprocess,shutil,os
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'drawings';OUT.mkdir(exist_ok=True)
mm=72/25.4
for name,x,y,w,h in [('Power',45,40,68,85),('Control',100,50,70,106)]:
    pdf=fitz.open();toc=[]
    layers=['F.Cu']+[f'In{i}.Cu' for i in range(1,5)]+['B.Cu']
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/name;shutil.copytree(ROOT/name,dest)
        env=dict(os.environ,HOME=tmp)
        subprocess.run(['kicad-cli','sch','export','pdf','-o',OUT/(name+'-Schematic.pdf'),dest/(name+'.kicad_sch')],env=env,check=True)
        rev='DP2' if name=='Power' else 'DP1'
        if name=='Power':
            # KiCad's PDF page begins at (0,0). Translate just the plotting copy
            # to include the forward wings and keep the shared datum in CAD.
            script = '''import pcbnew as k
b=k.LoadBoard('Power.kicad_pcb')
v=k.VECTOR2I(45000000,69000000)
for item in [*b.GetDrawings(),*b.GetTracks(),*b.GetFootprints(),*b.Zones()]:
    item.Move(v)
b.BuildConnectivity()
k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard('Power.kicad_pcb',b)
'''
            subprocess.run(['/usr/bin/python3','-B','-c',script],cwd=dest,env=env,check=True)
        for j,layer in enumerate(layers):
            path=dest/(layer+'.pdf')
            subprocess.run(['kicad-cli','pcb','export','pdf','--mode-single','--layers',layer+',Edge.Cuts',
                 '-o',path,dest/(name+'.kicad_pcb')],cwd=dest,env=env,check=True,stdout=subprocess.PIPE)
            pages=fitz.open(path)
            assert len(pages)==1
            W,H=(720,972) if name=='Power' else (648,970)
            clip=fitz.Rect(x*mm-.5,y*mm-.5,(x+w)*mm+.5,(y+h)*mm+.5)
            page=pdf.new_page(width=W,height=H)
            page.draw_rect(fitz.Rect(0,0,W,56),color=None,fill=(.08,.21,.29))
            page.insert_text((25,35),f'{name} {rev}    /    {layer}    /    {w} x {h} mm',fontname='hebo',fontsize=18,color=(1,1,1))
            page.insert_text((W-165,33),f'{j+1} of 6   |   REVIEW ONLY',fontname='hebo',fontsize=10,color=(1,.78,.45))
            page.show_pdf_page(fitz.Rect(22,73,W-22,H-45),pages,0,clip=clip)
            page.insert_text((25,H-17),'Front projection on all sheets    /    HOLD    /    JP602, R535, R546, R8405 and R8408 open',fontsize=10)
            toc.append([1,name+' '+layer,len(pdf)])
    pdf.set_toc(toc);pdf.save(OUT/(name+'-Copper.pdf'),garbage=4,deflate=True)
