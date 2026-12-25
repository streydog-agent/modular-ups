"""Control auxiliary bias, secondary trip and analog command. Engineering hold."""
from pathlib import Path
import json
d=Path(__file__).resolve().parent
parts=[]
def part(ref,value,fp,pins,function,height,names='1 2',types=None):
    row=dict(ref=ref,value=value,fp=fp,pins=[None if x=='-' else x for x in pins.split()],
             names=names.split(),function=function,group=group,height=height)
    if types:
        tt={'i':'input','o':'output','b':'bidirectional','s':'passive','p':'power_in','d':'open_collector'}
        row['types']=[tt[x] for x in types]
        assert len(types)==len(row['pins']),row
    assert len(row['pins'])==len(row['names']),row
    assert not any(o['ref']==ref for o in parts)
    parts.append(row)
sot5='Package_TO_SOT_SMD:SOT-23-5'
sot6='Package_TO_SOT_SMD:SOT-23-6'
dck6='Package_TO_SOT_SMD:SOT-363_SC-70-6'
dck3='Package_TO_SOT_SMD:SOT-323_SC-70'
ddf='Package_TO_SOT_SMD:Texas_DDF0008A_SOT-8_1.6x2.9mm_P0.65mm'
dgk='WireHands:DGK0008'
def r(n,v,nets,purpose):
    part('R'+str(n),v,'Resistor_SMD:R_0603_1608Metric',nets,purpose,.6)
def c(n,nets,purpose,v='100n 16V X7R',pkg='0603_1608',h=.9):
    part('C'+str(n),v,'Capacitor_SMD:C_'+pkg+'Metric',nets,purpose,h)
def pad(n,net,purpose):
    part('TP'+str(n),net,'WireHands:SolderWirePad_1x01_SMD_1x2mm',net,purpose,0,'1')

group='Bias'
part('U8103','LM2733XMF/NOPB',sot5,'AUX_SW PGND AUX_FB AUX_RUN V5','Local bias converter',1.45,'SW GND FB SHDN VIN','spiip')
part('L8200','SRN4018-4R7M','Inductor_SMD:L_Bourns-SRN4018','V5 AUX_SW','4.7 uH bias inductor',1.8)
part('D8200','DFLS1100Q-7','Diode_SMD:D_PowerDI-123','V10_AUX AUX_SW','Bias rectifier',1.0,'K A')
c(8200,'V5 PGND','Local input reservoir','4u7 16V X7R','0805_2012',1.45)
c(8201,'V10_AUX PGND','Bias reservoir','22u 25V X7R','1206_3216',1.8)
r(8200,'47k','V5 AUX_RUN','Run from V5')
r(8201,'90k9 0.1%','V10_AUX AUX_FB','Feedback upper leg')
r(8202,'12k 0.1%','AUX_FB PGND','Feedback lower leg')
c(8202,'V10_AUX AUX_FB','Feedforward zero','220p 50V C0G')
group='BiasProof'
part('U8200','TPS3700DDCR',sot6,'BIAS_OK PGND AUX_UV AUX_OV V3V3 BIAS_OK','Bias window',1.1,'OUTA GND INA+ INB- VDD OUTB','dpiipd')
c(8203,'V3V3 PGND','Monitor bypass')
r(8203,'249k 0.1%','V10_AUX AUX_UV','Window upper')
r(8204,'442R 0.1%','AUX_UV AUX_OV','Window span')
r(8205,'9k53 0.1%','AUX_OV PGND','Window lower')
r(8206,'4k7','V3V3 BIAS_OK','Wired window pullup')

group='InputTrip'
part('U8210','INA241A2IDDFR',ddf,'TRIP_N PGND PGND PGND TRIP_I V3V3 PGND TRIP_P','Secondary 20 V/V',1.1,'IN- GND REF2 NC_GND OUT VS REF1 IN+','ipisopii')
c(8210,'V3V3 PGND','Current sense bypass')
r(8210,'1R 0.1%','LV_FAST TRIP_P','Independent R501.1 tap')
r(8211,'1R 0.1%','L_IN TRIP_N','Independent R501.4 tap')
c(8211,'TRIP_P TRIP_N','Differential HF filter','1n 100V C0G')
part('U8211','TLV9032DGKR',dgk,'FAST_TRIP TRIP_REF TRIP_I PGND BAT_SCALE TRIP_REF FOLD_HIGH V3V3','Overcurrent and fold',1.1,'1OUT 1IN- 1IN+ GND 2IN+ 2IN- 2OUT VCC','oiipiiop')
c(8212,'V3V3 PGND','Comparator bypass')
r(8212,'11k 0.1%','V3V3 TRIP_REF','Threshold upper')
r(8213,'10k 0.1%','TRIP_REF PGND','Threshold lower')
c(8213,'TRIP_REF PGND','Threshold bypass','1n 50V C0G')
r(8215,'130k 0.1%','BOOST_IN BAT_SCALE','Loaded source sample')
r(8216,'10k 0.1%','BAT_SCALE PGND','Sample divider')
r(8217,'1M 1%','FOLD_HIGH BAT_SCALE','Fold hysteresis')
group='Command'
part('U8220','REF35250QDBVR',sot6,'AGND AGND V3V3 V3V3 - CMD_REF','2.5 V command reference',1.45,'GND GND EN VIN NR VREF','ppipoo')
c(8220,'V3V3 AGND','Reference bypass','220n 16V X7R')
c(8221,'CMD_REF AGND','Reference reservoir','1u 16V X7R')
pad(8200,'CMD_PWM','Duty input 3.3 V')
r(8220,'10k','CMD_PWM AGND','Open input demands zero')
part('U8221','SN74LVC1G3157DCKR',dck6,'CMD_REF AGND AGND CMD_CHOP V3V3 CMD_PWM','Duty modulator',1.1,'B2 GND B1 A VCC S','bpbbpi')
c(8222,'V3V3 AGND','Modulator bypass')
r(8221,'3k92 0.1%','CMD_CHOP CMD_F','Fixed command ceiling')
r(8222,'24k 0.1%','CMD_F AGND','Fixed attenuation')
c(8223,'CMD_F AGND','Duty integration','470n 16V X7R')
r(8223,'8k20 0.1%','CMD_F FOLD_D','High input attenuation')
part('Q8220','DMG1012UW-7',dck3,'FOLD_HIGH AGND FOLD_D','High input reduction',1.1,'G S D','iss')
part('U618','TLV9001IDBVR',sot5,'CMD_DRV AGND CMD_F CMD_DRV V3V3','Current buffer',1.45,'OUT V- IN+ IN- V+','opiip')
c(8224,'V3V3 AGND','Buffer bypass')
part('U619','SN74LVC1G3157DCKR',dck6,'CMD_DRV AGND AGND CMD_BUF V3V3 EN_PWM','Disable discharge',1.1,'B2 GND B1 A VCC S','bpbbpi')
c(8225,'V3V3 AGND','Discharge bypass')
r(609,'100R 0.1%','CMD_BUF CMD_A','Output isolation')
r(8224,'100k','IOUT1 IOUT_PROBE','High impedance readout')
pad(8201,'IOUT_PROBE','Isolated-tip meter only')
if __name__=='__main__':
    for p in parts:
        lib,fp=p['fp'].split(':')
        root=d.parent/'control' if lib=='WireHands' else Path('/usr/share/kicad/footprints')
        assert (root/(lib+'.pretty')/(fp+'.kicad_mod')).exists(),p
    (d/'parts.json').write_text(json.dumps(parts,indent=2)+'\n')
    print(len(parts))
