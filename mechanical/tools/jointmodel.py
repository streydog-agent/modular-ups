"""Native parametric inspection model and STEP correspondence for the dock."""
from dataclasses import replace

from assemble import App, V, bounds
from loom import X,Y,Z
from jointparts import INDEX, Interface
from slider import commutation
import inlet
import through


def groups(p):
    if p.unit in ('CoverA','CoverB'):
        return ('Plain transit guards',(0,1.95,0))
    if p.family=='Return':
        return ('Station • J104.2 return',(.32,0,0))
    if p.unit=='Tail':
        return ('Passive end cap',(1.75,0,0))
    if p.unit=='Inverter':
        return ('Inverter cradle',(-2.95,0,0))
    if p.key.startswith('DC_'):
        return ('Controller • inverter port',(-1.5,0,0))
    if p.unit=='Head':
        if p.family in ('Metal followers','Moving poles','Operating key',
                        'Witness drive','Rolling leads'):
            return ('Controller • starter',(-.96,0,0))
        return ('Controller • J9106',(-.96,0,0))
    if p.key.startswith('JB_'):
        return ('Station • J9105B',(.48,0,0))
    if p.family in ('Station starter','Station switches'):
        return ('Station • J9671',(.32,0,0))
    return ('Station • J9105A',(.32,0,0))


def master(create):
    out=[]
    for unit,side,t in (('Head','B',V()),('Source1','A',V()),('Source1','B',V()),
                        ('Tail','A',V(INDEX.pitch,0,0)),('CoverA','B',V(0,206,0)),
                        ('CoverB','A',V(32,206,0))):
        j=create(unit,side,paired=(unit=='Source1' and side=='A'))
        out += [replace(p,shape=p.shape.translated(t)) for p in j.mounted().values()]
    out += list(inlet.faces(1)[0].values())
    out += through.return_set()[0]
    cap,_,_=through.cap()
    out += [replace(p,shape=p.shape.translated(V(INDEX.pitch,0,0))) for p in cap.values()]
    return out


def primitive(doc,p):
    """Variable guide-cord, switch and flex dimensions in the model tree."""
    k=p.key
    x,y,z,u,v,w=bounds(p.shape)
    if ((k.startswith('JA_S96') and k.endswith('Nose')) or
        (k.startswith('JB_Braid') and k.endswith(('Mobile','Fixed')))):
        o=doc.addObject('Part::Box','Flex')
        o.Length=u-x
        o.Width=v-y
        o.Height=w-z
        o.Placement=App.Placement(V(x,y,z),App.Rotation())
        return o
    if k.startswith(('JB_Line','JB_Rope','JB_Coil')):
        o=doc.addObject('Part::Cylinder','Travel')
        direction=X if k.startswith('JB_Line') else Y
        o.Height=u-x if direction==X else v-y
        off=V(x,(y+v)/2,(z+w)/2) if direction==X else V((x+u)/2,y,(z+w)/2)
        o.Radius=(w-z)/2
        o.Placement=App.Placement(off,App.Rotation(Z,direction))
        return o


def parameters(doc,sheet,objects):
    # One editable axial stroke drives contact seating, then lost motion.
    # A second, independent input proves the shutters before the DC studs.
    for n,name,value in (
        (3,'START input, 0–13.10 mm','0 mm'),
        (4,'Carriage displacement','=B3 < 11.4 mm ? B3 : 11.4 mm'),
        (5,'Pilot overrun','=B3 - B4'),
        (6,'J401 input, 0–9.65 mm','0 mm'),
        (7,'Shutter stroke','=B6 < 6.15 mm ? B6 : 6.15 mm'),
        (8,'Stud advance','=B6 - B7'),
        (9,'Case pitch','86 mm'),
        (10,'Guide engagement at stop','12.15 mm'),
        (11,'Free face seal','3.02 mm'),
        (12,'Seated in groove','2.40 mm')):
        sheet.set('A'+str(n),name)
        sheet.set('B'+str(n),value)
    sheet.setStyle('A3:B3','bold','add')
    sheet.setStyle('A6:B6','bold','add')
    sheet.setColumnWidth('B',125)
    doc.recompute()
    for uid,o in objects.items():
        _,k=uid.split('/')
        def motion(axis,delta):
            c=getattr(o.Placement.Base,axis)
            o.setExpression('Placement.Base.'+axis,f'{c:.9f} mm + ({delta})')
        if k.startswith(('JB_Movable','JB_Pull1','JB_Pull2','JB_Yoke','JB_Barrel')):
            motion('x','Review.B4')
        elif k.startswith('JB_Home'):
            motion('x','-Review.B4')
        elif k=='JB_Trip':
            motion('x','Review.B5')
        elif k.startswith('JB_Braid') and not k.endswith('Pad'):
            motion('x','Review.B4 / 2')
            if k.endswith('Mobile'):
                o.setExpression('Length','4.3 mm + Review.B4 / 2')
            elif k.endswith('Fixed'):
                o.setExpression('Length','6.4 mm - Review.B4 / 2')
        elif k.startswith(('JB_Line','JB_Rope','JB_Coil')):
            op='-' if k.startswith('JB_Rope') else '+'
            o.setExpression('Height',f'{o.Height.Value:.8f} mm {op} Review.B4')
            if k.startswith('JB_Coil'):
                motion('y','-Review.B4')
        elif k.startswith('JB_Eye'):
            motion('y','-Review.B4')
        elif k.startswith('JA_S96') and k.endswith('Nose'):
            n=int(k[6:8])
            if n in (74,75):
                delta='Review.B4 < 0.63 mm ? Review.B4 : 0.63 mm'
            elif n==71:
                delta='Review.B5 < 1.07 mm ? 0.63 mm : 1.70 mm - Review.B5'
            else:
                continue
            o.setExpression('Placement.Base.x','8.68 mm - ('+delta+')')
            o.setExpression('Length','0.37 mm + ('+delta+')')
        elif k.startswith('DC_Guard'):
            motion('z',('-' if k.endswith('1') else '')+'Review.B7')
        elif uid.startswith('Head/DC_J401'):
            motion('x','-Review.B8')


def variations(doc,objects):
    """Re-evaluate nominal, partial and end states after reopening FreeCAD."""
    expected={}
    for stroke in (5.75,13.10,0):
        q={}
        for unit,side in (('Head','B'),('Source1','A')):
            j=Interface(unit,side)
            commutation(j,stroke,True)
            for p in j.parts.values():
                q[p.uid]=p.shape
        expected[stroke]=q
    for start,dc,phase in ((5.75,6.15,2),(13.10,9.65,3),(0,0,1)):
        doc.Review.set('B3',f'{start} mm')
        doc.Review.set('B6',f'{dc} mm')
        doc.recompute()
        desired=expected[start]|{k:p.shape for k,p in inlet.faces(phase)[0].items()}
        for uid,s in desired.items():
            o=objects[uid]
            assert 'Invalid' not in o.State,(uid,o.State)
            real=o.Shape
            assert max(abs(a-b) for a,b in zip(bounds(real),bounds(s)))<.0001, (
                start,dc,uid,bounds(real),bounds(s))
            assert abs(real.Volume-s.Volume)<.0002,(start,dc,uid,real.Volume,s.Volume)
