"""B4 host-only reproduction. No product target or physical output."""
import argparse
import csv
import io
import subprocess
from tempfile import TemporaryDirectory
from math import sqrt

import plant as p
from run import Block, Start, TRANSFER, GUARD, PILOT, LEADER, wire, check_shadow, observation


def report(name, titles, rows):
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator="\n")
    cols=titles.split()
    writer.writerow(cols)
    for row in rows:
        assert len(row)==len(cols),(name,row,cols)
        writer.writerow(f"{v:.6f}" if isinstance(v,float) else v for v in row)
    path=p.HERE/(name+".csv")
    data=stream.getvalue().encode()
    if args.write:
        path.write_bytes(data)
    assert path.read_bytes()==data,path


def pins():
    """Pin uniqueness, completeness, legacy transitions and shared B5 edges."""
    index={}
    for row in p.table(p.HERE/"Pins.csv"):
        a,b=row["pins"].split(),row["nets"].split()
        assert len(a)==len(b) and row["condition"]
        for dev in row["device"].split():
            for pin,net in zip(a,b):
                assert (dev,pin) not in index
                index[dev,pin]=net
    assert {int(pin) for dev,pin in index if dev=="U2202"}==set(range(1,65))
    for dev,count in (("U2201",16),("U2103",14),("U25F",24),("U2120",8),("U2122",8),("U98611",8)):
        assert all((dev,str(i)) in index for i in range(1,count+1))
    expected={("U2103","8"):"CS_N",("U2103","9"):"ADC_DI",("U2103","10"):"ADC_DO",
              ("U2103","11"):"SCLK",("U2202","34"):"NC",("U2202","42"):"AC_REQ_A",
              ("U2202","43"):"AC_REQ_B",("U2201","15"):"CLK_R_ISO",("U25F","12"):"NC"}
    for row in p.table(p.B/"network/Pins.csv"):
        if row["device"]=="U2202":
            for pin,net in zip(row["pins"].split(),row["nets"].split()):
                expected[row["device"],pin]=net
    for key,net in expected.items():
        assert index[key]==net,key
    for row in p.table(p.ROOT/"electronics/Supervisor/Pins.csv"):
        if row["reference"]=="U2202" and int(row["pin"]) in (5,8,9,10,11,12,13,18,19,20,21,45,46,52,53,54):
            assert index["U2202",row["pin"]]==row["net"]
    for row in p.table(p.ROOT/"electronics/interfaces/Pins.csv"):
        if row["Ref"] in ("R2101","R2102") and row["Pin"]=="3":
            assert index[row["Ref"],"4"]==row["Net"] and index[row["Ref"],"3"]!=row["Net"]


def review():
    # Issue #107, unchanged wire implementation. Reconstruct frames from plant.
    with TemporaryDirectory() as folder, io.BytesIO() as frames:
        tmp=p.Path(folder)
        wire.headers(tmp)
        net=p.B/"network"
        subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                        "-fsanitize=undefined","-fno-sanitize-recover","-I",tmp,"-I",net,
                        p.HERE/"review.c",net/"round.c","-o",tmp/"probe"],check=True,cwd=tmp)
        run=Start(stream=frames).run()
        assert run.stop=="deliberate stop"
        subprocess.run([tmp/"probe"],input=frames.getvalue(),cwd=tmp,check=True)
    return run


def guards():
    assert PILOT==2 and LEADER==3 and PILOT!=LEADER
    n=TRANSFER-1
    base=observation(n,47596,280)
    assert wire.upper(len(base),5)==91
    assert 91<105 and 105+91<220
    assert 902+91<=1500
    assert check_shadow(base,n,47600,196)
    # B5 sampled pilot at 24 V, transfer at 48 V. Keep false permit defeated.
    assert not check_shadow(observation(n,48000,11500,11000),n,24000,196)
    for bank,total,load in ((48000,270,0),(47596,-1,0),(47596,1001,0),(47596,270,120)):
        assert not check_shadow(observation(n,bank,total,load),n,47600,196)
    assert not check_shadow(base,n+1,47600,196)
    assert not check_shadow(base,n,47600,197)
    assert not check_shadow(observation(n,47596,280,age=123),n,47600,196)
    for i in range(8*len(base)):
        corrupt=bytearray(base)
        corrupt[i//8]^=1<<(i%8)
        assert not check_shadow(corrupt,n,47600,196)
    assert p.UV_MIN>26.8 and p.UVF_MIN>p.PG_MIN>9
    assert p.UVF_MAX<p.UV_MIN and p.PG_MAX<p.UV_MIN and p.OV_MAX<60
    assert p.SLEW_HI*p.C_AUX+.010 <1.84
    assert abs(p.I_LIMIT-13.5)<.001
    assert p.I_LIMIT<450/.85/45*sqrt(1.5)
    # One original CPU stroke at 130 us. No further stroke until 255.
    assert 91+4200*3/160+10+3<196
    assert 196+810*3/160+3<220<196+810*5/160+3
    assert 1002.54+810*3/160+3<1500
    print("Overlap accepted. 192 altered shadow bits, replay, late data and 24/48 V false permit rejected")


def corners():
    for c in p.CAPS:
        for post,gain,eff in ((25.6,p.GAIN_LO,.75),(26.8,p.GAIN_HI,.96)):
            r=Start(c,post,gain,eff).run()
            assert r.stop=="deliberate stop" and r.received==GUARD and r.ramp
            events={row[2]:row[0]/1e6 for row in r.rows}
            phases={row[1]:row[0]/1e6 for row in r.rows if row[2]=="enter"}
            pwm=phases["pilot voltage loop"]
            handoff=events["switch sense, retained integrator"]
            assert pwm<r.edge<r.warm<events["CAN ready, listener only"]<handoff<phases["share1"]
            assert phases["share3"]<phases["K2101 both"]<phases["AC cut B"]
            assert max(row[15] for row in r.rows)==1
            assert all(row[14]==0 for row in r.rows if row[3]<TRANSFER)
            assert all(row[5]==row[7]==0 for row in r.rows if row[3]<TRANSFER)
            change=[row[6] for row in r.rows if TRANSFER-GUARD<=row[3]<=TRANSFER]
            assert len(set(change))==1
            yield (c*1000,post,gain,eff,pwm,r.edge,r.warm,
                   events["CAN ready, listener only"],handoff,change[0],r.max_bus,r.vmin,
                   phases["K2403 overlap"]-phases["K2402 limited"],r.t,
                   r.energy_in,r.energy_out,r.bus,r.dock,p.HOLD)


def faults():
    for fault in ("bad pack","held charge","held fire","blank logic","P2 open","duplicate key",
                  "vacant middle","live bus","RX absent","welded K402","R414 short","first lock",
                  "welded K501","five at high tolerance","shorted bank","lost resistor","leak","low path R","K502 stuck",
                  "welded S7","lost S7","missing shadow","lost pilot","late endpoint","dark inverter","stalled fan","sense mismatch",
                  "stale remote","D504 failed","held reset","stuck start","wrong inverter","dock empty",
                  "PE open","AC backfeed","AC welded","welded main","blind LOAD","open RC pre",
                  "PRE stuck","open RC","AC absent","early outlet","line missing","missing final proof","as installed"):
        r=Start(fault=fault,actual=fault=="as installed").run()
        assert r.latch and r.stop!="deliberate stop" and not any(row[15] for row in r.rows)
        if fault in ("late endpoint","dark inverter"):
            assert r.phase=="active return" and r.received==0 and not r.remote
        if fault=="missing shadow":
            assert r.phase=="observe both ends" and r.received==0 and not r.remote
        if fault=="five at high tolerance":
            # The total of five +20% cans matches all six at nominal.
            # With equal total ESR and leakage the *entire* RC path aliases.
            healthy = Start(fault="loss@K501 bypass").run()
            assert abs(5*1.2*.0068-p.C_NOM)<1e-12
            assert r.t==healthy.t and r.bus==healthy.bus and not r.seq
            assert healthy.stop=="injected permission loss" and r.stop=="missing per-can continuity"
        if fault=="shorted bank":
            assert r.seq==0 and r.bus==0
        if fault=="as installed":
            assert not r.t and not r.bus and not r.seq
        if fault=="missing final proof":
            assert not r.dock and r.phase=="new start edge"
        yield (fault,r.phase,r.stop,r.t,r.seq,r.bus,r.pin,r.dock,int(r.remote),r.received,p.HOLD)


def stops(clean):
    # Independent state injections. Never assert a physical extinction from a dry veto.
    for phase,entry,bound in clean.leases:
        fails=[]
        for cause in ("loss","timeout"):
            r=Start(fault=cause+"@"+phase).run()
            assert r.latch and r.phase==phase and r.q==[0,0,0]
            assert abs(r.t-entry-(bound if cause=="timeout" else 0))<1e-8
            old=r.rows[-1]
            try:
                r.state("automatic return",.01)
            except Block as exc:
                assert str(exc)=="rearm denied"
            else:
                raise AssertionError("rearmed")
            assert old==r.rows[-1]
            fails.append(r.t)
        yield (phase,entry,bound,*fails,"no service permission",p.HOLD)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--check",action="store_true")
    mode.add_argument("--write",action="store_true")
    args=parser.parse_args()
    pins()
    guards()
    clean=review()
    report("Fire","post_V leakage_mA both_A one_A cap_J end_V available_ms margin_ms switch_margin_V decision",p.selector())
    report("Drains","cap_mF single_ohm replenish_mA stored_J at_450W_above_39_ms after_60s_V decision",p.discharges())
    report("Codes","line armed passive_ohm added_ohm low_V high_V guard_low_V guard_high_V margin_V decision",p.codes())
    report("Trace","t_us phase event epoch active s01 s02 s03 bank_V brick_in_V bias NTS_V endpoint_ready shadows remote AC_request veto decision",clean.rows)
    report("Corners","C_mF post_V gain efficiency PWM_loop_start_s UV_s enhanced_s endpoint_s transfer_s transfer_ticks max_V min_after_V NTS_pre_s stop_s export_J sink_J last_bank_V last_NTS_V decision",corners())
    report("Abort","phase start_s limit_s loss_latch_s timeout_latch_s access decision",stops(clean))
    report("Faults","fault phase reason time_s epoch bank_V brick_in_V NTS_V remote paired decision",faults())
    report("Launch","path C_uF post_V dark_mA R_slow_ohm high_A max_R_W elapsed_ms residue_V source_J stored_J resistive_J parasitic_J residual decision",p.launch())
    report("Pulse","case R_ohm delta_V I_A duration_ms I2t_A2s W_per_arm J_per_arm decision",p.currents())
    report("Dock","bank_V input_mF leakage_mA peak_A residual_V stored_J to_100mV_s total_s outcome decision",p.dock())
    report("Supply","state logic_W analog_W field_W isolated_in_W fan_W coils_W guard_W out12_W brick_loss_W UV_A feed_W total_W above_B2_W decision",p.supplies())
    report("Outlet","path source_V path_ohm monitor_W line_A line_loss_W useful_V useful_W required_A required_OEM_W PF80_A_no_path PF80_VA_no_path decision",p.outlet())
    report("Delivery","eff ripple DC_ohm crest_A RMS_A F2401_margin_A bank_low_V F2401_W R2102_W SUM_RMS_A F2101_W R2101_W available_W trunk_W collector_W bank_W controls_W wire_W required_W margin_W OEM_W_before_rating outlet_W_after_rating decision",p.delivery())
    report("Alternatives","model enclosure_L OEM_W headroom_W eff ripple DC_ohm pin_W inverter_loss_W common_W cable_W RMS_A F2401_margin_A bus_min_V static_margin_V DC_margin_W decision",p.alternatives())
    report("Burden","gain offset_V threshold_V line_V early_A series_W early_useful_W late_VA VA_margin decision",p.burden())
    report("Cuts","stages event source_LN foreign source_or_foreign_at_outlet service decision",p.cuts())
    report("Residual","C_mF start_V pending_W tail_J reserved_us incoming_J local_V proxy_V remaining_us decision",p.residual())
    report("Storage","case OEM_W eta ripple DC_ohm load_A load_margin_A sum_A sum_margin_A SUM_adverse_A DC_margin_W alarm_margin_V error_uW decision",p.storage())
    report("Bias","bank_V slew_Vps cap_A peak_W eFuse_J track_ms PG_ms decision",p.ride())
    report("Coils","temperature_C G2R_W G9EJH_W K501_K502_W room_to_A2_W bad_overlap_W decision",p.temperature())
    print(f"{len(clean.leases)} state loss and expiry challenges, no power or release")
