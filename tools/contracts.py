"""Build the U701 signal allocation and check fixed Rev D wire-format sizes."""
import csv,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
def write(path,fields,values):
    with open(path,'w',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(values)
rows=[r for r in csv.DictReader(open('electrical/intended_nets.csv')) if r['Ref']=='U701']
assert len(rows)==64
roles={}
def add(nums,role,default,rule):
    for n in nums:
        assert n not in roles
        roles[n]=(role,default,rule)
add([1,15,16,27,28,29,31,32,47,48,63,64],'power/reference','passive','Verify supply sequencing, decoupling, VDDA and star point')
add([2,3,4,25,26,51,56,57,58,59,60],'buffered readback','invalid','One-way U711/U712. No permission from GPIO. SWD only. Disable UCPD dead battery and RTC remap')
add([5,6],'HSE','off','Verify startup and tolerance before timing proof')
add([7],'reset','supervised','Keep NRST function. Verify BOR, reset polarity and partial power')
add([8,9,10,11,12,13,14,17,22,23],'analog input','invalid','Validate range, calibration, injection, conversion timing and ADC channel schedule')
add([18],'DAC1_OUT1','0 / killed','Clear before arm. U618 clamped low unless enabled')
for n,spi in [(19,'SPI1'),(35,'SPI2')]:
    for i,field in enumerate(['SCK','MISO','MOSI']):
        add([n+i],spi+' '+field,'idle low' if i!=1 else 'invalid','Mode 1 / 500 kHz / read 24 bits on fresh DRDY only')
add([24,34],'GPIO chip select','pulled high','Assert only for selected ADC. Clear stale edges after WREG')
add([30,33],'open-wire challenge','low','Off-state only. Prove disconnected before conversion')
add([38,39],'both-edge capture','expect high','Track independently. Require timed fall then return high')
add([40,41],'frame proof','no pulses','One pulse per qualified frame. Two valid frames before initial arm')
add([42],'watchdog service','no pulses','Independent watchdog expires within 5 ms')
add([43,44],'session / command proof','low','PWR_CR3 UCPD1_DBDIS first. Remove on invalid enrollment or 3 ms expiry')
add([45],'FDCAN1 RX','invalid','Isolated transport / no direct stop authority')
add([46],'FDCAN1 TX','recessive required','Verify transceiver startup and TX recessive on rail loss')
add([49,50],'SWD','isolated','No JTAG, SWO or programmer backfeed')
add([52,53,54,55],'request','low','External pull-down. No bypass of independently qualified hardware')
add([61],'boot','pull low','Verify option bytes against reset and service access')
add([62],'manual reset intent','low','U713 also checks key, rail and isolation states. Never auto-rearm')
assert len(roles)==64
write('electrical/firmware_map.csv',['U701 pin','Pad','Signal','Function','Required idle or fault behavior','Review requirement'],[(r['Pin'],r['Function'],r['Net'],*roles[int(r['Pin'])]) for r in rows])
frames=[
 ('0x040',48,1000,3,'session:4 seq:2 enable:2 unload:2 mA[16]:32 version:1 flags:1 crc:4'),
 ('0x180+index',32,50,60,'session:4 seq:2 post_mV:2 tap_mV:2 input_mA_signed:2 output_mA_signed:2 lower_W:2 jaw_P_dC_signed:2 jaw_N_dC_signed:2 state:1 proofs:1 fault:2 uptime_ms:4 crc:4'),
 ('0x280+index',24,10,300,'session:4 seq:2 tee_mV:2 aux_mV:2 A_P_dC_signed:2 A_N_dC_signed:2 B_P_dC_signed:2 B_N_dC_signed:2 latch:1 valid:1 crc:4')]
out=[]
for ident,size,hz,ms,layout in frames:
    k=0
    for e in layout.split():
        field,length=e.split(':');n=int(length)
        out.append([ident,size,hz,ms,k,k+n-1,field]);k+=n
    assert k==size
write('electrical/can_v4.csv',['11-bit ID','bytes','Hz','expiry ms','first byte','last byte','field'],out)

