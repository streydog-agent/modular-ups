"""Cortex-M4 instruction-level boot and failure tests. No physical interfaces."""
import unicorn as uc
from unicorn.arm_const import UC_CPU_ARM_CORTEX_M4,UC_ARM_REG_SP
from struct import unpack_from,pack
from readback import FLASH,RAM,HOLD

DEVICE_REGISTERS={
    0xe0042000:0x20000469,  # DBGMCU_IDCODE
    0x1fff75e0:512,0x1fff7500:0,
    0x1fff7590:0x777,0x1fff7594:0x1234,0x1fff7598:0x5678, # synthetic UID
    0x40021094:0x0c000000,0x40022020:0xffeffcaa,0x40021008:5}

def run(data,substitutions,trap):
    assert uc.__version__=='2.1.4'
    cpu=uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_MCLASS|uc.UC_MODE_THUMB)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
    cpu.mem_map(FLASH,0x80000,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
    cpu.mem_write(FLASH,data)
    cpu.mem_map(RAM,0x8000,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    cpu.mem_write(RAM,b'\xa5'*0x8000)
    for base in (0x1fff7000,0x40021000,0x40022000,0xe0042000):
        cpu.mem_map(base,4096,uc.UC_PROT_READ)
    for address,value in (DEVICE_REGISTERS|substitutions).items():
        cpu.mem_write(address,pack('<I',value))
    sp,reset,exception=unpack_from('<III',data)
    cpu.reg_write(UC_ARM_REG_SP,sp)
    count=0
    lowest=sp
    writes=0
    def instruction(cpu,addr,size,user):
        nonlocal count
        count+=1
    def write(cpu,mode,addr,size,value,user):
        nonlocal writes,lowest
        # Abort every store outside the mailbox and stack.
        assert RAM<=addr and addr+size<=sp
        if addr>=RAM+56:
            lowest=min(lowest,addr)
        assert addr<RAM+56 or addr>=RAM+0x4000
        writes+=1
    cpu.hook_add(uc.UC_HOOK_CODE,instruction)
    cpu.hook_add(uc.UC_HOOK_MEM_WRITE,write)
    cpu.emu_start(exception if trap else reset,FLASH+len(data),count=2000000)
    words=unpack_from('<14I',cpu.mem_read(RAM,56))
    assert count<2000000 and words[-1]==0
    return words,count,writes,sp-lowest

def campaign(role,data):
    rows=[]
    for name,regs,expected,corrupt in [
        ('reset',{},HOLD,None),('wrong die',{0xe0042000:0x468},1,None),
        ('wrong flash',{0x1fff75e0:256},1,None),('wrong package',{0x1fff7500:2},1,None),
        ('no UID',{k:0 for k in range(0x1fff7590,0x1fff759c,4)},2,None),
        ('alternate boot',{0x40022020:0xffffffff},3,None),
        ('PG10 becomes GPIO',{0x40022020:0xefeffcaa},3,None),
        ('PB8 bypassed',{0x40022020:0xfbeffcaa},3,None),
        ('hardware IWDG',{0x40022020:0xffeefcaa},3,None),
        ('BOR mismatch',{0x40022020:0xffeff8aa},3,None),
        ('IWDG',{0x40021094:1<<29},4,None),('WWDG',{0x40021094:1<<30},4,None),
        ('nonreset clock',{0x40021008:15},5,None),
        ('wrong role',{},6,520),('stale pin contract',{},6,524),
        ('nonzero profile',{},6,536),('bad CRC',{},7,-1),('exception',{},10,None)]:
        image=bytearray(data)
        if corrupt is not None:
            image[corrupt]^=1
        words,count,writes,stack=run(bytes(image),regs,name=='exception')
        assert words[0]==expected,(name,words)
        if name=='reset':
            assert words[1]==role and words[11]==int.from_bytes(data[-4:],'little') and words[12]==255
        rows.append(dict(device='U'+str(role),case=name,state='HOLD' if expected==HOLD else expected,
             selftest_mask='unread' if name=='exception' else hex(words[12]),instructions=count,
             low_water_bytes_below_SP=stack,SRAM_writes=writes,peripheral_writes=0,authorized_W=words[-1]))
    return rows
