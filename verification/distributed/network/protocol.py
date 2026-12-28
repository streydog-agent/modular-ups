"""B5 RAM-only frames and reproducible C and Cortex M4 fixtures."""
from pathlib import Path
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
LEGACY=HERE.parents[2]/"firmware/controls/network"
sys.path.insert(0,str(LEGACY))
# Reuse ONLY the CRC-32C primitive and CAN FD DLC and bit counting.
from wire import crc, count, upper

OBS, OFFER, COMMIT, READY, STORED, SEEN, REPORT=0x20,0x40,0x50,0x100,0x120,0x140,0x180
SESSION=0x100000001
EPOCH=65537


def encode(identifier, body):
    return body+pack("<I",crc(pack("<H",identifier)+body))


def example(n,origin=0,epoch=EPOCH,handoff=False):
    roster=crc(bytes((n,n,2))+b"".join(pack("<I",0x410000+p) for p in range(1,n+1)))
    cap=640 if n==3 else 400
    prior=[cap-16]+[cap]*(n-1)+[0]*(4-n)
    current=[cap]*n+[0]*(4-n)
    age=68 if origin else 123
    if origin or handoff:
        current=[0,160,0,0]
        prior=[0,144 if origin else 160,0,0]

    sense=(24000,-32768,-32768,0x1f) if origin else (48000,11500,11000,0x5f)
    sample=encode(OBS+origin,pack("<QIBHhhB",SESSION,epoch,age,*sense))
    other=encode(OBS+origin,pack("<QIBHhhB",SESSION,epoch,age,sense[0]-1,*sense[1:]))
    binding=roster^int.from_bytes(sample[-4:],"little")

    def command(q,epoch=epoch,ident=binding,age=age):
        return encode(OFFER,pack("<QII4HBBH",SESSION,epoch,ident,*q,n,origin,age))

    offer=command(current)
    token=pack("<QI",SESSION,epoch)+offer[-4:]
    changed=prior[:]
    changed[1]-=16
    changed[0]+=16
    # Keep the first request legal. The second rise here is beyond the local
    # operating ceiling. A separate host case lifts it from a lower base.
    two=current[:]
    two[1]+=1
    messages=dict(sample=sample,other=other,offer=offer,commit=encode(COMMIT,token),
                  ready=[encode(READY+p,token+pack("<HH",cap,0x5f)) for p in range(1,n)],
                  stored=[encode(STORED+p,token) for p in range(1,n)],
                  seen=[encode(SEEN+p,token) for p in range(1,n+1)],
                  two_up=command(two),mixed=command(changed),over=command([641]+current[1:]),
                  roster=command(current,ident=binding^1),late_sample=command(current,age=126),
                  replay=command(current,epoch=EPOCH-1),wrapped=command(current,epoch=1))
    return roster,prior,current,messages


def frames(n,origin=0):
    _,_,_,msg=example(n,origin)
    x=100*(n-3)
    yield "measurement",OBS+origin,0,msg["sample"]
    yield "offer",OFFER,220,msg["offer"]
    for i,data in enumerate(msg["ready"]):
        yield "ready",READY+i+1,375+100*i,data
    yield "commit",COMMIT,605+x,msg["commit"]
    for i,data in enumerate(msg["stored"]):
        yield "stored",STORED+i+1,730+x+100*i,data
    actor=origin or 1
    for i,sender in enumerate(p for p in range(1,n+1) if p!=actor):
        yield "seen",SEEN+sender,1050+2*x+100*i,msg["seen"][sender-1]
    # One rotating telemetry slot. It never renews command or sample age.
    rid=REPORT+1+(EPOCH%n)
    body=pack("<QII6h",SESSION,EPOCH,25600,10647,5100,5400,4000,350,310)
    yield "report",rid,1375+3*x,encode(rid,body)


def schedule(n):
    epoch=1500+500*(n-3)
    busy=0
    prior=0
    for name,identifier,start,data in frames(n):
        d=count(identifier,data)
        size=len(data)
        worst=upper(size,5)
        assert d.us()<=worst and start>=prior
        prior=start+worst
        busy+=worst
        yield (n,name,hex(identifier),size,data.hex(),start,d.nominal,d.data,
               round(d.us(),3),worst,prior,upper(size,2),"HOLD")
    assert prior<epoch
    slow=sum(upper(len(data),2) for _,_,_,data in frames(n))
    assert slow>epoch
    print(f"N={n} reserved wire {busy}/{epoch} us ({100*busy/epoch:.1f}%), 2 Mbit/s rejected at {slow} us")


def initializer(value):
    if isinstance(value,(bytes,list)):
        return "{"+",".join(initializer(v) for v in value)+"}"
    return str(value)


def headers(tmp):
    table=[crc(bytes([i^255]))^0xff000000 for i in range(256)]
    assert table[0]==0 and table[1]==0xf26b8303
    (tmp/"crc_table.h").write_text("static const uint32_t table[1][256]="+initializer([table])+";\n")
    text="""typedef struct {
    Round cold;
    uint8_t sample[24], other[24], offer[32], commit[20], ready[3][24], stored[3][20], seen[4][20];
    uint8_t two_up[32], mixed[32], over[32], roster[32], late_sample[32], replay[32], wrapped[32];
} Fixture;
static const Fixture fixtures[]={
"""
    for i in range(6):
        n=3+i%2
        origin=2 if 2<=i<4 else 0
        counter=EPOCH+(i>=4)
        roster,prior,current,msg=example(n,origin,counter,i>=4)
        allowed=[640 if n==3 else 400]*n+[0]*(4-n)
        text+=f"{{.cold={{.session={SESSION}ULL,.epoch={counter},.roster={roster}u,.prior={initializer(prior)},"
        text+=f".ceiling={initializer(allowed)},.n={n},.leader={n},.pilot=2,.origin={origin},.age={68 if origin else 123}}},\n"
        text+="".join(f".{key}={initializer(value)},\n" for key,value in msg.items())+"},\n"
    (tmp/"fixtures.h").write_text(text+"};\n")


def run(full):
    with TemporaryDirectory() as folder:
        tmp=Path(folder)
        headers(tmp)
        opts=["-O2","-Wall","-Wextra","-Werror","-std=c11","-I",tmp,HERE/"round.c",HERE/"replay.c"]
        subprocess.run(["cc",*opts,"-DHOST","-fsanitize=undefined","-fno-sanitize-recover",
                        "-o","bench"],cwd=tmp,check=True)
        subprocess.run([tmp/"bench"],cwd=tmp,check=True)
        if not full:
            return
        arm="arm-none-eabi-"
        subprocess.run([arm+"gcc",*opts,"-mcpu=cortex-m4","-mthumb","-mfloat-abi=soft",
                        "-ffreestanding","-fno-builtin","-nostdlib","-ffunction-sections","-fdata-sections",
                        "-Wl,--gc-sections,--build-id=none,-Ttext=0x08000000,-e,profile",
                        "-lgcc","-o","probe.elf"],cwd=tmp,check=True)
        subprocess.run([arm+"objcopy","-O","binary","probe.elf","probe"],cwd=tmp,check=True)
        code=(tmp/"probe").read_bytes()
        listing=subprocess.check_output([arm+"nm","probe.elf"],cwd=tmp,text=True)
        entry,=[int(line.split()[0],16) for line in listing.splitlines() if line.endswith(" profile")]
        assert len(code)<65536
        print("Cortex M4 instruction probe, bytes including fixtures",len(code))
        for n in (3,4):
            for station in (1,n):
                totals=[measure(code,entry,n+(station<<4)+(stage<<8)) for stage in range(5)]
                instructions,stack=totals[-1]
                use=[b[0]-a[0] for a,b in zip([(0,0)]+totals,totals)]
                print(f"N={n} slot {station} count by phase {use}, {instructions} instructions, "
                      f"{stack} stack bytes, {instructions*3/160:.1f} us at 3 cycles/instr")
                assert len(use)==5 and min(use)>0


def measure(code,entry,arg):
    import unicorn as uc
    from unicorn.arm_const import UC_CPU_ARM_CORTEX_M4, UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR
    core=uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_MCLASS|uc.UC_MODE_THUMB)
    core.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
    flash,ram=0x08000000,0x20000000
    core.mem_map(flash,131072,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
    core.mem_map(ram,32768,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    core.mem_write(flash,code)
    core.reg_write(UC_ARM_REG_R0,arg)
    core.reg_write(UC_ARM_REG_SP,ram+32768)
    core.reg_write(UC_ARM_REG_LR,flash+65537)
    tally=0
    low=ram+32768
    def instruction(*_):
        nonlocal tally
        tally+=1
    def write(cpu,access,addr,size,value,data):
        nonlocal low
        assert ram<=addr and addr+size<=ram+32768
        low=min(low,addr)
    core.hook_add(uc.UC_HOOK_CODE,instruction)
    core.hook_add(uc.UC_HOOK_MEM_WRITE,write)
    core.emu_start(entry|1,flash+65536,count=200000)
    assert tally<200000 and core.reg_read(UC_ARM_REG_R0)==1,(arg,tally,core.reg_read(UC_ARM_REG_R0))
    return tally,ram+32768-low
