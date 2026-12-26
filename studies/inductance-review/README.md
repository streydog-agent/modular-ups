# L501 review • R1

**Engineering hold.** Open [L501-Review.html](L501-Review.html) in a browser with JavaScript enabled. It uses no network services. The calculator changes no design or operating settings. All power values are study inputs or estimates.

## How to read the result

Start at **240 W goal**. At 24 V into the boost stage, 88% efficiency, 100 kHz and a 49.75 V high switch level, 68 µH nominal with 80% retained gives a 12.505 A peak. Reducing the part to 56 µH at the same retention raises the peak to 12.750 A. U501's extrapolated early threshold is 12.605 A. The wide U8211 force-tap sensitivity fails both cases.

* Under those assumptions, U501 alone crosses at 50.039 µH effective. Enter 0.1 A peak reserve and that value becomes 54.424 µH. A separate 53.25 V span at 99.497 kHz and maximum ripple duty gives 53.897 µH with zero reserve. None of those isolated thresholds sets a safe operating point.
* The fixed table below the calculator uses a separate loss model. At clean 24 V battery posts, only 23.548 V reaches the converter. The modeled winding peak is 12.615 A with high-side losses, or 12.594 A with those losses relocated. The corresponding U501 boundaries are 54.868 and 53.874 µH effective. This small difference matters because the proposed C01 floor is 54.4 µH.
* **450 W split** and **Split + reserve** share one inverter across three modules. Each button assumes 80% inverter efficiency and a modeled 116.9115 W head burden including the clock once. Their 226.47 and 251.63 W branch examples omit wiring and current tracking. With those effects included, the alternatives study's 24 V reserve case needs a 12.021 A request per branch, above the 11.665 A nominal command reach. Changing L cannot fix that shortfall.
* The **Ideal 24 → 48 V** preset uses 100% efficiency, zero offset and nominal L. The **Light load** preset illustrates a zero-clamped discontinuous current model. Neither describes a measured waveform. **90 kHz** is a sensitivity. Only synchronized 100 kHz slots are planned.

## Why the two current figures differ

| Study | What the number means | Battery-post accounting |
|---|---|---|
| 11.483 A in Loaded.csv | **Mean winding current** for 240 W DC from one branch at 24 V loaded posts with clean contacts and 54.4 µH. The component loss model replaces the assumed boost efficiency. | 0.347 A auxiliary draw is separate. The total is 11.830 A, or about 283.92 W entering the module. The inverter and dispatch reserve are outside this calculation. |
| 12.021 A in Dispatch.csv | **Requested current per branch** for 450 W AC from three equal 24 V sources, about 251.63 W DC each before wiring. This model uses 88% boost delivery, 80% inversion, 116.9115 W fixed overhead, 10% reserve, 0.380 W combined wire loss and ±0.1 A tracking. | The low delivery estimate uses 11.921 A. The high mean uses 12.121 A, then a separate 0.8 A auxiliary allowance brings the post bound to 12.921 A. |

Do not add the two auxiliary terms together or charge 88% efficiency again to the component loss model. Both studies assume three identical two-board modules feeding one inverter through the controller. Interleaving may reduce shared ripple while each winding still carries its own current.

## Archive contents

The ZIP keeps each engineer's tables and code together. VERSIONS.txt identifies the source commits. Extract all files before running the checks.

| Path inside the review folder | What to inspect |
|---|---|
| `studies/inductance-recheck/` | Read README.md. Scenario.csv, Mode.csv and Bounds.csv reproduce the calculator's basic model. Loaded.csv and Threshold.csv solve the separate loss model. Fault.csv tests shutdown stresses. |
| `studies/inductance-options/` | Read README.md. Stacks.csv covers part counts and body costs. Dispatch.csv, Loop.csv, Protection.csv and Clock.csv compare duty, control, sensing, faults and clock changes. |
| `manufacturing/custom-parts/` | Original C01 Winding.md, Drawings.pdf sheets 1–4 and 7, Inspection.csv and CAD files with the winding's supporting data. The drawing set includes other parts. C01 remains a quotation proposal. |

The study notes reference additional files in the full modular-ups checkout. Those external context links may require the checkout. The portable checks below use only the archive and their listed runtimes.

## Repeat the checks

From the extracted review folder, use Python 3.10 or later. The alternatives study also requires NumPy. The integration check uses Node.js to run the same embedded JavaScript as the calculator. The HTML itself requires only a browser.

```sh
python3 -B studies/inductance-recheck/check.py --standalone --check
python3 -B studies/inductance-options/check.py --check
python3 -B verify.py
```

The first two commands recompute the study tables. The third reads SHA256SUMS.txt, cross-checks the calculator against both studies, integrates current over complete cycles, verifies power balance and checks the hold flags. Use `python3 -B verify.py --browser` to also exercise presets, mobile layouts and invalid inputs with Python Playwright and Chromium installed.

From the full repository root, omit `--standalone` for the R1 source and C01 geometry checks. Run the third command as `python3 -B studies/inductance-review/verify.py`. The package builder is `python3 -B studies/inductance-review/package.py OUTPUT_DIRECTORY` and reads the original design files without modifying them.
