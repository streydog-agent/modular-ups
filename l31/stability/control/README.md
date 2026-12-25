# Independent controller calculations

All parts, gains, timing and filter values below are analysis inputs. No code here targets a device. This study uses the L3.1 files at commit `648276c`. Frequency in Hz, angular frequency in rad/s and other quantities in SI unless noted.

## M11 current loop

[TI LM5170-Q1, SNVSAQ6D, August 2021](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) §§7.5, 8.3.9 and 9.1.2–4, equations 14, 24–26 and 29 establish the averaged current loop. Rev D §14 uses the same parameters. The L3.1 M11 pin study shows R528 and C516 in series with C517 in parallel at COMP1. All three values remain TBD. U506 is an unresolved sense protection block. R609/C601 at ISETA give a nominal 1 µs command filter, outside the local feedback loop. R523 grounds SYNCIN. C501 lies upstream of Q_ISO. D503 feeds C502 before D504.

```
Zcomp = (R528 + 1/(s C516)) || (1/(s C517))
Ti = (50 × 0.005 × 0.001 × gain_multiplier) Zcomp / [(1/9.6) (R + s L)]
     × exp[−s (50 ns + d/fs)] / [(1+s/ωCS)(1+s/ωgm)] × Hprotect
```

Use continuous conduction and a stiff high port. Ignore the gm amplifier’s >5 MΩ resistance. Approximate the datasheet 10 MHz sense and 4 MHz gm bandwidths as single poles, with a 50 ns comparator delay. The additional 0, 0.5 or 1 cycle delay is a **sensitivity to unknown PWM timing**. The result with zero extra delay for 30.6 nF is 55.2° phase margin. Half a cycle lowers it to 47.9°. The comparison does not establish the actual modulator phase. The 95.3 kΩ and 1 nF ramp approximate the nominal equation 14 design. Unmodeled ramp slope and transconductance enter the assumed 0.8/1/1.2 loop gain factor. The sweep varies 54.4/68/81.6 µH, 15/25/60 mΩ including the 5 mΩ shunt, 90/100/110 kHz and either unity or a trial 20 kHz protection pole. No assertion that this spans real tolerances. R and L describe the local plant in this model.

[Inner.csv](Inner.csv) has 1,458 rows. Crossover is unity open-loop gain. Gain margin is the inverse gain at the first −180° crossing in dB. A blank means none was found below half the switching rate. Values approaching that frequency have lower credibility. Minimum margins across these artificial stresses, with the additional 20 kHz pole and one cycle of delay, are 11.4° / 2.3 dB for 890 Ω, 3.06 µF, 30.6 nF, 34.9° / 5.4 dB for 890 Ω, 3.06 µF, 3.3 nF and 56.9° / 10.3 dB for **534 Ω, 5.10 µF, 3.3 nF**. The third choice preserves the compensation zero at 58.4 Hz. The ≥50° / ≥8 dB targets require measurement. Model the shunt parasitics, sense protection, magnetics under bias, rectifiers, ramp and sampling first. Check noise and peak limiting before selecting components.

[Input.csv](Input.csv) is a separate battery harness check. With a fixed short-term current command and fixed output voltage, a series input disturbance sees approximately `Zreg = (R+sL)(1+Ti)`. Compare against `Zfeed = (Rfeed+sLfeed) || (ESR + 1/(s C501))`. This regulator behaves approximately as a current sink at low frequency. The BUS48 inverter negative resistance does not describe this input. Assume 25 mΩ downstream of the cut. Trial leads and battery are 10/50/100 mΩ, 0.5/2/5 µH. C501 is 376/470 µF with 5/20 mΩ ESR. Across 1 Hz–45 kHz and the listed converter corners the maximum |Zfeed/Zreg| is 0.929, 0.481 and 0.681 respectively in the three compensation families. The largest ratios occur near 3.7 kHz. This finite-band check omits cell dynamics, the battery protection circuit, other battery loads and outer-loop command coupling. The RLC values are exploratory.

## Sampled supervisor and actuator limit

[Sampled.csv](Sampled.csv) uses the same gain schedule as the [port analysis](../port/README.md). Here an ideal instantaneous aggregate constant-power load (CPL) cancels the equal source power slope. The model uses one power actuator, normalized in A by dividing by the equilibrium voltage. Its time constant τ is 1/(2π fi), where fi is 3 or 5 kHz. Each delayed command u is held over T = 1 ms. With x the actual change of delivered power divided by equilibrium voltage, v the measured change in bus voltage, vc the bank voltage change and G = P/V²,

```
a = exp(−T/τ)                 β = (1−a) τ
x[k+1]  = a x[k] + (1−a) u[k]
vc[k+1] = vc[k] + (β x[k] + (T−β) u[k])/C
v[k]    = vc[k] + ESR x[k]
cmd[k]  = scale ((G−Kp) v[k] + j[k] − G F(z) v[k])
j[k+1]  = j[k] − T Ki v[k]
u[k]    = cmd[k−d]            d = 0, 1 or 2 ticks
```

The positive G term comes from §17 multiplying the requested current by the measured bus voltage. F is either zero for a frozen baseline, or a 20 Hz first-order low pass mapped with the bilinear transform. Gains refer to aggregate bus amperes per volt. The command scale 0.8/1/1.2 represents a sensitivity to plant gain. The grouped rosters share a lumped plant, so repeated 1,500 W entries do not imply independent validation of different chains. The integrator is forward Euler. Transport excludes the hold. At 3 ms the command must expire.

The program forms the closed-loop state matrix column by column. With U=(1−a)/(z−a), the open return ratio including both the multiplication and sensed load-current terms is

```
L(z) = scale z^(−d) [(T−β+βU)/(C(z−1)) + ESR U]
       × [Kp + Ki T/(z−1) − G(1−F(z))]
```

All 2,268 matched-bank cases gave pole radii ≤0.983, minimum phase margin 64.46° and minimum gain margin 14.82 dB. These margins refer to the combined commanded power loop with a flat CPL and no notch. The 7.47–18.33 Hz crossover span exceeds the nominal 10–15 Hz objective. A wrong bank selection can lower phase margin to 36.3° or gain margin to 4.29 dB. Verify the bank ID and effective C, schedule the gains and inhibit on loss of the pod.

[Resonance.csv](Resonance.csv) independently checks the synthetic voltage-dependent inverter load in Filters.csv. It integrates the continuous linear plant exactly over a held command via a matrix exponential. The inverter current state tracks −Gi vi at 200 Hz, where vi is its local input voltage. The 100 W untracked auxiliary load stays at the source. The line current flows through the trial series RL feeding an ESR capacitor and the inverter current sink. The controller samples line current, measures bus voltage, then applies digital filters, PI, transport and hold. The unstable 300 W example at 2 ms, 120 Hz feedforward and 5 kHz actuator has a pole radius of 1.00686, or +6.84/s at 203.9 Hz. The difference from the continuous frequency calculation reflects the explicit sample and digital filters. 3 ms cases illustrate the timeout boundary only.

[Periodic.csv](Periodic.csv) integrates an averaged large-signal case at 25 µs. For unbuffered power `Pload=100+(Pac/0.8)(1+cos(2π120t))` and a 3 kHz actuator, solve `Vbus²−Vc Vbus−ESR(Psource−Pload)=0` on the positive high-voltage branch. Use an exact actuator average over each substep and an explicit midpoint capacitor update. The software controller uses scheduled nominal mean plus PI and optionally filtered measured load current. Its delivered-power request is limited to [0, roster floor] as a **stress case** with 25 ms tracking antiwindup. This treats the lower bound as available power at full command. Actual saturation can occur elsewhere. The model is independent of the §40 allocator. No lower efficiency is used as a dispatch divisor.

* `mean` freezes load-current feedforward at its nominal baseline. `lp20` filters measured current at 20 Hz. `notch` adds a DC-normalized pair of zeros at 120 Hz with poles at the same angle and radius 0.94 on measured voltage (both feedback and multiplication) and current ahead of the low pass. It leaves independent protection untouched. The notch and the port study’s continuous comparison differ away from 120 Hz.
* Starting samples align with peak demand. Report the last 100 ms of a 1 s run. The 120 Hz drive repeats against the sample clock every 25 ms. Final 50 ms repeats differ by <1 µV. Halving the integration step changed Vpp by <23 µV. [Trace.csv](Trace.csv) contains the last 25 ms at high reference, minimum C and one tick of delay. Its W columns are held commands after clipping.
* The mean can shift due to antiwindup. A low peak created by a depressed mean is no design credit. Ignore the extrapolated trajectory after a protective action would occur. Inverter input filter resonances, PWM ripple, dispatch slew, per-source clipping, tracking dispersion, transients, brake switching, startup, fault actions, nonlinear appliances and asynchronous sampling are outside this periodic model. Check the existing [step study](../../analysis/Steps.csv) separately.

[Notched.csv](Notched.csv) repeats the 1,134 matched-bank, 20 Hz feedforward linear cases with the digital notch used in Periodic.csv. Because load current is proportional to bus voltage in this incremental model, both signals can use one set of filter states. All closed-loop pole radii remain below 0.983. The minimum PM and GM are 62.975° and 13.742 dB. The code checks every negative-real-axis crossing on the frequency grid, excluding the notch zero. The notch does not resolve the unstable wide-feedforward case of Resonance.csv.
