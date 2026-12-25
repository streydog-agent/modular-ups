# Harness and emulator review

Start with [the four wiring drawings](Harness_review.pdf). Every listed contact is on engineering hold. No drawing provides a crimp order, mating view, test authorization or physical proof of isolation.

| Table | Coverage | How to read it |
|---|---|---|
| [Connector schedule](connector_schedule.csv) | 115 field and internal connector positions, including unused cavities | The assembly column retains the Rev D alias. The reference column locates the KiCad symbol. The wire and contact fields describe candidate selections. |
| [Dock mating](dock_mating.csv) | 16 positions on each of the three seam types | Read each row as a logical assignment only. Complete the four face and rear columns from controlled drawings. An open position on the cap may still face energized metal on the receptacle. |
| [Fixture ports](fixture_ports.csv) | 40 bench, debug and simulator positions | Only the isolated key, load, emulator or service port named in the row belongs at that boundary. |

## Reading the circuit

- **H01 to M08.** J101 is the force pair. J102 and J103 are separately keyed. The `_PORT` suffix identifies the harness side of K_SEN. K8102 and K8103 show one functional proof terminal per bank. Detailed design must implement and challenge every contact independently. U8101 and U8102 must sense all battery branches, with each force lead isolated from safety logic. U8106 is an unimplemented, guarded start boundary. It must never provide a parasitic DC path across disabled clamps.
- **M08 to H02.** The LOCAL_HEALTH drive at U1104 depends on M06 containment and M08 port status. Port status must be established independently of RUN. SAFE_OFF can preserve through service while the battery is absent. Proof of battery release must never unlock a seam. Disable starter and release functions until the §45 and §50 evidence exists.
- **J104 and J105.** W1101 through W1107 are permanent copper links represented separately for resistance and fault review. The P1 tee and branch side of F1101 require independent monitors. U1101, the local M03 monitors and U1104 cover different functions. Opening a through pole requires immediate local protection independent of the series loops. The through pair cannot use the PCB or PGND branch as a substitute conductor.
- **H03 to H04.** The native hierarchy represents one station. `HEALTH_F_A` and `DOCK_F_A` enter the module. The `_B` nets leave through separate contact groups. When repeating H02, connect each outgoing group to the next incoming group without bridging stations with common labels. Each electrical segment needs its own resistance model. The two returns remain distinct and uninterrupted. CAN termination belongs at J106 and J107 only.
- **J401–J404.** J403 has functional serial aliases only. J404 uses a separate isolated return for each pair. Hold remote inhibit, both external AC permits and the independent DC disconnect in the off state. A qualified external installer must establish the exact AC assembly, protective earth, settings and status protocol before any appliance use.

## Instrumentation configuration

J8901 and J8902 replace the H01 sense plugs. Their simulated K/J drops feed M02P and M02N with opposite physical input assignment. J8903 and J8904 each require isolated sources and their own bead simulator. J8906 specifies a separate protected logic supply in place of U8107. Keep the power train, dock, starter and all battery or appliance energy disconnected. J490 is a reserved floating-load port. The schematic cannot authorize its use.

The fixture selector permits only PATH and OUT test substitutions through J8905. It does not substitute Q_ISO_OK. Keep JP401, JP601 and JP602 absent. R8924 asserts FX_BLOCK. R8925 and R8926 hold PWM and front enables low. This review does not resolve the independent front-end proof dependency. Before approving any fixture, verify the physical cut points, absence of parallel feeds, default states, energy limits, discharge and abort methods under §31.

## Evidence still required

Amphenol Floating Mate catalog [31], pages 6–8, supports the selected 4+12 family and candidate contacts. The catalog supplies no signed floating travel or mounting panel dimensions. Resolve seat depth, panel geometry, wire options, approved cavity treatment and minimum signal performance with the manufacturer. Record the controlled revisions and map all four views. V27 requires an independent continuity check on a real pair. A consistent software alias table cannot establish pin orientation.

From the project root, regenerate the hierarchy before the schedules and drawings.

```sh
python3 tools/capture.py
python3 tools/interfaces.py
python3 electrical/fixtures/draw_harness.py
```

The schedule generator checks all connector aliases against `electrical/intended_nets.csv`. The drawing uses ReportLab, Open Sans and DejaVu Sans Mono. Its fixed annotations need manual review after every circuit change.
