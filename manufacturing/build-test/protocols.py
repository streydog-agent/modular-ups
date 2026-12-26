"""BT01 proposed stimuli and decision windows. Values do not allow injection."""
fixtures = []
tests = []


def fixture(gate, issue, name, bench, stimulus, article, observer, limits):
    fixtures.append(dict(gate='G%02d' % gate, issue=issue, name=name, bench=bench,
                         stimulus=stimulus, article=article, observer=observer, required_bounds=limits))


fixture(1, 58, "Replica definition", "FX-GAUGE TOOL-INS", "Mass and spring limits", "Insulating replicas", "Load cell and guards", "Gravity, pinch, centre of mass, restraint and force")
fixture(2, 58, "Cold fit", "FX-GAUGE TOOL-MECH", "Index and travel gauges", "Replica row and case", "Independent stops", "Alignment, torque-free reaction, latch load, travel and fatigue")
fixture(3, 25, "Lot release", "FAB-CAM ASSY-SET", "Controlled documents", "One proposed lot", "Independent CAM audit", "Exact quantity, process limits and exclusions. No automatic build")
fixture(4, 26, "Dry inspection", "TOOL-INS TOOL-MECH", "Optical comparators", "Segregated serials", "Images and gauges", "No electrical contact. Approve receipt safety and residual custody first")
fixture(5, 26, "Isolated metrology", "H08-T TEST-C TEST-A TEST-V TEST-T TEST-R FX-PROG", "Floating references", "Keyed coupon or R0", "Independent hard inhibit", "Per-port V, A, J, time, leakage, isolation, bias, error and cut")
fixture(6, 27, "Interlock coupon", "H08-S FX-TRIP LAB-EMU LAB-SCOPE", "Split limited supplies", "No switching drive", "Independent pole proof", "Per-island inrush, leakage, SOA, dwell, ramp, retained transfer and bleed")
fixture(7, 28, "Single conversion", "LAB-EMU FX-TRIP LAB-SCOPE TEST-A TEST-T TEST-R", "Remote bounded post", "One contained source", "Isolated sink and veto", "V, mean, RMS, crest, slew, phase, temperature, load, arrest and exposure")
fixture(8, 29, "DC interruption cell", "FX-TRIP LAB-EMU LAB-SCOPE LAB-QA", "Two isolated feeds", "Enclosed fault article", "Backup cuts and optics", "Prospective waveform, L/R, I²t, arc, dielectric, SOA, barrier, backup time")
fixture(9, 30, "Replication review", "LAB-QA", "Single-unit evidence", "Proposed delta lot", "Independent replay", "Revision, exact quantities, permissible fixtures and load ceilings")
fixture(10, 31, "Fixed emulator chain", "LAB-EMU LAB-SCOPE FX-TRIP TEST-T", "One port per source", "Indexed supported row", "All taps on one clock", "Approved order, line drops, loads, band, stability and skew by length")
fixture(11, 32, "Loss and rejection", "LAB-EMU LAB-SCOPE TEST-T FX-TRIP", "Remote break surrogate", "Guarded chain islands", "Current and energy log", "Per-cut initial energy, burst duration, residual, clamp and backup paths")
fixture(12, 33, "Site review", "LAB-QA", "Site fault study", "Guarded exclusion zone", "Earth and egress audit", "Written isolation, bonding, shock, arc, fire and ventilation limits")
fixture(13, 33, "Battery admission", "LAB-QA LAB-SCOPE TEST-A TEST-R", "Pack lab evidence", "One external identity", "Independent monitors", "Pack V, SOC, age, post limits, BMS clearing, DC duty and emergency plan")
fixture(14, 33, "Compact AC cell", "LAB-HV LAB-SCOPE FX-TRIP TEST-T", "Authorized roster", "Keyed appliance cell", "Line and DC monitors", "DC and AC cuts, PE, absence, W, VA, PF, A, crest, surge and mode")
fixture(15, 34, "Separate expansion", "LAB-HV LAB-QA LAB-SCOPE FX-TRIP", "Distinct long roster", "Guarded pod and head", "Per-can monitoring", "Own lot, full bank, inrush, discharge, line protection and AC limits")
fixture(16, 35, "Thermal endurance", "LAB-THERM LAB-HV TEST-R FX-TRIP", "Approved duty cycle", "Guarded thermal cell", "Independent hot cuts", "Exposure, flow, lag, soak, thermal ramp, site limits and cooldown")
fixture(17, 77, "As-built review", "LAB-QA FX-GAUGE", "Frozen kit and records", "Witness archive", "Independent rebuild log", "No new operation. Reference the original gate per repeated trial")


def trial(gate, name, faults, reference, action, measure, expect, stop):
    driver = fixtures[gate-1]
    tid = 'T%02d' % (len(tests)+1)
    tests.append(dict(id=tid, gate=driver['gate'], issue=driver['issue'], title=name,
                      cases=faults, basis=reference, stimulus=action, measure=measure,
                      criterion=expect, stop=stop))


trial(5,"Loose conductors","G K","manufacturing/harnesses/FixtureMatrix.csv",
      "Separate passive harnesses before contacts share nodes. Use a keyed, bounded harness-only subfixture per article and polarity. Challenge an open, reversed pair and case bridge.",
      "Capture every exposed pair and case in all 15 matrices. Four-wire force paths need matched blank correction at approved current and temperature.",
      "217 intended paths and 7,349 open tests. Bare isolated signal resistance + U <1 Ω. Force + U below both supplier and loss limits. Require a signed numeric open/leakage band.",
      "Stop for a forbidden return, unknown leakage limit or connected electronics.")
trial(5,"Protected jaw assemblies","E","manufacturing/harnesses/PodTests.csv",
      "On separate loose articles check the ten listed combinations per clip at 25 °C. Repeat jaw-end checks through ≥10 reattachments on approved inert gauges.",
      "Correct fixture, wire and contact effects. Record K, J, V, force/sense and both thermal terminals independently on P and N.",
      "K-sense and J-force 9880.2-10079.8 Ω, V-sense 19800-20200 Ω, TH-TL 19870.02-20089.98 Ω, K-V 29680.2-30279.8 Ω. All forbidden pairs isolated.",
      "Stop on any guarded interval outside a band, pivot leakage or bad strain relief.")
trial(5,"Terminal identity","L","manufacturing/harnesses/Tail.csv",
      "Only on approved, isolated passive tail subassemblies. Compare keyed locations, independent terminations and ten blind positions before capture. Challenge interchanged codes.",
      "Read J1301, J1302, J1303 and J1806 in isolation, with each return distinct. Compare against the room-temperature component schedule.",
      "CAN and clock each 118.8-121.2 Ω. HEALTH 2178-2222 Ω. DOCK 3286.8-3353.2 Ω. No path between codes, to a blind position or to case.",
      "A matching resistor alone grants nothing. Stop on a shared return or code ambiguity.")
trial(5,"No unintended drive","G H J","studies/stage-permissions/README.md",
      "Inspect the separately authorized coupon first. Exclude M05 throughout, bank, battery, startup and load. Challenge each bounded service path, substitute proof, unpowered island and stuck reset.",
      "Observe both sides of each omitted drive and every remaining final output to its own return, EN_FRONT, PWM, K_PRE, K_MAIN, K_OUT, AUX, debug and clamps.",
      "No enable edge, current outside signed zero bands, rail elevation or phantom supply. Missing Q_ISO_OK remains invalid with PATH_OK or a forced-high substitute.",
      "Abort on any unexplained rail, observation gap, current or assertion.")
trial(5,"Identity and readback","H G","firmware/kit/Programming.md",
      "Require separate written device and image authority. Compare full readback files offline. Challenge wrong role, rollback, corrupt and blank records. Keep erased-device barriers independent.",
      "Bind UID, board, role, die, options and independent full 524288-byte flash dump to the programmed artifact. Check reset, watchdog, mailbox and silent interfaces.",
      "Exact hash and erased tail. Review mask OPTR & 0x3cd907ff = 0x3cc904aa. Fresh matching CRC, test 0xff, HOLD, no strobes or grants. U1802 excluded.",
      "No authorized write or option change. Freeze any interrupted, nonblank unknown or failed readback.")
trial(5,"Contact transfer and drift","E I","studies/acquisition/README.md",
      "Use two independent floating standards. Repeat Z then two C C B B C C T T frames. Discard first shots. Sweep zero and ≥2 nonzero points per sign and gain before and after soak.",
      "Record each raw ADC code, local reference, CS, register echo, DRDY and jaw-end zero against external post and raw voltage for both channels.",
      "Bracket difference ≤5 mV, |C| <55 mV, B 100-310 mV, corrected step 145-250 mV. At a 1 mV C reference trial, 957-1043 µV before harness correction.",
      "Reject drift beyond signed allocation, wrong sign, saturation or any overlap with a reject band.")
trial(5,"Jaw temperature and freshness","E H","studies/acquisition/Expiry.csv",
      "Use both extremes and one interior temperature with the actual mounted probe. Challenge every K/J/V/TH/TL open, short and cross, reference loss and frozen ADC, DRDY high and low.",
      "Observe J7501-08 and J7511-18 separately. Log each 5 ms slot, retained sample times, raw comparator and independent frame timers. Repeat just after a retained sample.",
      "Trial START-to-fall 2.800-3.450 ms. Software validity <50 ms from T start. Both timers expire in 50-60 ms from last valid renewal. Invalid samples cannot renew. Require signed thermal residual and lag.",
      "Stop if stale proof persists, a believable stuck value passes or measured and raw protections disagree.")
trial(5,"Current and head metrology","I","firmware/kit/Calibration.csv",
      "Use isolated signed transfer standards on separately approved nondrive coupons and R0. Check zero, positive, negative, reference change, clipping and thermal drift.",
      "Record simulated shunt differentials, TP8401-05, TP1203/2, PC2, PA3, PC4 and U2103 CH0-3 with independent timestamps. Real force shunts need later dedicated proof.",
      "Correct polarity, monotone response and signed error bands. Head factors trial 20.06, 10/10/250 mV per A on current channels. Complete all four within 500 µs, guarding channel age.",
      "Freeze calibration on saturation, common-reference error or unexplained offset.")
trial(6,"Polarity and bypass","F G","studies/input-protection/README.md",
      "With drive physically absent, compare valid and invalid post/raw polarity and window evidence. Challenge U401 bias and ground loss, wrong recovery, starter leakage and bypass weld.",
      "Observe J101, R8400, raw taps, K8101, K90008, U401, K401/402 and both pole currents. Compare independent precharge request to contact proof.",
      "Only an approved valid window may enter the supervised sequence. No starter, accessory, isolation or bypass feed on any invalid input. Both cut paths default open.",
      "Abort on contradictory proof, missing guard, leakage over limit or an invalid start.")
trial(6,"Precharge and stall","F J","studies/input-protection/Precharge.csv",
      "Review actual storage first. Compare approved cold and warm emulator traces under leakage, missing slope, bypass failure and aborted start. No assumed C501.",
      "Capture both sides of R414, LV_IN, BOOST_IN, resistor temperature, current, true differential, dwell, bypass mirrors and integrated i²R.",
      "Trial differential ≤78.01 mV for ≥100 ms before closure, subject to tighter approved limits. Independent slope, thermal and energy cuts must precede SOA and timeout.",
      "Do not extrapolate a 32 s dwell. A stalled 21.78 Ω study exhausts 200 J in 4.25 s.")
trial(6,"Retained power","G H J","studies/safety-rails/README.md",
      "Challenge cold-service transfer, independent bias losses, one blocking path failed, startup sag, fan start and last-source loss. Bound the J2501 service feed independently.",
      "Log AUX12/AUX_R, HOLD12, TAP12, OVA/B, gate bias, both trip supplies, current in every helper and all default outputs through cutoff and rebound.",
      "No reverse feed, permissive pulse or lost independent trip. Stay inside each signed UVLO and transfer band. Sustain custody or remain physically locked when monitors die.",
      "Reject reliance on local mF stores for sustained proof or a 60 W assumption without measured capacity.")
trial(6,"Cold permits and proof","H J L N","engineering/GATES.md",
      "Challenge absent permits, false cap, wrong tail, one latch, partial seat, open and shorted stop, frozen CPU, stuck start, tied reset, stale session and live-release request.",
      "Observe both HEALTH and DOCK returns, both RUN lanes, final cuts and mirror channels. Remove and restore each proof source separately. Check manual stop and independent lock.",
      "Each single failure blocks run and release. Trip dominates reset. Recovery or a held button cannot close contacts. Require release, a fresh edge and a new cold session.",
      "No credit for coil command or two indications sharing one failed proof.")
trial(6,"Conductor and common faults","A I K","studies/stage-permissions/Faults.csv",
      "Review each P1-P4 open singly then all six pairs, polarity and shared sensor substitutes. Challenge shunt opens, shorts, lost PGND, common reference, clock, watchdog and proof supply.",
      "Record both sides of isolates and each return including CAN, shields, data, test lead, PE, service, jaw and AUX_R. Capture actual cuts with CPU stopped.",
      "Each branch and load remains independently interruptible. No false admission, missed stop, unexpected return above signed leakage limits or renewed permit.",
      "Stop before any stimulus beyond the bounded non-switching envelope. Fault-cell work requires G08.")
trial(6,"Discharge and access","B F J","studies/stage-permissions/Segments.csv",
      "Challenge a welded contact, failed bleeder, dead proof injector, retained stimulus, interrupted monitor and rebound on every reachable surrogate island. Keep access mechanically locked.",
      "Record current on each battery force pole before and after isolation, direct segment potentials at both ends and case, mirrors and known-good reference before and after.",
      "Each |I| + U ≤10 mA continuously ≥200 ms both times. Local |V| + U <0.5 V throughout approved rebound interval. Additional signed thresholds on every other zone.",
      "A timeout or dark display cannot release access. Lock on lost, unproved or conflicting evidence.")
trial(7,"Single-stage operating map","D","studies/requirements/Matrix.csv",
      "Require a new, reviewed conversion design. At individually approved emulator points investigate 10.4, 12, 18, 24, 28 and 31.5 V. Separate startup, sag, continuous and recovery.",
      "Log command and independent external post including all taps, R8400, R501, R502, every auxiliary and net output. Compute delivered energy divided by total input over matched intervals.",
      "No ceiling inferred from 10 A or 240 W. Compare guarded 100 ms and 1 s post means, 100 ms RMS, 5 MHz crest, faster raw stress and every signed profile window.",
      "Stop on saturation, reversed energy, current violation, slew mismatch or invalid recovery.")
trial(7,"Trip-word envelope","I H","studies/pack-supervisor/README.md",
      "Review early and late pickup at cold and hot corners, both directions, readback drift and lost strobe. Model invalid or unbounded steps offline. Test only reviewed bounded slew.",
      "Capture TP8404 POST_AVG, TP8405 PACK_SET, U531, PC2/PA3, J7613, independent post current, last contribution and all-load isolation with stalled software.",
      "TP8405 ±0.5 mV inside selected interval. Earliest trip clears normal crest. Latest arrest including delay, error and auxiliaries remains under lowest ceiling at all times.",
      "Refuse an empty word interval, unknown slope or failed readback. A zero limit needs actual isolation.")
trial(7,"Switched-edge witness","A H","studies/clock-validation/README.md",
      "Compare independent witness on every edge at each admitted operating corner. Separately challenge loss and plausible false return with drive blocked.",
      "Observe U501.40/.41, U501.20, GL after R512 to PGND, GH to SW1, SW1 transition, R501 CSA1-CSB1 and independent winding probe.",
      "Trial SYNCIN high 110-490 ns. SW1 low edge 10-90 ns after gate and positive slope witness 10-140 ns later. Verify dead time, bias, reverse stress and pin maxima separately.",
      "A clock or feedback pulse alone is insufficient. Stop on overlap, missing slope or unsafe off state.")
trial(7,"Magnetic and branch stress","A I","manufacturing/custom-parts/Inspection.csv",
      "Compare cold, hot, minimum inductance and adverse duty under approved bias and pulse limits. Characterize incremental L, flux, winding loss, crest and saturation trend.",
      "Capture T1-T2 differential, signed winding current, R501 and R502 external references, U505, trip comparators, K501, branch and hot spots.",
      "Trial zero-bias 68 µH ±5%, dynamic 54.4-81.6 µH, winding path ≤17.80 mΩ at 20 °C. Review hot winding ≤100 °C. Guard mean, RMS, crest and SOA separately.",
      "Stop on hot hidden turn, false trip, magnetic collapse or insufficient early/late pickup margin.")
trial(7,"Separated reservoir currents","B D","reviews/architecture/README.md",
      "On an intact reviewed replacement measure minimum and maximum effective storage over temperature, age, bias, ripple spectrum and approved load. Review open-strip hazards offline first.",
      "Measure J7823 HV_LOCAL separately from J7825/27 CAP_P, R580 transfer, ceramic currents by leg, C502 ripple, rectifier current, temperatures and bus impedance.",
      "Require peak HV_LOCAL + U including edges ≤52.5 V and tighter device maxima. Verify weighted ripple, RMS, ESR heating, useful capacitance and damping against signed limits.",
      "Intact 2 µs study grants nothing. Stop on missing damping, unobserved spur or no safe pickup interval.")
trial(8,"Containment prerequisites","A B F K","studies/branch-interruption/README.md",
      "Specialist DC laboratory only. Review fault duty by direction and island. Require a witnessed backup isolation and capture proof on an independently authorized bounded surrogate first.",
      "Record both feeds, L/R, fuse data, breaker duty, arc barriers, device SOA, independent timing and retained monitors. Include below-minimum interruption current.",
      "Each current-time curve and I²t with uncertainty must fit device and barrier limits through worst clearing and recovery. Require explicit DC clearing evidence in each direction.",
      "Unknown replenishment, missing low-current evidence or lost observation prevents any fault trial.")
trial(8,"Loss of the bulk path","B J","reviews/architecture/Split.csv",
      "Require a redesign that survives separation. Evaluate contained equivalents of an R580 or joint opening, lost branch sink, failed clamp or one dump path lost, including mid-cycle separation.",
      "Observe both R580 ends, independent HV_LOCAL and CAP_P, D503/504, retained dump power, winding and residual current. Integrate absorbed and returned energy separately.",
      "No bulk or remote bank credit across an open path. Guard 52.5 V and every lower limit. Independent cut, absorption, lockout and discharge proof required on both islands.",
      "The 84.039 V ideal split counterexample blocks the present design. No physical reproduction here.")
trial(8,"Local fault and independent cut","A B I","engineering/GATES.md",
      "Review separately bounded device failures, shorted switch, lost clamp, bias or reference, frozen output and C502-local fault bypassing R502 and F501. Compare both supply directions.",
      "Capture signed Kelvin inputs, actual gate extinction, freewheel decay, residual, optical onset and each device peak. Include paths invisible to branch sensing.",
      "Independent hard inhibit, Q_ISO cut and real branch interruption within approved budgets. All peaks + U within absolute maxima, SOA, clamp and barrier limits.",
      "Reject shared defeat, fuse-only evidence, unexpected reverse current, heat or arc beyond containment.")
trial(8,"Tee and split return","F J K","studies/bank-states/README.md",
      "Review shorted tee, separated fuse, one and paired pole opens, P1 signal fault, lost sensor and welded relay on dedicated isolated surrogates. Include both bank directions.",
      "Record both sides of J104, J105, F501 and F1101, neighboring returns and each trapped store. Repeat T13 and T14 through recovery with rejected gate requests.",
      "Verified clearing even below fuse range, no alternate return, contacts guarded and no reclose. Require complete segment ledger and separate recovery evidence.",
      "Quarantine on unbounded fault energy, inconsistent current balance or missing DC interruption proof.")
trial(9,"Independent replication decision","N","studies/active-checks/README.md",
      "Independent chair reconciles G05-08 trials and failed populations to exact revisions. Replay regressions and resolve every discrepancy. Freeze archive delta and proposed serial count.",
      "Review measured limits and confidence, exclusions, fixtures, duty, retests, waiver owners, image and calibration hashes. Identify an independent builder before any replicated order.",
      "No replication until signed G09 plus separate new G03/G04. No chain or battery power inferred. Keep original failed evidence immutable.",
      "Unresolved #43 replay, waiver without retest or mismatched population blocks the delta.")
trial(10,"Cold enrollment","H L N","studies/cold-session/README.md",
      "Use a distinct chain decision for each head, length and order. Review 1 and 3 positions separately. Challenge duplicates, a vacant middle contributor, revoked profile, obsolete session and feedback mismatch.",
      "Compare physical order to factory IDs, acknowledgements, independent latch and code witnesses, firmware, calibration and last persistent session before the cold edge.",
      "Greater nonzero session and ordered acknowledgements required. At N=3 retain slots 0, 1, 2 even with an inactive middle source. No bypass, renumber or automatic admission.",
      "Reject an unapproved length, broken trunk, old proof or duplicate. N=14 and 16 excluded.")
trial(10,"Phase and missing pulses","H L","studies/clock-validation/README.md",
      "Compare every active and inactive slot through settling, qualification and approved load changes. Challenge reversal, forged feedback, missed pulses, stuck-high and stopped oscillator.",
      "Time U3801.6, all TP1805 captures and T17 observations on one isolated reference. Subtract rounded offsets of 0, 333 and 667 ticks of 10 ns for three slots.",
      "Trial period 9960-10040 ns. RX line spread ≤15 ns. Pairwise switched residual including uncertainty ≤257 ns. One correct edge per slot. Age <10500 ns. Missing input must latch off.",
      "Stop on wrong phase, missed or extra edge, quiet-but-qualified source or observer failure.")
trial(10,"CAN and command age","H K","studies/cold-session/Timing.csv",
      "Review maximum concurrent and shaped traffic, blocker, retries, bus-off, stale or duplicate frames, disabled station and failed receiver. Compare with 1/5 Mbit/s timing only if signed.",
      "Record CANH/L at both ends and each U707, RX sampling margin, 0x040 issue, echo and command ages, diagnostics and local WD_KICK and CMD_FRESH expiry.",
      "Trial airtime <60% per 100 ms. Expire command at 3 ms from issue, status and unconfirmed group at 60 ms, diagnostics at 300 ms. New status age <3 ms and latest echo.",
      "Abort on acceptance past expiry, recrossing or lost local inhibit. R774 timing has a known negative margin.")
trial(10,"Hot drop and through paths","K L M","studies/dispatch/README.md",
      "Compare clean and unequal permitted contact resistance on both poles, each approved order and one disabled converter. Check wrong tail, single breaks and each paired return per reviewed surrogate.",
      "Record positive and negative seam drop, every tap P1-P2, through currents, idle-station heat, head sum, taps and auxiliaries. Repeat T13 under the chain decision.",
      "Total guarded hot rise ≤200 mV. Scheduler veto beyond 64 A or 2944 W and separate design boundaries 70 A or 3220 W. Apply every tighter path and device bound.",
      "Any unintended current on shields, S contacts, PE or helpers, or live release request accepted, stops the chain.")
trial(10,"Mixed-source dispatch","D N","studies/dispatch/Steps.csv",
      "Compare independently admitted H/M/L equivalents (24/18/12 V study), reversed and other approved orders, unequal sag, thermal caps, user reduction and idle middle. Never assign a battery from voltage alone.",
      "Replay post-to-boost limits, lower delivered power, fixed and measured auxiliary loss, branch and head upper reservations, retained old command, actual load and independent readback.",
      "Clip each integer command downward. Deduct auxiliary and tracking once. Retain prior upper reservations until proven decay. Refuse demand above measured lower reserve. No pickups on loss.",
      "Stop on current redistribution after loss, invalid profile, unsupported reduction or any failed T15-T16 bound.")
trial(10,"Tap regulation and loop","D M","studies/outer-loop/README.md",
      "Review approved load steps and small perturbations by order, line impedance, source lag and saturation. Include 120 Hz loading and every effective bank corner.",
      "Capture synchronized taps, line currents, capacitor and ceramic spectra, bus impedance, transfer response and actual controller latency. Compare coupled model, poles and all crossings.",
      "Controlled taps 46-50 V. Settled mean 47.78-48.02 V and 48 V ±1%. Ripple ≤1.2 Vpp. Screen |poles| <1, phase margin ≥45° and minimum |1+L| ≥0.5.",
      "Reject undamped, clipped, unobservable or out-of-band response. A short stable trace cannot certify margin.")
trial(11,"Post or last-source loss","D N","studies/loss-timing/README.md",
      "For each roster, order, active slot, high contributor and last source use only an approved remote loss surrogate. Include stale commands and adverse line phases.",
      "Start timing at independent physical loss. Log every post, tap, R502, capacitor, brake, permit and actual load current to final decay. Capture detection and actuator delays separately.",
      "Actual demand off within 1 ms including U. Trial split 100/100/600/200 µs for detect, signal, interrupt and uncertainty. Keep controlled taps 46-50 V. No survivor pickup.",
      "A software stop or coil drop without current cessation fails. Capture rebound and lock every seat.")
trial(11,"Load-first rejection","B D","studies/loss-timing/README.md",
      "Review approved sudden unload at each admitted line phase and source combination, including unequal sharing, low effective capacitance, delayed brake and a separately bounded failed brake.",
      "Time physical load loss to final injection from all sources. Measure residual rectifier, winding and capacitor current, each local voltage, every tap and integrated brake energy.",
      "Injection suppressed within 100 µs including U. Controlled taps 46-50 V and local peak ≤52.5 V including spikes. Faster device and dump limits govern throughout.",
      "50.253 V modeled tap fails despite the timing target. Reject voltage excursion, unsafe absorption or hidden current.")
trial(11,"Reference or trunk loss","B H K N","studies/stage-permissions/Faults.csv",
      "Separate oscillator, reference, feedback, pilot, through-return and segmented trunk events. Include stale permits, stopped CPU and held reset. Use guarded emulators only. Never unmate live.",
      "Capture T26 edges plus current on both sides of the break, all taps, auxiliary, case, clock and CAN returns. Record both stop lanes and trapped islands.",
      "Clock loss trial 30/20/30/20 µs detect, propagate, suppress and guard. Require ≤100 µs injection suppression and ≤1 ms actual demand cutoff for applicable loss, with T32 voltage bounds.",
      "No online slot move, unproved release, alternate return, reclose or unmeasured segment.")
trial(11,"Manual stop and recovery","J N","engineering/GATES.md",
      "Challenge either independent stop lane, shorted request and contact discrepancy. Restore supply, clocks, roster, load and feedback in alternate orders with reset held then released.",
      "Record physical stop, final gate and load currents, contact states and key position. Repeat T14 per split island. Check stale commissioning requests after recovery.",
      "Trip dominates reset. Enforce T31-T33 and signed manual-stop deadline. No automatic re-arm. Only a fresh manual edge and new cold proof can enter a new review.",
      "Lock out on missing expiry, isolation, independent stop or post-recovery evidence.")
trial(12,"Site and protection review","C J","studies/inverter-interface/README.md",
      "Independent site and AC authority review one exact installation and emergency plan. Assess utility and adjacent feed faults, gas, wet exposure, access, ventilation and load class.",
      "Verify approved PE and neutral treatment, shock protection, creepage, isolation, accessible parts, disconnect, DC and AC clearing calculations and response to a failed monitor.",
      "All numerical protection and absence limits, trained staffing, guarded area and site decisions recorded. PE confined to the approved boundary. No connection under G12.",
      "Unknown bond, backfeed, supply, appliance class or emergency plan rejects the site.")
trial(13,"Individual pack admission","E F J","studies/requirements/README.md",
      "Battery laboratory only with separate signed controls. Review each standalone pack, BMS, age, SOC, temperature, series identity, lead, fuse, isolation and two jaw records.",
      "Require measured startup, sag, recovery, fault current, BMS let-through and reclose, interruption, post windows, thermal limits and reference-current evidence across life.",
      "Intersect T02, T06-07, T15-16 and actual pack limits. No charging, common external return or unknown fault duty. Record exclusions for every unqualified operating point.",
      "Unknown source or substituted harness invalidates all dependent rosters. Upstream battery always live.")
trial(14,"Appliance and seating","C L N","studies/inverter-interface/README.md",
      "Require separate compact AC cell decision and all site and pack records. Challenge wrong ID, absent or false M3501, bad seat, remote open, broken monitor and contradictory feedback.",
      "Compare actual NTS-450-148US, J401, J404, J405 and J406 witnesses, both contact mirrors, line voltage, local PE arrangement, independent absence and output measurement.",
      "Require 120 V / 60 Hz configuration with saving disabled and tighter approved quality limits. Factory 110 V is unacceptable. Both independent grants blocked on any discrepancy.",
      "No blank hardware or qualified dual cuts. A remote open can request run. Never rely on that interface for isolation.")
trial(14,"Power and apparent power","C D","studies/inverter-interface/Echo.csv",
      "On accepted rosters only, review zero and each independently admitted step. Challenge unsupported codes without drive. Include low PF, crest, nonlinear, surge and 120 Hz input response.",
      "Measure synchronized RMS V, I, true W, VA = Vrms × Irms, PF = W/VA when nonzero, frequency, duration, peak and DC reserve. Compare one-hot selector, complement and fresh echo.",
      "Bound W, VA, A and surge independently by weakest measured limit. Trial echo age <3 ms. Reject missing 450 W code. At 120 V and PF 0.7, 450 W needs about 643 VA and 5.36 A.",
      "No step enabled. Stop on clipping, unsupported setting, stale echo, overload or loss of independent fast cutoff.")
trial(14,"Loss, cutoff and restart","C D J N","studies/inverter-interface/README.md",
      "Review brownout, wrong limiter, frozen output, backfeed equivalent, reset, overload, stop, welded contact and lost source at each approved setting and roster. Require a dedicated fault decision.",
      "Observe fast DC cutoff, line and downstream voltage, AC current and absence, both mirrors, retained monitoring and all T31-34 channels. Verify independent absence after supply recovery.",
      "T31-34 timing and tap limits apply. Both grants withdrawn. Require signed AC absence level and interval separately. No restart or output on restored supply or stuck reset.",
      "A 16.67 ms full-cycle reading cannot prove fast interruption. Maintain locks on any unexpected voltage.")
trial(15,"Expansion admission only","C L N","studies/bank-states/README.md",
      "Excluded branch. Require a new lot and separately admitted order, pod, NTS-1700-148US, site, battery, bank and AC decisions. Challenge missing key, partial shutter, wrong bank and lost auxiliary.",
      "Check six head plus fourteen additional cans individually for identity, monitoring, fuse isolation, charge slope, inrush, ripple, temperature, independent bleed and rebound.",
      "Separate screened total ≤180 mF is only a design screen. The 16-source sensitivity 181.5616 mF fails. No compact credit, supported long chain or inherited setting.",
      "Keep J406 shuttered on compact. Any absent proof or unbounded bank stalls this branch.")
trial(15,"Expansion duty only","C D M N","studies/dispatch/README.md",
      "Excluded branch. Repeat G10-11 on that exact independently qualified long order. Review derated steps, degraded contributors, loss of highest contributor, wrong session and brake failure.",
      "Record inverter impedance, 120 Hz response, W, VA, crest, brake energy, per-can traces, actual cut timing and thermal history. Repeat T37-39 equivalents under separate approvals.",
      "Require every T31-34 deadline, approved AC bands, independent safe decay and T42-43 endurance for each step. Publish actual minimum roster and separate transport scope.",
      "No 1500 W claim. N=14 and 16 fail timing screens. Reject stale restart or any missing branch proof.")
trial(16,"Continuous duty","M","manufacturing/custom-parts/Inspection.csv",
      "Require G14 for compact or separate G15 for expansion. For every setting and ambient corner compare the least-cooled middle station, adverse neighbors, worn seams and terminal extremes.",
      "Track each jaw, battery path, crimp, both seam poles, winding, switches, shunts, cans, contactors, case, fan flow, bank, brake, inverter, retained rails and ambient through soakback.",
      "Hold ≥3 h AND each hot spot changes <1 °C over final 30 min including U. Trial housing ≤60 °C, rise ≤30 K and ≤0.65 K/W. Hot winding ≤100 °C. Tighter limits govern.",
      "Stop early on any limit, excess rise, loss of flow or sensor. No extrapolation past approved exposure.")
trial(16,"Obstruction and shutdown","M H","studies/thermal-design/README.md",
      "Use distinct bounded adverse trials for asymmetric blockage, two-channel obstruction, fan fail, normal tach with lost flow, sensor open, short, frozen, cross-coupled and common-rail failure.",
      "Observe both flow zones and independent airflow and pressure, all T42 temperatures, hard veto, cutoff currents and post-trip heating. Check powered-off through contacts.",
      "Each veto must precede the lowest site rating after subtracting uncertainty, lag, interruption rise and soak. No restart. Record the lower adopted duty and excluded environments.",
      "No minimum flow is established. Reject missing temperature correlation, unobserved peak or automatic resume.")
trial(17,"Loaded packout and recovery","L M N","studies/kit-tolerances/README.md",
      "Review the authorized independent builder’s A17-A20 records after approved G02 and actual cold article controls. Require all bodies, six complete leads, jaws, guards and locks. Recheck after conditioning.",
      "Compare closed spans X, Y, Z including uncertainty. Record mass, order, clearance, forces, cycles, restraint and eleven removal groups. Inspect after unpacking and repeat impacted cold checks.",
      "X ≤314.6, Y ≤282.6 and Z ≤224.6 mm. XYZ / 1000000 strictly <20 L. No trapped lead, damaged seal or contact loading. Nominal 19.834752 L alone is insufficient.",
      "20.068977 L adverse estimate fails. Missing components, inaccessible release or unmeasured bulge block handoff.")
trial(17,"As-built package","N","studies/stage-permissions/Evidence.csv",
      "The independent builder compares every receipt, step, change, intervention, shortage, labor entry and test against #74. Require all compact G03-14 and G16 evidence with applicable earlier scopes.",
      "Reconcile serials, calibration, images, limits and witnessed raw traces through performance, loss, stop, AC, endurance and packout. Regenerate corrected sources, archive and hashes.",
      "Require independent rerun, affected retests and explicit compact W, VA, duration, ambient, roster and exclusions. Carry immutable original and revised manifests and risks to #38 and #39.",
      "Any undocumented help or missing decision blocks verified status. Separate transport and compliance decisions still required.")
