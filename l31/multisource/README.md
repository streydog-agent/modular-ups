# Mixed batteries on BUS48

Read the [seven-page engineering review](Multisource_review.pdf) first. This is an offline investigation of L3.1 at `648276c` and [Rev D](../../references/Battery_Module_Design_RevD.md). It makes no change to the schematic, mechanical packaging, parts list, operating limits or trip logic.

**Decision** — Keep a single bank-voltage regulator and independent local current loops. Keep arbitrary switching phase in the protection design. Evaluate optional fixed interleaving to reduce switching stress, particularly for the 1,500 W expansion. Preserve the loss latch. Real source, converter and inverter impedances, sensing, sample timing, overcurrent and isolation response remain unverified.

## Common operating points

H, M and L stand for 24, 18 and 12 V loaded posts. The intermediate battery profile is illustrative. Position 1 is closest to the head. Use 100 W fixed draw plus AC/0.80, equal battery amps, 88% net delivered efficiency and up to 9 A commanded per source. The 1 kHz supervisor has a 120 Hz notch, candidate 20 Hz load-current feedforward, PI gains matched to the bank and one nominal tick of transport. See the three specialist notes for their specific approximations and variations.

| Case | Chain from head | AC stress | Mean DC | Mean battery current | Projected setting after a loss and cold reset |
|---|---|---:|---:|---:|---|
| A | H M L | 200 W | 350 W | 7.37 A | 0 W if H is lost, 100 W otherwise |
| B | H H H M L | 450 W | 662.5 W | 7.38 A | 300 W |
| C | 12 H followed by 2 L | 1,500 W | 1,975 W | 7.19 A | 1,500 W with the assumed path and budget |

The three-pack chain cannot sustain the 450 W inverter's full output. Even with all three packs at 9 A, nominal delivery is about 428 W DC against 662.5 W needed. Two hundred watts is its highest scheduled AC step under the trial assumptions. B studies the inverter's full nameplate demand with five batteries. The compact limiter stops at 300 W. C uses a trial expansion bank and twelve 24 V batteries plus two 12 V batteries. Each budget here assumes 0.35 mΩ links, a 0.40 mΩ head path and no added voltage uncertainty. Increasing resistance and adding a 10 mV allowance can eliminate C's one-loss reserve in every physical order tested.

Loss means zero contribution from one battery, while its station, through path and common bank remain connected. A lost branch is isolated for the post-loss impedance calculations. A severed trunk, a disconnected bank, an arc or a live mechanical extraction is outside the model. **L3.1 latches off.** All transfer scenarios are hypothetical. The modeled cold-reset settings are subject to the other L3.1 gates. The study grants zero operating power.

## Evidence and limitations

| Area | What the files contain |
|---|---|
| [Coupled loops and impedance](modes/README.md) | Multivariable state model, sampled poles, margins, matrix responses, opposing branch modes and a deliberately resonant inverter sensitivity. Six of 25 rosters exceed 9 A. All 19 nominal mathematical equilibria decay. Power reserve is a separate test. |
| [Phase comparison](phases/README.md) | Harmonic network at each station, free phase bounds, fixed schedules, beats, clock faults, tracking and explicit worst-branch waveforms. At 90 kHz the independent phase RMS is an ensemble estimate. Bounds may use different alignments for maxima and minima. The fixed rows each use a single waveform. |
| [Battery loss and shutdown](loss/README.md) | 60,480 averaged transfer trials plus run-up, finer replays and opposite orders of drive/load loss. The slow energy balance is common to both carrier choices. A timing sweep uses equivalent battery classes. The other studies enumerate each physical position. |
| [Cross-checks](checks/README.md) | Resistance and order, passive line ripple, matched storage, ideal diode blocking, sampled switching aliases and high-current snapshots during hypothetical recovery. |

The nominal coupled model starts with one 470 µF output bulk per module. The principal switching comparison adds 4.7 µF effective bypass, with a second 470 µF per module in **both** C clock strategies. This opens inrush, precharge, thermal, fault energy and packaging questions. The alternative single-bulk C model encounters diode cutoff. No phase distribution is implemented. R523 ties SYNCIN low. For external clock restrictions see [TI LM5170-Q1, SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf), especially §8.3.14.

The models cover explicit stress cases, with no continuous worst-case guarantee. They combine averaged control, pulse-network calculations and frozen recovery snapshots. They do not simulate every PWM edge, comparator, inverter, fault switch and digital state together. Actual source profiles and measured inverter input impedance could change the result. The 203 Hz example is constructed to show this sensitivity.

## Reproduce

Extract the whole package with relative paths intact and enter `l31/multisource`. Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 and ReportLab 4.4.9 were used. The report uses Matplotlib's bundled DejaVu Sans fonts. Run with assertions enabled.

```bash
bash simulations.sh
python3 -B verify.py
OPENBLAS_NUM_THREADS=1 python3 -B report.py
```

The first command regenerates 34 CSV tables in the four study folders, including numerical checks. The second independently compares rosters, remaining capacity, closed-loop points, trial counts and selected report values. The third regenerates the PDF. The narrative and summary tables describe this baseline. Recheck them if changing inputs. The files `../dispatch/screening.py` and `../../analysis/model.py` provide the original dispatch equations. The [preceding study](../stability/README.md) gives the single-port Middlebrook analysis and underlying component assumptions.
