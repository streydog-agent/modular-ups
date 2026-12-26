"""Read-only bridge to the C11 receiver. Check every ABI offset at compile time."""
import ctypes as c
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOST = ROOT/'engineering/controls'
U8,U16,U32,I32,Bit = c.c_uint8,c.c_uint16,c.c_uint32,c.c_int32,c.c_bool
types = []

def struct(name,*groups):
    fields = [(field,t) for t,names in groups for field in names.split()]
    result = type(name,(c.Structure,),{'_fields_':fields})
    types.append(result)
    return result

Calibration = struct('Calibration',(U32,'serial version'),
    (I32,'c_offset_uv b_offset_uv c_ppm b_ppm series_ohm pullup_ohm'))
Shot = struct('Shot',(U32,'start_us token'),(I32,'code'),(U16,'falling_us'),
    (U8,'edges'),(U8*4,'readback'),(Bit,'rail flushed high_before high_after unchanged on_time'))
Monitor = struct('Monitor',(Calibration*2,'cal'),(U32,'next_us token last_us'),
    (I32*2,'contact_uv challenge_uv drop_uv ntc_ohm'),(U8,'slot frames'),(Bit,'initialized latched'))
Rating = struct('Rating',(U16,'mean_ma rms_ma peak_ma'))
Ripple = struct('Ripple',(U16,'ac_rms_ma above_mean_ma'),(Bit,'verified'))
BoardSpec = struct('BoardSpec',(U32,'id'),(Rating,'post boost branch'),(c.c_int,'power_mode'),(U32,'power_mw'))
Node = struct('Node',(U32,'serial calibration firmware'),(U16,'min_mv max_mv max_ma'),(U8,'slot'),
    (U32,'pack_id profile_id'),(BoardSpec,'board'),(U32,'policy_revision'),(c.c_int,'policy'),(U16,'programmed_ma'))
Evidence = struct('Evidence',(U32,'serial pack_id profile_id session'),(U16,'seq'),
    (U32,'board_id policy_revision age_us valid_for_us'),(Bit,'verified fresh revoked isolated'),
    (U16,'characterized_ma bms_ma post_low_mv loaded_high_mv current_low_ma current_high_ma '
         'floor_mv margin_mv resistance_high_mohm wiring_ma thermal_ma converter_ma reachable_command_ma '
         'auxiliary_high_ma tracking_ma branch_hot_ma efficiency_high_permille branch_floor_mv'),
    (Ripple,'post boost branch'),(Bit,'pickup_proven'),(U16,'nontrip_ma arrest_ma'))
CurrentBudget = struct('CurrentBudget',(U32,'battery_ma system_ma post_ma boost_ma command_ma '
                        'branch_mean_ma branch_mw'),(Bit,'isolated'))
Receiver = struct('Receiver',(Node*16,'nodes'),(U32,'session'),(U16,'seq'),
    (U16*16,'old old_upper old_high_mv old_efficiency old_floor_mv'),(U8,'n'),(Bit,'latched initialized'))

def compile_host(work):
    abi = ['#include "monitor.h"', '#include <stddef.h>']
    for t in types:
        name=t.__name__
        abi.append(f'_Static_assert(sizeof({name})=={c.sizeof(t)}, "{name}");')
        for k,_ in t._fields_:
            abi.append(f'_Static_assert(offsetof({name},{k})=={getattr(t,k).offset}, "{name}.{k}");')
    (work/'abi.c').write_text('\n'.join(abi)+'\n')
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-O2','-fPIC',
       '-fsanitize=undefined','-fno-sanitize-recover=all','-shared','-I',HOST,work/'abi.c',
       *(HOST/f for f in ('monitor.c','current.c','receive.c')),'-o',work/'receiver.so'],check=True)
    lib=c.CDLL(str(work/'receiver.so'))
    p=c.POINTER
    for fn,ret,args in [
        ('authorized_w',U32,[]), ('begin',Bit,[p(Monitor),p(Calibration),p(U32),p(Shot),Bit]),
        ('acquire',Bit,[p(Monitor),p(Shot)]),('check_age',Bit,[p(Monitor),U32]),
        ('crc32c',U32,[p(U8),U32]), ('budget',CurrentBudget,[p(Node),p(Evidence)]),
        ('cold',Bit,[p(Receiver),p(Node),p(Node),U32,U32,U32,Bit,Bit]),
        ('inspect',Bit,[p(Receiver),p(Evidence),U32,p(U8),U32,U32,U32,U32,Bit,Bit])]:
        f=getattr(lib,fn)
        f.restype,f.argtypes=ret,args
    assert not lib.authorized_w()
    return lib

def inspect(lib,r,e,payload,age=1,status=1,diag=1,ack=True,decay=False):
    if any(type(x)!=int or not 0<=x<=0xffffffff for x in [age,status,diag]):
        r.latched=True
        return False
    b=(U8*len(payload)).from_buffer_copy(payload)
    result=lib.inspect(r,e,len(e),b,len(payload),age,status,diag,ack,decay)
    assert not lib.authorized_w()
    return result
