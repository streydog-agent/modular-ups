"""Compare local, full-size flash dumps with trusted review files. No probe API."""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
import argparse,csv

D=Path(__file__).resolve().parent
FLASH=0x08000000
RAM=0x20000000
SIZE=512*1024
HOLD=0x444c4f48
VERSION=0x10001
HSE={701:16000000,2202:8000000}

def crc32c(data):
    r=0xffffffff
    for x in data:
        r^=x
        for _ in range(8):
            r=(r>>1)^(0x82f63b78 if r&1 else 0)
    return r^0xffffffff

def check_image(data,role,pin_tag):
    if role not in HSE or not 552<=len(data)<=SIZE or len(data)%8:
        raise ValueError('device or length')
    vectors=unpack_from('<128I',data)
    if (vectors[0]!=RAM+32768 or len(set(vectors[2:]))!=1 or vectors[1]==vectors[2] or
        any(not FLASH+544<=p<FLASH+len(data)-8 or not p%2 for p in vectors[1:])):
        raise ValueError('invalid boot vector')
    if unpack_from('<8I',data,512)!=(HOLD,VERSION,role,pin_tag,16000000,HSE[role],0,0):
        raise ValueError('identity / version / pin contract / disabled profile')
    if unpack_from('<II',data,len(data)-8)!=(0x31444e45,crc32c(data[:-4])):
        raise ValueError('readback CRC')

def compare(data,image,record):
    if len(data)!=SIZE:
        raise ValueError('full 512 KiB readback required')
    if len(image)!=int(record['bytes']) or sha256(image).hexdigest()!=record['sha256']:
        raise ValueError('review artifact mismatch')
    read=data[:len(image)]
    check_image(read,int(record['device'][1:]),int(record['pin_tag'],16))
    if read!=image or data[len(image):]!=b'\xff'*(SIZE-len(image)):
        raise ValueError('byte compare or non-erased tail')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('device',choices=('U701','U2202'))
    ap.add_argument('dump',type=Path)
    args=ap.parse_args()
    with (D/'Artifacts.csv').open() as f:
        record,=[r for r in csv.DictReader(f) if r['device']==args.device]
    compare(args.dump.read_bytes(),(D/record['file']).read_bytes(),record)
    print('File comparison only. Verify board, UID, options, stage and isolation independently. HOLD')
