/* Offline plant and controller model. No pin access or permission logic. */
#ifndef UPS_PLANT_H
#define UPS_PLANT_H
#include "pulse.h"

/* Marshalled by bridge.py. All time quantities in microseconds except
   explicit SI controller coefficients. Power W, L uH, C uF, R ohm. */
enum Setting {
    frame_us, transit_us, sense_us, event_us, h_us, duration_us, mask, mode,
    rise_us, watts0, watts1, ac_phase, hz, inv_eta, idle_w, ac_wire, ac_ind,
    ac_bulk, ac_esr, head_bulk, head_esr, head_path, segment, aux_per_tap,
    dc_load, ext_w, pri_bulk, pri_esr, run_path, head_start, meter_error,
    fb_hz, zero_hz, slope, ff_lead, ff_scale, adc_lsb, total_tracking, command_rc,
    local_esr, local_bulk, link_r, link_l, input_esr, input_bulk, efficiency,
    adc_omega, adc_q, offset_a, gain_a, test_mass, gap, cold_post, run_limit, precharge, detect, gate,
    cross, ramp_up, final_gate, receiver_tau, receiver_error, ctrl_supply,
    pilot_floor, pilot_rise_w, pilot_raise_us, line_bias, release_after_us, release_rate, adc_amp_lsb, extra_us, skip, stop_us, lost, retained, gate_stop, export_stop, ac_stop, front_stop, abort_us, drop_idle, soft_time,
    pack0, fast0, slow0, tau0, force0, lead0, cap0, nominal0, L10, L20,
    pack1, fast1, slow1, tau1, force1, lead1, cap1, nominal1, L11, L21,
    pack2, fast2, slow2, tau2, force2, lead2, cap2, nominal2, L12, L22,
    settings
};
enum Output {
    usec, bank, bus, pin, source, load, load_pin, primary_pin, demand,
    vavg, readback, request, integral, setpoint, capacity, curtailed, recoil,
    feeder, series, feed_order, gate_ok, confirm, verdict, limit_us, residual, wire, selector_w, res_j, fet_j,
    c0, excitation0, current0, phase0, valley0, on0, peak0, post0, battery0,
    local0, tap0, export0, cable0, bulk0, hot0, down0, input0,
    c1, excitation1, current1, phase1, valley1, on1, peak1, post1, battery1,
    local1, tap1, export1, cable1, bulk1, hot1, down1, input1,
    c2, excitation2, current2, phase2, valley2, on2, peak2, post2, battery2,
    local2, tap2, export2, cable2, bulk2, hot2, down2, input2,
    outputs
};

typedef struct {
    Memory leg[2];
    double next, command, ref, duty, excitation, avg, pulse_peak, valley, on;
    double post, ib, post_amps, vpol, ein, low, cap, nominal, duty_gain;
    double eff, tap, hv, capacitor, output, q_in;
    double high, leg_rms, peakbar;
} Module;

typedef struct {
    double primary, amps, vin, resistor, trig, order, proved, valid, sense;
    double over, resistor_j, linear_j, q12_j;
    int code, n, held;
} T4;

typedef struct {
    double a[32], b[32], integral, target, request, avg, feed, last_meas;
    double clipped;
    int head;
} Control;

int simulate(const double *, const Driver *, int, double *, int, double *);
#endif
