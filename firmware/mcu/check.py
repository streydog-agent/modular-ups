"""Deterministic offline products only. No flash commands or probe libraries."""
from pathlib import Path
from hashlib import sha256
import csv,io,argparse,tempfile,subprocess,sys
from struct import pack
from readback import D, SIZE, HSE, check_image, compare, crc32c

sys.path.insert(0, str(D.parent))
from arm_fixture import historical
PREFIX='arm-none-eabi-'
SOURCE=D.parents[1]/'electronics'
HEAD=SOURCE/'Supervisor'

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
    """Compare both 64-pad contracts against the active KiCad exports."""
    allocations = rows(D/'Pins.csv')
    assert len(allocations) == 128
    tables = {}
    for role, folder in [(701, SOURCE), (2202, HEAD)]:
        ref = f'U{role}'
        table = [r for r in allocations if r['device']==ref]
        board = {int(r['pin']):r for r in rows(folder/'Pins.csv')
                 if r['reference']==ref and r.get('board','Control')=='Control'}
        assert len(table) == len(board) == 64
        for i, row in enumerate(table, 1):
            pad = board[i]
            net = 'NC' if pad['net'].startswith('unconnected-') else pad['net']
            assert int(row['pin']) == i and row['firmware_writes'] == '0'
            assert (row['pad'],row['net']) == (pad['function'],net), (ref,i,pad)
        tables[role] = table

    control = {r['reference']:r for r in rows(SOURCE/'Parts.csv') if r['board']=='Control'}
    assert control['U701']['value'] == 'STM32G474RET6'
    for ref in ('JP602','R535','R546','R8405','R8408'):
        assert control[ref]['dnp'] == '1' and control[ref]['release'] == 'HOLD', ref
    board={(r['reference'],int(r['pin'])):r['net'] for r in rows(HEAD/'Pins.csv') if r['pin'].isdigit()}
    assert [board['J2201',i] for i in range(1,7)]==['HEAD_3V3','SWDIO','HEAD_RET','SWCLK','NRST','HEAD_RET']
    for r,net,bias in [('R2216','BOOT0','HEAD_RET'),('R2217','H_TX','HEAD_3V3'),('R2218','CS_N','HEAD_3V3')]:
        assert (board[r,1],board[r,2])==(net,bias)
    parts={r['Reference']:r for r in rows(HEAD/'Parts.csv')}
    assert parts['U2202']['MPN']=='STM32G474RET6'
    for r in ('R2627','R2628','R3120','R3121','R3122','R3123','R3220','R3221','R3222','R3223'):
        assert parts[r]['Qty']=='0' and all(parts[r][k]=='DNP' for k in ('Instrument','Compact','Expansion'))
    return tables

def compile_image(role,tag,firmware):
    source=firmware/'mcu'
    controls=firmware/'controls'
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        (t/'pin_contract.h').write_text(f'#define ROLE {role}\n#define PIN_TAG 0x{tag:08x}u\n'
                                          f'#define HSE_HZ {HSE[role]}u\n')
        cmd=[PREFIX+'gcc','-mcpu=cortex-m4','-mthumb','-mfloat-abi=soft','-std=gnu11','-Os',
             '-Wall','-Wextra','-Werror','-ffreestanding','-fno-builtin','-fno-common','-fno-ident',
             '-fdata-sections','-ffunction-sections','-nostdlib','-T',source/'memory.ld',
             '-Wl,--gc-sections,--build-id=none','-I',controls,'-I',t,source/'boot.c',source/'checks.c',
             *(controls/f for f in ('monitor.c','current.c','receive.c')),'-lgcc','-o','review.elf']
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

def verify(tables, firmware, expected):
    from emulate import campaign
    images, records, traces = [], [], []
    for role, table in tables.items():
        tag = crc32c(csvbytes(table))
        data = compile_image(role, tag, firmware)
        assert compile_image(role, tag, firmware) == data, f'non-reproducible build for U{role}'
        images.append(data)
        records.append(dict(device=f'U{role}', pin_tag=f'{tag:08x}',
                            bytes=len(data), sha256=sha256(data).hexdigest()))
        traces.extend(campaign(role, data))
    assert (D/'Readback.csv').read_bytes() == csvbytes(negative(images,records)), 'readback mismatch'
    assert (D/expected).read_bytes() == csvbytes(traces), f'{expected} mismatch'
    print(f'{expected}: two builds per MCU, 26 synthetic readbacks and 36 emulation tests. HOLD.')


def main():
    if not __debug__:
        raise SystemExit('assertions required')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--host', action='store_true', help='only check the MCU pin contracts')
    args = ap.parse_args()
    tables = pins()
    print('PASS U701 and U2202 pin contracts and open links')
    if args.host:
        return

    with tempfile.TemporaryDirectory() as td:
        archive = historical(Path(td), ['mcu/boot.c', 'mcu/checks.c', 'mcu/memory.ld'],
                             ['mcu/Pins.csv', 'mcu/Readback.csv', 'mcu/Emulation.csv'])
        verify(tables, archive, 'Emulation.csv')
    verify(tables, D.parent, 'PathEmulation.csv')


if __name__ == '__main__':
    main()
