"""Independent, deliberately narrow readers for KiCad 9.0.2 X2 and decimal Excellon.
Preserve integer nm until the Excellon rounding step. Do not infer pins from file names.
"""
from collections import Counter
import re

from boards import BOARDS, AUX, copper


def equal(label, observed, expected):
    a, b = Counter(observed), Counter(expected)
    if a != b:
        raise ValueError(f'{label} unexpected {list((a-b).items())[:4]} missing {list((b-a).items())[:4]}')


def functions(n):
    cu = copper(n)
    for i,name in enumerate(cu,1):
        yield name,'Copper,L%d,%s'%(i, 'Top' if i==1 else 'Bot' if i==len(cu) else 'Inr')
    for name in AUX:
        kind = {'Mask':'Soldermask','Paste':'Paste','Silkscreen':'Legend','Cuts':'Profile'}[name.split('.')[1]]
        yield name,kind+','+{'F':'Top','B':'Bot','E':'NP'}[name[0]]


def read_gbr(path, expected, board):
    s = path.read_text()
    assert s.endswith('M02*\n') and '%MOMM*%' in s and '%FSLAX46Y46*%' in s
    assert '%TF.ProjectId,'+board+',' in s
    assert re.findall(r'%TF.FileFunction,([^*]+)\*%',s)==[expected],path
    if not expected.startswith('Profile'):
        polarity = 'Negative' if expected.startswith('Soldermask') else 'Positive'
        assert f'%TF.FilePolarity,{polarity}*%' in s
    apertures = dict(re.findall(r'^%ADD(\d+)([^*]+)\*%', s, re.M))
    ref = pin = net = aperture = ''
    flashes, edges = [], []
    points = lines = 0
    for line in s.split('G04 APERTURE END LIST*')[1].splitlines():
        if line.startswith('%TO.P,'):
            ref,pin = line[6:-2].split(',')[:2]
        elif line.startswith('%TO.N,'):
            net = line[6:-2]
        elif line.startswith('%TO.C,'):
            ref,pin = line[6:-2],''
        elif line.startswith('%TD*'):
            ref = pin = net = ''
        elif line.startswith('D'):
            aperture = apertures[line[1:-1]]
        elif line.startswith('X'):
            xy = re.fullmatch(r'X(-?\d+)Y(-?\d+)(?:I-?\d+J-?\d+)?D0([123])\*',line)
            assert xy,(path,line)
            x,y,action = map(int,xy.groups())
            y = -y
            if action==3:
                assert aperture
                flashes.append((ref,pin,net,x,y,aperture))
            if action==1:
                lines+=1
                if expected.startswith('Profile'):
                    edges.append(tuple(sorted((prev,(x,y)))))
            prev = (x,y)
            points+=1
            if expected.startswith('Paste'):
                assert action==3 and ref and aperture.startswith(('RoundRect,','R,'))
        elif expected.startswith('Paste'):
            assert line in ('','M02*'),(path,line)
    if expected.startswith('Copper'):
        assert points
    if expected.startswith('Profile'):
        x,y,w,h = [v*1000000 for v in BOARDS[board][2:6]]
        p = [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
        equal('outline',edges,[tuple(sorted(edge)) for edge in zip(p,p[1:]+p[:1])])
        assert not flashes
    return flashes,lines


def stencil(flash):
    ref,pin,net,x,y,aperture = flash
    kind,params = aperture.split(',')
    values = [round(float(i)*1e6) for i in params.split('X')]
    if kind=='RoundRect':
        r,*corners,rot = values
        assert rot==0
        w,h = [max(corners[j::2])-min(corners[j::2])+2*r for j in [0,1]]
    else:
        assert kind=='R'
        w,h = values
    return ref,x,y,w,h


def read_nc(p, func):
    data = p.read_text()
    assert data.startswith('M48\n') and data.endswith('M30\n')
    assert 'TF.FileFunction,'+func+'\n' in data and '\nMETRIC\n' in data and '\nG90\n' in data
    tools = {t:round(float(d)*1000) for t,d in re.findall(r'^T(\d+)C([\d.]+)',data,re.M)}
    result = []
    tool = None
    for line in data.split('\n%\n')[1].splitlines():
        if line.startswith('T'):
            tool = line[1:]
        elif line.startswith('X'):
            xy = re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)',line)
            assert xy and tool in tools
            result.append((func,tools[tool],*[round(sign*float(v)*1000) for v,sign in zip(xy.groups(),[1,-1])]))
        else:
            assert line in ('G90','G05','M30'),line
    return result


def read_cam(directory,n):
    layers = {f"{n}-{layer.replace('.','_')}.gbr":(layer,func) for layer,func in functions(n)}
    equal('layer set', [p.name for p in directory.glob('*.gbr')], layers.keys())
    drill = {f'{n}-PTH.drl':f'Plated,1,{len(copper(n))},PTH',
             f'{n}-NPTH.drl':f'NonPlated,1,{len(copper(n))},NPTH'}
    if n=='Control':
        drill.update({'Control-front-in2.drl':'Plated,1,3,Blind','Control-in3-back.drl':'Plated,4,6,Blind'})
    equal('drill set', [p.name for p in directory.glob('*.drl')], drill.keys())
    plots, hits, index = {}, [], []
    for file,(layer,func) in layers.items():
        flashes,lines = read_gbr(directory/file,func,n)
        plots[layer] = flashes
        index.append((file,func,len(flashes),lines,'','HOLD'))
    for file,func in drill.items():
        records = read_nc(directory/file,func)
        hits.extend(records)
        index.append((file,func,'','',len(records),'HOLD'))
    return plots,hits,index
