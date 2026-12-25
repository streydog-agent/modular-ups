"""Pack a standalone interactive WebGL2 review. Source coordinates quantized to 1/32 mm for display only."""
from pathlib import Path
import numpy as np, json,base64,zlib,os
os.chdir(Path(__file__).resolve().parents[1])
data=bytearray();meta=[]
for state in ['Packed','Deployed','Upgrade']:
    m=json.load(open('build/'+state+'_mesh.json'))
    if state!='Packed':
        for v in m['meshes']:
            n=v['label']
            if state=='Deployed' and v['group']=='Source1' and n.startswith(('J180','F501','F1101','J104','K501','L501','C502','C503','C504','M18','M12','HV_LOCAL','Q502','Q503','D503','D504')):
                v['group']='SourceCore'
            if v['group'] not in ['Upgrade','Head']:continue
            if any(q in n for q in ['C2101','Upgrade bank','J405','J406','Pole temperature','S05','Protected sections','Brake and independent']):v['group']+='Core'
    for g in dict.fromkeys(v['group'] for v in m['meshes']):
        if state=='Upgrade' and g not in ('Upgrade','UpgradeCore'):continue
        if state=='Deployed' and g in ('Source2','Source3'):continue
        boxes=[];start=len(data)//10
        for v in m['meshes']:
            if v['group']!=g:continue
            xyz=np.array(v['xyz'])[np.array(v['tri'])].reshape(-1,3)
            assert np.max(np.abs(xyz)) < 1024
            colors=np.frombuffer(bytes.fromhex(m['palette'][v['color']]) + b'\xff',dtype='u1')
            rows=np.empty((len(xyz),10),dtype='u1')
            rows[:,:6]=np.rint(xyz*32).astype('<i2').view('u1')
            rows[:,6:]=colors
            data.extend(rows.tobytes());boxes.append(v['bounds'])
        meta.append([state,g,start,len(data)//10-start,list(np.min(boxes,0)[:3])+list(np.max(boxes,0)[3:])])
txt=Path('source/template.html').read_text().replace('__META__',json.dumps(meta)).replace('__DATA__',base64.b64encode(zlib.compress(data,5)).decode())
Path('review/L32_viewer.html').write_text(txt)
print(len(data)//30,'triangles,',len(txt),'HTML bytes')
