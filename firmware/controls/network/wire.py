"""Memory-only 11-bit ISO CAN FD study, a 1 Mbit/s nominal phase and BRS."""
from dataclasses import dataclass
from math import ceil
from struct import pack, unpack

COMMAND, EPOCH, EVENT, STATUS, DIAG = 0x040, 0x041, 0x080, 0x180, 0x280
LAYOUT = {COMMAND:'<IHHH16HBB', EVENT:'<IHHI', STATUS:'<IHHHhhHhhBBHI', DIAG:'<IHHH4hBB'}
DLC = {12:9,16:10,20:11,24:12,32:13,48:14,64:15}


def crc(data):
    r = 0xffffffff
    for octet in data:
        r ^= octet
        for _ in range(8):
            r = (r>>1) ^ (0x82f63b78 if r&1 else 0)
    return r^0xffffffff


def encode(kind, *args):
    body = pack(LAYOUT[kind],*args)
    return body+pack('<I',crc(body))


def command(session, epoch, currents, unload=0, flags=0):
    assert 1<=len(currents)<=16
    enabled = sum(1<<i for i,v in enumerate(currents) if v)
    return encode(COMMAND,session,epoch&65535,enabled,unload,*currents,
                  *([0]*(16-len(currents))),4,flags)


def stamp(session, epoch, data):
    # Optional time/equality witness. Never carries current or an enable.
    head = pack('<II',session,epoch)
    return head+pack('<I',crc(head+data[:44]))


def status(session, epoch, uptime=10, post=24500, draw=5020, output=2250, proof=255, state=1):
    return encode(STATUS,session,epoch&65535,post,48300,draw,output,100,260,255,state,proof,0,uptime)


def diagnostic(session, seq, aux=12000, valid=15):
    return encode(DIAG,session,seq&65535,48300,aux,260,255,255,260,0,valid)


def event(session, seq):
    return encode(EVENT,session,seq&65535,1,0)


def decode(kind, data):
    if len(data)!={COMMAND:48,STATUS:32,DIAG:24,EVENT:16}[kind] or crc(data[:-4])!=int.from_bytes(data[-4:],'little'):
        raise ValueError('bad DLC or CRC')
    return unpack(LAYOUT[kind],data[:-4])


def bits(value, n):
    return [(value>>i)&1 for i in range(n-1,-1,-1)]


@dataclass(frozen=True)
class Timing:
    nominal: int
    data: int
    dynamic: int
    fixed: int

    def us(self, mbps=5):
        # BRS switches at the nominal sample point. CRC delimiter changes
        # back at the data sample point. Charge an extra nominal bit above
        # a whole BRS and whole data-rate delimiter to cover this split.
        return (self.nominal+1+self.data/mbps)/(1-103e-6)


def count(can_id, payload):
    """Count exact dynamic stuff bits to the CRC field for a healthy attempt.

    Fixed stuff makes SBC/CRC durations independent of the controller CRC
    contents. No controller CRC bits or ACKs are fabricated by the application.
    """
    assert 0<=can_id<2048
    nominal = [0]+bits(can_id,11)+[0,0,1,0,1]  # SOF, base ID, RRS IDE FDF res BRS
    data = [0]+bits(DLC[len(payload)],4)  # error active, then DLC
    for b in payload:
        data += bits(b,8)
    run = 0
    prev = None
    stuff = [0,0]
    for j,part in enumerate((nominal,data)):
        for i,b in enumerate(part):
            run = run+1 if prev==b else 1
            prev = b
            if run==5 and not (j==1 and i==len(part)-1):
                # At the data/CRC boundary the first fixed bit supplies
                # the complement instead of a second dynamic stuff bit.
                prev = 1-b
                run = 1
                stuff[j] += 1
    crc_bits = 17 if len(payload)<=16 else 21
    fixed = 1+(4+crc_bits)//4
    return Timing(len(nominal)+stuff[0]+12,len(data)+stuff[1]+4+crc_bits+fixed+1,
                  sum(stuff),fixed)


def upper(size, mbps=5):
    """Payload-independent upper. Include BRS mix and one stuffed boundary."""
    d = 5+8*size
    c = 17 if size<=16 else 21
    t = Timing(17+4+12, d+ceil(d/4)+1+4+c+1+(4+c)//4+1,0,0)
    return ceil(t.us(mbps))


def old_upper(size):
    return 40+ceil((5+8*size+ceil((5+8*size)/4)+36)/5)


def fixtures():
    assert crc(b'123456789')==0xe3069283
    for n in (3,4,6):
        cmd = command(9,65537,[5010]+[0]*(n-1),unload=(1<<n)-2)
        for can_id, data in ((COMMAND,cmd),(EPOCH,stamp(9,65537,cmd)),
                             (STATUS+n-1,status(9,65537,65537)),(DIAG,diagnostic(9,42)),(EVENT,event(9,1))):
            t = count(can_id,data)
            assert t.us()<=upper(len(data))
            yield dict(n=n,can_id=f'0x{can_id:03x}',length=len(data),message=data.hex(),
                       nominal_bits=t.nominal,data_bits=t.data,stuff=t.dynamic,fixed=t.fixed,
                       trial_us=round(t.us(),5),upper_us=upper(len(data)),status='HOLD')
    for index in range(16):
        for size in DLC:
            for b in (0,1,0x55,0xaa,0x78,0x87,0xff):
                assert count(STATUS+index,bytes([b])*size).us()<=upper(size)
