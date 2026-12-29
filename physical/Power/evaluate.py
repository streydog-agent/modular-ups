"""Route loss, return voltage and current-density sensitivities on Power PCB."""
import argparse
from sheet import *
from stimulus import PORTS,cases


def number(x):
    if isinstance(x,(float,np.floating)):
        return f'{x:.7g}'
    return x


def table(path,header,rows):
    columns=header.split()
    with path.open('w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(columns+['State'])
        for row in rows:
            assert len(row)==len(columns),(path,row,columns)
            w.writerow([number(x) for x in row]+['HOLD'])


def movie(net,case):
    amps=case.loads[net.name]
    volts,loss=net.transfer(amps)
    b=amps[:,1:]@net.via_transfer.reshape(-1,len(net.ports)-1).T
    rms=case.rms(b).reshape(net.vertical.shape)
    peak=np.max(np.abs(b),axis=0).reshape(net.vertical.shape)
    return volts,loss,rms,peak


def barrel_extrema(net,rms,peak):
    results=[]
    for is_via in (True,False):
        ids=[j for j,h in enumerate(net.holes) if bool(h.pin)!=is_via]
        if ids:
            maxima=np.max(rms[:,ids],axis=0)
            winner=ids[np.argmax(maxima)]
            hole=net.holes[winner]
            section=hole.section(net.material.wall)
            results.append((hole,float(max(maxima)),float(np.max(peak[:,ids])),max(maxima)/section))
        else:
            results.append((None,0.,0.,0.))
    return results


def failed(net,profiles):
    """Opens the selected barrel walls. Their pads and annuli remain.

    Re-solves in place only after all intact-sheet observations. The
    caller discards this net before processing the next one.
    """
    campaigns={
        'P1':[('J7843 inner row',lambda x,y: x==99.3),
              ('J7843 transfer',lambda x,y: x<=100),
              ('J7844 inner row',lambda x,y: x==115.85),
              ('J7844 transfer',lambda x,y: x>=115)],
        'L_IN':[('R591 eight',lambda x,y: 31<=x<=32.5 and 22<y<27),
                ('R592 eight',lambda x,y: 31<=x<=32.5 and 61<y<66),
                ('JP401 lower six',lambda x,y: 38<=x<=44.5 and y==75.4)],
        'HV_LOCAL':[('Q503 row',lambda x,y: 79<=x<=86 and y==24.55),
                    ('Q603 row',lambda x,y: 79<=x<=86 and y==49.55)],
        'PORT_P':[('J7840 left',lambda x,y: x==19.5 and y>=90),
                  ('R9670 input',lambda x,y: x==21.2)],
        'BAT_F':[('R9670 output',lambda x,y: x==26.1)],
        'PGND':[('J7841 right',lambda x,y: x==18.4 and y>=90),
                ('Q502 return',lambda x,y: 84.8<=x<=89 and 35.3<=y<=38.0)],
    }
    if net.name not in campaigns:
        return
    intact=net.vertical.copy()
    before={}
    for case in profiles:
        if net.name not in case.loads:
            continue
        _,loss,r,p=movie(net,case)
        before[case]=(case.mean(loss),barrel_extrema(net,r,p)[0][1])
    if not before:
        return
    for name,match in campaigns[net.name]:
        ids=[j for j,h in enumerate(net.holes) if not h.pin and match(h.x,h.y)]
        assert ids,(name,net.name)
        net.vertical=intact.copy()
        net.vertical[:,ids]=0
        rows={case:[case.name,net.name,name,len(ids),*before[case]] for case in before}
        try:
            net.solve()
        except OpenElectrode:
            assert name in ('J7843 transfer','J7844 transfer')
            for row in rows.values():
                yield row+['open','','','','','','']
            continue
        assert not name.endswith(' transfer')
        for case,row in rows.items():
            _,watts,r,p=movie(net,case)
            h,rms,peak,density=barrel_extrema(net,r,p)[0]
            yield row+['connected',case.mean(watts),rms,peak,density,h.x,h.y]
    net.vertical=intact


def observe(net,case,d):
    """Linear ground offsets at actual pads; sign follows named first node."""
    def sense(label):
        p=d.pads[label][0]
        layer=F if p.IsOnLayer(F) else B
        return (case.loads['PGND'][:,1:]@net.sample(p,layer))*1e3
    values=[]
    for a,b in (('J554.1','J7841.1'),('J7816.1','U9652.4'),('U501.18','J571.1'),
                ('R529.2','J7802.1'),('U5801.3','U5805.4'),('U5802.3','U5805.4')):
        x=sense(a)-sense(b)
        values.append((case.name,a,b,case.mean(x),case.rms(x),np.abs(x).max(),''))
    for j in (1,2):
        a=f'U580{j}.3'
        for b,k in (('R5831.2',10/12.05),('R5833.2',10/22.7)):
            # VSIG - VTH, due solely to the respective PGND origins.
            x=.5*sense(a)+(.5-k)*sense('U5805.4')-(1-k)*sense(b)
            label='HI' if b=='R5831.2' else 'LO'
            values.append((case.name,f'LEG{j}_I',label,case.mean(x),case.rms(x),
                           np.abs(x).max(),np.abs(x).max()/50))
    return values


def bin_peak(field,occupied,s):
    """Highest RMS density on a 1-mm lattice with >=25% film area."""
    rows,cols=field.shape
    def blocks(x):
        return x.reshape(rows//s,s,cols//s,s).sum(axis=(1,3))
    area=blocks(occupied)
    rms2=blocks(field**2)/np.maximum(area,1)
    rms2[area<s*s*.25]=0
    y,x=np.unravel_index(np.argmax(rms2),rms2.shape)
    if rms2[y,x]<1e-10:
        return ['','','']
    return [float(np.sqrt(rms2[y,x])),float(x+.5),float(y+.5)]


class Fields:
    def __init__(self,case,scale):
        self.case=case
        self.scale=scale
        self.shape=(int(HEIGHT*scale),int(WIDTH*scale))
        self.planes=np.zeros((6,*self.shape),np.float32)
        self.densities=[]

    def apply(self,net):
        c=self.case
        if net.name not in c.loads:
            return
        j=net.rms_field(c.loads[net.name],c.weights)
        for z,field,fitted,watts in j:
            layer=stack.LAYERS[z]
            if not fitted.any():
                continue
            peak=float(np.max(field))
            one=bin_peak(field,fitted,self.scale)
            window=net.windows[z]
            if one[0]!='':
                one[1]+=window[1].start/self.scale
                one[2]+=window[0].start/self.scale
            self.densities.append([c.name,net.name,layer,net.copper_mm2[z],
                                   watts,peak,*one])
            piece=self.planes[z][window]
            # Unloaded copper on a modelled sheet stays visible.
            piece[fitted]=np.maximum(field[fitted],1.e-8)

    def save(self,folder):
        table(folder/f'Density_{self.case.name}.csv',
              'Case Net Layer Copper_mm2 Film_W Max_cell_A_mm2 Highest_1mm_A_mm2 X_mm Y_mm',
              self.densities)
        np.savez_compressed(folder/f'Film_{self.case.name}.npz',film=self.planes)


def waveforms(profiles):
    for case in profiles:
        if not case.scenario:
            continue
        q=case.scenario
        for j,phase in enumerate(case.phases,1):
            amp=case.loads[f'SW{j}']
            rms=case.rms(amp)
            yield [case.name,j,q['Loaded_V'],q['P1_V'],q['Gross_branch_W'],
                   q['Boost_eta'],phase.mean,phase.valley,phase.crest,
                   rms[0],rms[1],rms[2],phase.on,phase.end,
                   phase.crest-13.686118,phase.crest-15.902421]


def study(args):
    b=pcb.LoadBoard(str(args.board))
    d=Layout(b)
    conditions=Material(args.temperature,args.outer,args.inner,args.wall)
    profiles=list(cases())
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    tables=defaultdict(list)
    maps=[Fields(c,args.scale) for c in profiles if c.name in args.fields]
    assert len(maps)==len(args.fields)
    totals=defaultdict(float)
    targets=[c for c in profiles if c.name in args.failure_cases]
    assert len(targets)==len(args.failure_cases)
    for name in (args.nets or PORTS):
        net=Network(b,name,PORTS[name],scale=args.scale,material=conditions,
                    source_face=args.contact_face,contact=args.contact).solve(verbose=True)
        for plot in maps:
            plot.apply(net)
        t=conditions
        tables['Area'].append([name,net.nodes,net.residual,net.lost_area_mm2,*net.copper_mm2,
                              sum(net.copper_mm2),t.temperature,t.outer,t.inner,t.wall,args.scale])
        for j,label in enumerate(net.ports[1:],1):
            tables['Path'].append([name,net.ports[0],label,1000*net.between(0,j)])
        all_rms=[]
        all_peak=[]
        ids=[]
        for case in profiles:
            if name not in case.loads:
                continue
            current=case.loads[name]
            v,w,rms,peak=movie(net,case)
            totals[case.name]+=case.mean(w)
            amps=case.weights@current
            _,meanloss=net.transfer(amps)
            via,pad=barrel_extrema(net,rms,peak)
            ring=net.vertical>0.
            plated=float(np.sum(rms[ring]**2/net.vertical[ring]))
            assert plated<=case.mean(w)+1.e-9
            tables['Loss'].append([case.name,name,
                    np.max(np.abs(amps)),np.max(case.rms(current)),np.max(np.abs(current)),
                    np.max(np.abs(case.weights@v))*1e3,np.max(np.abs(v))*1e3,
                    float(meanloss),case.mean(w),plated,via[1],via[2],pad[1]])
            if name=='PGND':
                tables['Return']+=observe(net,case,d)
            if len(net.holes):
                all_rms.append(np.max(rms,axis=0))
                all_peak.append(np.max(peak,axis=0))
                ids.append(case.name)
            if case.scenario or case.name in args.fields or case.name=='rail_allowance':
                for j,label in enumerate(net.ports[1:]):
                    tables['Potential'].append([case.name,name,net.ports[0],label,amps[j+1],
                                np.max(np.abs(current[:,j+1])),case.mean(v[:,j])*1e3,
                                np.min(v[:,j])*1e3,np.max(v[:,j])*1e3])
        for j,h in enumerate(net.holes):
            section=h.section(conditions.wall)
            r=np.asarray(all_rms)[:,j]
            p=np.asarray(all_peak)[:,j]
            idx=int(np.argmax(r))
            base=[name,h.pin or 'via',h.x,h.y,h.width,h.height,section]
            detail=[r[ids.index(c.name)] if c.name in ids else '' for c in [v.case for v in maps]]
            tables['Bore'].append(base+detail+[ids[idx],r[idx],ids[int(np.argmax(p))],max(p),r[idx]/section])
        if args.failure:
            tables['Failure']+=list(failed(net,targets))
        del net
    for plot in maps:
        plot.save(out)
    table(out/'Wave.csv','Case Leg Input_V Bus_V Gross_W Eta Mean_A Valley_A Crest_A RMS_A '
          'Low_side_RMS_A High_side_RMS_A Rise_fraction Active_fraction '
          'Crest_less_IPK_early_A Crest_less_veto_early_A',waveforms(profiles))
    table(out/'Area.csv','Net Nodes Residual_A Floating_mm2 F_mm2 In1_mm2 In2_mm2 In3_mm2 In4_mm2 '
          'B_mm2 Total_mm2 Temp_C Outer_mm Inner_mm Wall_mm Cells_per_mm',tables['Area'])
    table(out/'Path.csv','Net Reference_port Other_port Resistance_mohm',tables['Path'])
    table(out/'Loss.csv','Case Net Max_port_DC_A Max_port_RMS_A Max_port_peak_A Max_DC_ref_mV '
          'Max_peak_ref_mV DC_W RMS_W Barrel_W Highest_via_RMS_A Highest_via_peak_A '
          'Highest_PTH_RMS_A',tables['Loss'])
    table(out/'Total.csv','Case Selected_sheets_W',sorted(totals.items()))
    table(out/'Return.csv','Case First Second Mean_mV RMS_mV Peak_abs_mV Equivalent_leg_A',
          tables['Return'])
    via_fields=' '.join(v.case.name+'_A' for v in maps)
    table(out/'Bore.csv','Net Pin X_mm Y_mm Bore_W_mm Bore_H_mm Section_mm2 '+via_fields+
          ' Worst_RMS_case Highest_RMS_A Worst_peak_case Highest_peak_A Highest_RMS_A_mm2',tables['Bore'])
    if args.failure:
        table(out/'Failure.csv','Case Net Group Count Before_W Before_max_via_RMS_A Result '
              'After_W After_max_via_RMS_A After_max_via_peak_A RMS_winner_A_mm2 X_mm Y_mm',tables['Failure'])
    if tables['Potential']:
        table(out/'Potential.csv','Case Net Reference_port Other_port DC_A Peak_abs_A '
              'Mean_mV Min_mV Max_mV',tables['Potential'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--board',type=Path,default=HERE/'Power.kicad_pcb')
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--scale',type=int,default=16,help='finest cells per mm')
    ap.add_argument('--temperature',type=float,default=85.)
    ap.add_argument('--outer',type=float,default=.030)
    ap.add_argument('--inner',type=float,default=.015)
    ap.add_argument('--wall',type=float,default=.015)
    ap.add_argument('--contact',type=float,default=.70)
    ap.add_argument('--contact-face',type=int,choices=(0,5),default=0)
    ap.add_argument('--fields',nargs='*',default=[])
    ap.add_argument('--nets',nargs='*',choices=sorted(PORTS))
    ap.add_argument('--failure',action='store_true')
    ap.add_argument('--failure-cases',nargs='+',
                    default=['E12_S03','T24_S03','B12_S03','ILLEGAL_leg1'])
    study(ap.parse_args())
