"""Symmetric 6-layer layout sensitivity in millimetres. Verify JLC lay-up."""
COPPER=(.035,.0175,.0175,.0175,.0175,.035)
INSULATOR=(.150,.460,.210,.460,.150)
MASK=.015
LAYERS=('F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu')


def sheet_spacing():
    return [round(g+(a+b)/2,6) for a,b,g in zip(COPPER,COPPER[1:],INSULATOR)]


def stackup():
    assert abs(sum(COPPER)+sum(INSULATOR)+2*MASK-1.6)<1e-6
    sections=[]
    def layer(name,description,**fields):
        body=''.join(f' ({key} {value})' for key,value in fields.items())
        sections.append(f'(layer "{name}" (type "{description}"){body})')
    layer('F.SilkS','Top Silk Screen',color='"White"')
    layer('F.Paste','Top Solder Paste')
    layer('F.Mask','Top Solder Mask',thickness=MASK,color='"Green"')
    for i,name in enumerate(LAYERS):
        if i:
            layer(f'dielectric {i}','prepreg' if i%2 else 'core',
                  thickness=INSULATOR[i-1],material='"FR4"',
                  epsilon_r=4.1 if i%2 else 4.4,loss_tangent=.02)
        layer(name,'copper',thickness=COPPER[i])
    layer('B.Mask','Bottom Solder Mask',thickness=MASK,color='"Green"')
    layer('B.Paste','Bottom Solder Paste')
    layer('B.SilkS','Bottom Silk Screen',color='"White"')
    sections+=['(copper_finish "ENIG")','(dielectric_constraints no)']
    return '(stackup\n\t\t\t'+'\n\t\t\t'.join(sections)+'\n\t\t)'


def inject(path):
    board=path.read_text()
    assert '(stackup' not in board and board.count('(setup\n')==1
    path.write_text(board.replace('(setup\n','(setup\n\t\t'+stackup()+'\n'))


def verify(path):
    import re
    text=path.read_text()
    assert '(stackup' in text and '(copper_finish "ENIG")' in text
    stack=text.split('(stackup',1)[1].split('(pad_to_mask_clearance',1)[0]
    layers={}
    for name,body in re.findall(r'\(layer "([^"]+)"\s*(.+?)(?=\(layer |\(copper_finish )',stack,re.S):
        t=re.search(r'\(thickness ([\d.]+)\)',body)
        if t:
            layers[name]=float(t.group(1))
    assert len(layers)==13 and abs(sum(layers.values())-1.6)<1e-6
    assert tuple(layers[n] for n in LAYERS)==COPPER
    assert tuple(layers[f'dielectric {i}'] for i in range(1,6))==INSULATOR
    assert layers['F.Mask']==layers['B.Mask']==MASK
