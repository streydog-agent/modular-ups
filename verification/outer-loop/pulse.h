/* Offline only. V, A, ohm, microsecond, microfarad, microhenry. */
#ifndef UPS_PULSE_H
#define UPS_PULSE_H
typedef struct { double rc, cc, hf, gm, gain, ramp, period, latency, pulse, zero; } Driver;
typedef struct { double main, delta, valley; } Memory;
typedef struct { double average, hi, peak, ton, fall, reverse, rms2, peak_comp; } Wave;
Wave pulse(const Driver *, Memory *, double vl, double vh, double L,
           double target, double ss);
void integrate(const Driver *, Memory *, double *, int n, double vl, double vh,
               double L, double target, double ss, double *history);
#endif
