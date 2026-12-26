"""Deterministic offline products only. No flash commands or probe libraries."""
from pathlib import Path
from hashlib import sha256
import csv,io,argparse,tempfile,subprocess
from struct import pack
from readback import D,FLASH,RAM,SIZE,HOLD,VERSION,HSE,check_image,compare,crc32c

ROOT=D.parents[1]
CONTROLS=ROOT/'engineering/controls'
PREFIX='arm-none-eabi-'
SOURCE=ROOT/'consolidation/source-integration'
HEAD=ROOT/'consolidation/controller'

def csvbytes(rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode()

def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def pins():
    ref=rows(ROOT/'l32/electrical/firmware_map.csv')
    head=rows(ROOT/'studies/controller-architecture/MCU.csv')
    src=rows(SOURCE/'U701.csv')
    board={(r['reference'],int(r['pin'])):r['net'] for r in rows(HEAD/'Pins.csv') if r['pin'].isdigit()}
    assert [board['J2201',i] for i in range(1,7)]==['HEAD_3V3','SWDIO','HEAD_RET','SWCLK','NRST','HEAD_RET']
    for r,net,bias in [('R2216','BOOT0','HEAD_RET'),('R2217','H_TX','HEAD_3V3'),('R2218','CS_N','HEAD_3V3')]:
        assert (board[r,1],board[r,2])==(net,bias)
    parts={r['Reference']:r for r in rows(HEAD/'Parts.csv')}
    assert parts['U2202']['MPN']=='STM32G474RET6'
    for r in ('R2627','R2628','R3120','R3121','R3122','R3123','R3220','R3221','R3222','R3223'):
        assert parts[r]['Qty']=='0' and all(parts[r][k]=='DNP' for k in ('Instrument','Compact','Expansion'))
    assert len(ref)==len(head)==len(src)==64
    replacements={6:'NC',10:'POST_ADC',17:'SET_ADC',18:'WD_KICK',22:'BR_ADC',27:'PGND',
        42:'CMD_PWM',43:'PACK_PWM',52:'AUX_ARM',53:'RUN_ARM',55:'ENROLLED',62:'FRONT_REQ'}
    source_mux={8:'ADC1_IN6',9:'ADC1_IN7',10:'ADC1_IN8',11:'ADC1_IN9',12:'ADC1_IN1',
        13:'ADC1_IN2',14:'ADC1_IN3',17:'ADC1_IN4',22:'ADC2_IN5',23:'ADC2_IN11',
        35:'AF5 SPI2 SCK',36:'AF5 SPI2 MISO',37:'AF5 SPI2 MOSI',38:'EXTI6 both edges',
        39:'EXTI7 both edges',42:'AF6 TIM1_CH1',43:'AF6 TIM1_CH2'}
    both={5:'HSE bypass',6:'NC',7:'NRST',19:'AF5 SPI1 SCK',20:'AF5 SPI1 MISO',21:'AF5 SPI1 MOSI',
          45:'AF9 FDCAN1 RX',46:'AF9 FDCAN1 TX',49:'AF0 SWDIO',50:'AF0 SWCLK',61:'BOOT0 low'}
    outputs={701:{18,19,21,24,30,33,34,35,37,40,41,42,43,44,46,52,53,54,55,62},
             2202:{8,9,10,11,12,13,18,19,21,30,33,34,35,42,43,44,46,52,53,54}}
    biases={18:'R2218 up',46:'R2217 up',61:'R2216 down',35:'external inhibit required'}
    for j in (8,9,10,11,12,13,30,33,34,52,53,54):
        biases[j]='external low'
    tables={701:[],2202:[]}
    for i,(a,b,c) in enumerate(zip(ref,head,src),1):
        assert int(a['U701 pin'])==int(c['Pin'])==int(b['pin'])==i
        assert a['Pad']==c['Pad'] and b['function']=={7:'PG10',61:'PB8'}.get(i,c['Pad'])
        assert b['ref']=='U2202' and b['net']==board['U2202',i]
        assert c['Net']==replacements.get(i,a['Signal']) and c['Release']=='HOLD'
        if i in (18,24,30,33,34,40,41,42,43,44,46,52,53,54,55,61,62):
            assert ('up' if i in (24,34,46) else 'down') in c['Passive']
        for role,pad,net,bias,extra in [(701,c['Pad'],c['Net'],c['Passive'],source_mux),
              (2202,b['function'],b['net'],biases.get(i,'-'),{12:'AF1 TIM2_CH1',13:'AF2 TIM5_CH2',59:'AF4 I2C1 SCL',60:'AF4 I2C1 SDA'})]:
            power=i in (1,15,16,27,28,29,31,32,47,48,63,64)
            mode='power' if power else 'NC' if net in ('NC','-') else (
                'future request' if i in outputs[role] else 'monitor')
            proposed=both.get(i,extra.get(i,mode))
            behavior='supply' if power else 'SWD only' if i in (49,50) else 'hardware NRST' if i==7 else 'reset mux'
            tables[role].append(dict(device='U'+str(role),pin=i,pad=pad,net=net,allocation=proposed,
                                  passive=bias,review=behavior,firmware_writes=0))
    return tables

def compile_image(role,tag):
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        (t/'pin_contract.h').write_text(f'#define ROLE {role}\n#define PIN_TAG 0x{tag:08x}u\n'
                                          f'#define HSE_HZ {HSE[role]}u\n')
        cmd=[PREFIX+'gcc','-mcpu=cortex-m4','-mthumb','-mfloat-abi=soft','-std=gnu11','-Os',
             '-Wall','-Wextra','-Werror','-ffreestanding','-fno-builtin','-fno-common','-fno-ident',
             '-fdata-sections','-ffunction-sections','-nostdlib','-T',D/'memory.ld',
             '-Wl,--gc-sections,--build-id=none','-I',CONTROLS,'-I',t,D/'boot.c',D/'checks.c',
             *(CONTROLS/f for f in ('monitor.c','current.c','receive.c')),'-lgcc','-o','review.elf']
        subprocess.run(cmd,cwd=t,check=True)
        subprocess.run([PREFIX+'objcopy','--gap-fill','0xff','-O','binary','review.elf','candidate'],cwd=t,check=True)
        # The temporary ELF contains a zero placeholder, never distribute it.
        raw=(t/'candidate').read_bytes()
        assert raw[-4:]==bytes(4)
        data=raw[:-4]+pack('<I',crc32c(raw[:-4]))
        check_image(data,role,tag)
        return data

def negative(images,records):
    results=[]
    for role_index,(data,r) in enumerate(zip(images,records)):
        dump=data.ljust(SIZE,b'\xff')
        for name,copy in [('match',dump),('erased',b'\xff'*SIZE),('wrong device',images[1-role_index].ljust(SIZE,b'\xff')),
                          ('short read',dump[:-1]),('unexpected tail',dump[:-1]+b'\x00')]:
            try:
                compare(copy,data,r)
                outcome='same'
            except ValueError as e:
                outcome=str(e)
            assert (name=='match')==(outcome=='same')
            results.append(dict(device=r['device'],test=name,result=outcome,authorized_W=0))
        for name,index in [('stack',3),('vector',4),('image version',516),('role',520),
                         ('pin tag',524),('profile',536),('CRC',len(data)-1),('flash mismatch',556)]:
            copy=bytearray(dump)
            copy[index]^=1
            if name=='flash mismatch':
                copy[len(data)-4:len(data)]=pack('<I',crc32c(copy[:len(data)-4]))
            try:
                compare(copy,data,r)
                raise AssertionError(name)
            except ValueError as e:
                results.append(dict(device=r['device'],test=name,result=str(e),authorized_W=0))
    return results

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true',help='regenerate only the local review products')
    ap.add_argument('--emulate',action='store_true',help='also run Unicorn 2.1.4 Cortex-M4')
    args=ap.parse_args()
    if not __debug__:
        raise SystemExit('assertions required')
    def emit(name,data):
        if args.write:
            (D/name).write_bytes(data)
        else:
            assert (D/name).read_bytes()==data,f'rebuild mismatch: {name}'
    for tool in ('gcc','objcopy'):
        print(subprocess.check_output([PREFIX+tool,'--version'],text=True).splitlines()[0])
    tables=pins()
    emit('Pins.csv',csvbytes(tables[701]+tables[2202]))
    records=[]
    images=[]
    traces=[]
    for role,table in tables.items():
        tag=crc32c(csvbytes(table))
        data=compile_image(role,tag)
        assert compile_image(role,tag)==data
        name=f'U{role}-HOLD-1.1.bin'
        emit(name,data)
        images.append(data)
        records.append(dict(device='U'+str(role),mpn='STM32G474RET6',file=name,role=role,
            version=f'{VERSION:08x}',pin_tag=f'{tag:08x}',origin=hex(FLASH),bytes=len(data),
            crc32c=data[-4:][::-1].hex(),sha256=sha256(data).hexdigest(),approved_stage='none',watts=0))
        if args.emulate:
            from emulate import campaign
            traces.extend(campaign(role,data))
    emit('Artifacts.csv',csvbytes(records))
    emit('Readback.csv',csvbytes(negative(images,records)))
    if args.emulate:
        emit('Emulation.csv',csvbytes(traces))
    print('PASS two builds per MCU, contract and readback. Device use remains on HOLD.')

if __name__=='__main__':
    main()
