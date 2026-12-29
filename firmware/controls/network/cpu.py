"""C11 validation and non-bootable instruction counts for the network study."""
from pathlib import Path
import subprocess

from wire import command, crc, stamp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COUNT = (3,4,6)


def headers(work):
    # Generate the byte table from an independent bitwise implementation.
    table = [crc(bytes([i^255])) ^ 0xff000000 for i in range(256)]
    assert table[0]==0 and table[1]==0xf26b8303
    slices = [table]
    for _ in range(3):
        slices.append([(v>>8)^table[v&255] for v in slices[-1]])
    body = ',\n'.join('{'+','.join(map(hex,r))+'}' for r in slices)
    (work/'crc_table.h').write_text('static const uint32_t table[4][256]={\n'+body+'};\n')
    vectors = {}
    def add(name,n,data):
        vectors.setdefault(name,{})[n]=data
    for n in COUNT:
        x = [5010]*n
        request = command(9,1,x)
        add('limit',n,command(9,1,[5500]*n))
        add('run',n,command(9,2,[33600//n]*n))
        add('off',n,command(9,3,[0]*n,unload=(1<<n)-1))
        add('isolated',n,command(9,1,[5500,0]+[5500]*(n-2),unload=2))
        add('request',n,request)
        add('tag',n,stamp(9,1,request))
        add('wrapped',n,stamp(9,65537,request))
        for name,msg in (('above',command(9,1,[5501]+x[1:])),
                         ('flags',command(9,1,x,flags=1)),
                         ('inconsistent',command(9,1,x,unload=1)),
                         ('unused',command(9,1,x+[1]))):
            add(name,n,msg)
            add(name+'_tag',n,stamp(9,1,msg))
    with (work/'vectors.h').open('w') as out:
        for name,records in vectors.items():
            out.write(f'static const uint8_t {name}[7][{len(records[3])}]={{\n')
            for n,data in records.items():
                out.write(f'[{n}]={{'+','.join(map(str,data))+'},\n')
            out.write('};\n')


def campaign(work, host, network=HERE):
    headers(work)
    source = network.parent
    opts = ['-std=c11','-Wall','-Wextra','-Werror','-O2','-I',source,'-I',work,
            network/'receipt.c',network/'exercise.c',source/'current.c',source/'receive.c',source/'monitor.c']
    subprocess.run(['gcc','-DHOST','-fsanitize=undefined','-fno-sanitize-recover',*opts,'-o',work/'review'],check=True,cwd=work)
    subprocess.run([work/'review'],check=True,cwd=work)
    if host:
        return []
    prefix = 'arm-none-eabi-'
    subprocess.run([prefix+'gcc',*opts,'-mcpu=cortex-m4','-mthumb','-mfloat-abi=soft',
                    '-ffreestanding','-fno-builtin','-ffunction-sections','-fdata-sections','-nostdlib',
                    '-Wl,--build-id=none,--gc-sections,-Ttext=0x08000000,-e,edge_trial,-u,prepare_trial,-u,head_trial',
                    '-lgcc','-o','review.elf'],check=True,cwd=work)
    subprocess.run([prefix+'objcopy','-O','binary','review.elf','memory'],check=True,cwd=work)
    subprocess.run([prefix+'size','review.elf'],check=True,cwd=work)
    syms = subprocess.check_output([prefix+'nm','review.elf'],text=True,cwd=work)
    where = {p[2]:int(p[0],16) for line in syms.splitlines() if len(p:=line.split())==3}
    data = (work/'memory').read_bytes()
    assert len(data)<65536
    return [emulate(data,where,name,n) for n in COUNT for name in ('prepare_trial','head_trial','edge_trial')]


def emulate(data,where,name,n):
    import unicorn as uc
    from unicorn.arm_const import UC_CPU_ARM_CORTEX_M4, UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR
    cpu = uc.Uc(uc.UC_ARCH_ARM,uc.UC_MODE_MCLASS|uc.UC_MODE_THUMB)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
    flash,ram = 0x08000000,0x20000000
    sp,stop = ram+32768,flash+65536
    cpu.mem_map(flash,0x20000,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
    cpu.mem_map(ram,32768,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    cpu.mem_write(flash,data)
    cpu.reg_write(UC_ARM_REG_R0,n)
    cpu.reg_write(UC_ARM_REG_SP,sp)
    cpu.reg_write(UC_ARM_REG_LR,stop+1)
    lowest = sp
    count = 0
    def instruction(cpu,addr,size,user):
        nonlocal count
        count += 1
    def store(cpu,mode,addr,size,value,user):
        nonlocal lowest
        assert ram<=addr and addr+size<=sp
        lowest = min(lowest,addr)
    cpu.hook_add(uc.UC_HOOK_CODE,instruction)
    cpu.hook_add(uc.UC_HOOK_MEM_WRITE,store)
    cpu.emu_start(where[name]|1,stop,count=200000)
    assert cpu.reg_read(UC_ARM_REG_R0)==1 and count<200000
    allowed,rate = {'prepare_trial':(350,160),'head_trial':(20,120),'edge_trial':(24,160)}[name]
    assert count<allowed*rate,(name,n,count)
    return dict(stations=n,fixture=name,instructions=count,stack_bytes=sp-lowest,allowance_us=allowed,
                core_MHz=rate,max_cycles_per_instruction=round(allowed*rate/count,3),peripheral_writes=0,status='HOLD')
