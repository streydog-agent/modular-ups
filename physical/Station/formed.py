"""Native, editable folded and flat sheet metal constructions for FreeCAD.

No add-on, scripted document proxy, hidden recompute callback or external
file is required to open the resulting file. Apertures remain on the design
datums. Re-run the design and clearance checks after any change in stock.
"""
from solid import *
from sheet import Channel,Plate


def put(doc,parent,kind,code,label):
    obj=doc.addObject(kind,code)
    if parent is not None:
        parent.addObject(obj)
    obj.Label=label
    return obj


def dim(v):
    if isinstance(v,str):
        return v
    return ('%.8f'%v).rstrip('0').rstrip('.')+' mm'


def opposite(a):
    return '-('+dim(a)+')' if isinstance(a,str) else -a


def add(a,b):
    if isinstance(a,(float,int)) and isinstance(b,(float,int)):
        return a+b
    return '('+dim(a)+' + '+dim(b)+')'


def sub(a,b):
    return add(a,opposite(b))


def setprop(obj,k,v):
    if isinstance(v,str):
        obj.setExpression(k,v)
    else:
        setattr(obj,k,v)


def runout(t):
    return 'Stock.Gauge025' if t==.25 else 'Stock.Gauge'+str(int(round(t*10)))


def feeddoc(doc):
    stock=doc.addObject('Spreadsheet::Sheet','Stock')
    stock.Label='Stock   •   sheet parameters'
    for i,(name,value,key) in enumerate((('5052 frame','1.20 mm','Gauge12'),
                                        ('Spreaders','1.50 mm','Gauge15'),
                                        ('Holder plate','2.00 mm','Gauge20'),
                                        ('Inner radius','1.50 mm','Radius'),
                                        ('301 band','0.25 mm','Gauge025'),
                                        ('Wrap radius','0.80 mm','SpringRadius')),2):
        stock.set('A'+str(i),name)
        stock.set('B'+str(i),value)
        stock.setAlias('B'+str(i),key)
    stock.set('A1','METALWORK')
    stock.set('B1','HOLD')
    stock.set('A11','Nominal only')
    stock.set('A8','Apertures follow')
    stock.set('B8','fixed datums')
    stock.set('A9','Recheck blanks')
    stock.set('B9','after changes')
    stock.setColumnWidth('A',160)
    stock.setColumnWidth('B',145)
    stock.setStyle('A1:B1','bold','add')
    stock.setBackground('A1:B1',(.12,.27,.34))
    stock.setForeground('A1:B1',(1.,1.,1.))
    stock.setBackground('B2:B7',(.83,.94,.91))
    return stock


class Native:
    def __init__(self,doc,parent,item):
        self.doc=doc
        self.parent=parent
        self.code=item.ref
        self.label=item.label
        self.sheet=item.native
        self.gauge=runout(self.sheet.t)
        self.radius='Stock.SpringRadius' if self.sheet.t==.25 else 'Stock.Radius'
        self.basis=self.sheet.basis
        self.parts=[]
        self.owned=[]
    def new(self,kind,tag,label):
        obj=put(self.doc,self.parent,kind,self.code+'_'+tag,label)
        self.owned.append(obj)
        return obj
    def rotate(self,v):
        return sum((e*r for e,r in zip(self.basis[1:],v)),O)
    def position(self,obj,p,orientation=(X,Y,Z)):
        org,u,v,w=self.basis
        obj.Placement=App.Placement(org,App.Rotation(*[self.rotate(q) for q in orientation],'ZXY'))
        for axis,n in zip('xyz',(X,Y,Z)):
            value=n.dot(org)
            for q,local in zip(p,(u,v,w)):
                sense=local.dot(n)
                if sense:
                    assert abs(sense)==1.
                    value=add(value,q if sense>0. else opposite(q))
            obj.setExpression('Placement.Base.'+axis,dim(value))
    def box(self,name,pos,sides):
        obj=self.new('Part::Box','Stock',name)
        self.position(obj,pos)
        for k,v in zip(('Length','Width','Height'),sides):
            setprop(obj,k,v)
        self.parts.append(obj)
    def elbow(self,name,point,first,last,run):
        t=self.gauge
        axis=first.cross(last)
        x,y,z=point
        if axis.y<0:
            y+=run
        bits=[]
        for label,rad in (('Outside',add(self.radius,t)),('Inside',self.radius)):
            obj=self.new('Part::Cylinder','Bend',label+' • '+name)
            self.position(obj,(x,y,z),(first,last,axis))
            obj.Height=run
            obj.Angle=90.
            setprop(obj,'Radius',rad)
            bits.append(obj)
        bend=self.new('Part::Cut','Quarter',name+' • true 90°')
        bend.Base,bend.Tool=bits
        self.parts.append(bend)
    def channels(self):
        t=self.gauge
        outer=add(self.radius,t)
        z=self.sheet.z0
        s=self.sheet.up
        def dz(a):
            return add(z,a if s>0 else opposite(a))
        for i,(ya,yb,x0,x1,left,right,la,lb) in enumerate(self.sheet.segments,1):
            run=yb-ya
            a=add(x0,outer) if left else x0
            b=sub(x1,outer) if right else x1
            self.box(f'{i} • web',(a,ya,z if s>0 else dz(t)),(sub(b,a),run,t))
            for hand,c,v,g,lip in (('L',a,left,-1,la),('R',b,right,1,lb)):
                if not v:
                    continue
                name=str(i)+hand
                end=sub(v,outer) if lip else v
                xx=x0 if g<0 else sub(x1,t)
                self.elbow(name+' web',(c,ya,dz(outer)),-s*Z,g*X,run)
                self.box(name+' • side',(xx,ya,dz(outer if s>0 else end)),
                         (t,run,sub(end,outer)))
                if lip:
                    self.elbow(name+' edge',(c,ya,dz(end)),g*X,s*Z,run)
                    self.box(name+' • return',(c if g<0 else x1-lip,ya,dz(sub(v,t) if s>0 else v)),
                             (sub(lip,outer),run,t))
        obj=self.new('Part::MultiFuse','Fold','Fold • '+self.label)
        obj.Shapes=self.parts
        obj.Refine=True
        return obj
    def panel(self):
        # The lower face of the unpierced blank supplies its true outline.
        sheet=self.sheet
        face=max((f for f in sheet.base.Faces if abs(bounds(f)[5])<1.e-6),key=lambda f:f.Area)
        plane=self.new('Part::Feature','Outline','Contour • '+self.label)
        plane.Shape=orient(face,*self.basis)
        stock=self.new('Part::Extrusion','Panel','Plate • '+self.label)
        stock.Base=plane
        stock.DirMode='Custom'
        stock.Dir=self.basis[-1]
        stock.setExpression('LengthFwd',self.gauge)
        stock.Solid=True
        return stock
    def build(self):
        base=self.channels() if isinstance(self.sheet,Channel) else self.panel()
        if not self.sheet.tools:
            return base
        cutter=self.new('Part::Feature','Pierce','Machining • '+self.label)
        cutter.Shape=orient(union(*self.sheet.tools),*self.basis)
        target=self.new('Part::Cut','Final',self.label)
        target.Base,target.Tool=base,cutter
        target.Refine=True
        return target
    def close(self,result):
        for o in self.owned:
            o.Visibility=(o==result)
