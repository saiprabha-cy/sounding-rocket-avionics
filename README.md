# SR-1 Kestrel - Avionics-Centric Design, Simulation and Flight Software for a Small Sounding Rocket

An end-to-end, **simulation-only** capstone: propulsion -> CAD -> trajectory -> CFD -> FEA -> **avionics flight software in the loop** -> Monte Carlo, built with open-source tools
(NASA CEA, FreeCAD + FEM/CalculiX, Gmsh, SU2, RocketPy, OpenRocket, Python). Everything is generated from one parameter file (`common/params.py`) and every claim is cross-checked
(`docs/validation_log.md`: 28 PASS, 1 FAIL - the FAIL is disclosed, see below).

![flight](media/figures_for_linkedin/flight_animation.gif)

## Headline results (auto-generated in `results/headline_numbers.md`)
| | |
|---|---|
| Vehicle | 2.0 m, 100 mm dia., 4 fins, liftoff 7.92 kg, CG 1.18 m, 1 kg payload |
| Motor (APCP, CEA-based BATES) | L-class, 2895 N s, burn 3.5 s, Isp 238 s, peak 60 bar |
| Apogee | RocketPy 3005 m, fast sim 3001 m, **OpenRocket 2814 m (-6 %, disclosed)** |
| Stability | 2.24 cal liftoff, 3.28 cal burnout (Barrowman, RocketPy, OpenRocket agree within 10 %) |
| Structure | fin SF 8.6, thrust bulkhead SF 39.2, fin flutter margin 1.68 |
| Avionics | Kalman altitude error 1.25 m RMS; drogue 0.55 s after apogee; touchdown 6.5 m/s |
| Monte Carlo | 200 flights, 22 with injected sensor faults: 100 % correct recovery (95 % CI >= 98 %); apogee 2989 +/- 140 m |

Full write-up: **`docs/report/Capstone_Report.html`** (open in a browser; Print -> PDF). Requirements table: `docs/requirements_verification.md`.

## Quick start
```bash
pip install -r requirements.txt
python 00_setup/install_check.py          # what is installed / missing
python scripts/run_all.py                  # runs every stage whose tools are installed, skips the rest politely
pytest tests 06_avionics/tests -q          # 21 tests
```
Needs outside pip: FreeCAD (CAD+FEM), SU2 (CFD), Java + OpenRocket jar (optional). See **`docs/STEP_BY_STEP_GUIDE.md`**, which also covers pasting the scripts into the FreeCAD Python console,
ParaView, GMAT, OpenVSP and XFLR5 (tools that cannot be driven from a zip).
**Already generated and included:** all STEP/STL/FCStd files, FEM `.inp` decks + results, SU2 meshes/configs/solutions (`.msh`, `.su2`, `.cfg`, `.vtu`), `SR1_Kestrel.ork`, thrust curve `.eng`, plots, report.

## Folder map
```
common/            single source of truth: params, atmosphere, drag model, sim2d, stability, validation logger
00_setup/          install check
01_propulsion/     cea_run.py, motor_sizing.py -> thrust_curve.csv, capstone_K.eng, motor_design.json
02_cad/            build_rocket_cad.py (FreeCAD) -> FCStd, step/, stl/, mass_properties.*, drawings/
03_trajectory/     trajectory_sim.py, rocketpy_sim.py, openrocket/ (real OpenRocket run + .ork), compare script
04_cfd/            make_mesh.py (Gmsh), su2_cfg.py, run_sweep.py, postprocess.py, su2_cases/ (.cfg .su2 .vtu), figures
05_fea/            fem_analysis_freecad.py (FreeCAD FEM + CalculiX), calculix_inp/, fin_flutter.py, safety_factors.csv
06_avionics/       sensors, kalman, state_machine, telemetry, run_avionics_in_loop.py, tests/
07_monte_carlo/    mc_config.yaml, run_mc.py, mc_results.csv, plots/
08_extensions/     orbital/ (+GMAT script), aircraft_openvsp/ (VLM fin analysis)
docs/              report, validation log, requirements, assumptions, scope coverage, CFD notes, outreach drafts
results/           results.json (all headline numbers), validation.json
```

## What was tested where (honest status)
| Part | Status |
|---|---|
| CEA, motor sizing, sim2d, RocketPy, avionics, Monte Carlo, VLM, orbital | run and tested here (Python 3.12) |
| FreeCAD CAD + FEM + CalculiX | run headless here with FreeCAD **26.3** (conda-forge); other versions untested |
| SU2 (Euler) + Gmsh | run here (SU2 8.x); RANS path generated and runs but is **not converged / not used** |
| OpenRocket | real OpenRocket 23.09 engine run headless here; the `.ork` was written by OpenRocket but not opened in the GUI by me |
| GMAT script | written from GMAT syntax, **not executed** (GMAT unavailable) |
| OpenVSP / XFLR5 | no files; step-by-step instructions + a Python VLM giving the target numbers |
| Hardware / flight | none. Not a flight-qualified design |

## Things the project found about itself (worth reading)
* OpenRocket's drag is higher than my first empirical model: fixing two physical flaws (arbitrary base-drag factor, missing fin-edge drag) brought Cd within ~10 %, but a **-6 % apogee gap remains** and is listed as a FAIL in the log.
* A vortex-lattice check showed my first fin load case used the wrong aspect ratio (load +90 %); FEA re-run.
* Fault injection found three early-deployment bugs (frozen barometer, noise + running-maximum, transonic pressure spike) - fixed, each is a regression test.
* Before the drag-model correction an earlier Monte Carlo gave 198/200: two strong-tailwind flights opened the drogue at 40-42 m/s (limit 40). After re-sizing the motor with the corrected drag, 200/200 passed. Criteria were never loosened.

## Limitations
Assumptions (burn rate, materials, parachute Cd, sensor noise...) are listed in `docs/assumptions.md`. Models are validated against other models and hand calculations only.
CFD is inviscid, body-only, nose-wave-drag only (`docs/cfd_notes.md`). Fast sim is 2-D. Avionics success rates describe software against simulated sensors.

## Using this in applications
`docs/outreach/` has email, LinkedIn and CV-bullet drafts with the real numbers filled in (replace `<placeholders>`). Do not claim the programme's internship; describe this as a **self-directed capstone**.
`docs/scope_coverage.md` states honestly which of the nine programme topics are deep, medium or light.

MIT licence (`LICENSE`). Tools used keep their own licences (NASA CEA, FreeCAD LGPL, SU2 LGPL, RocketPy MIT, OpenRocket GPL, Gmsh GPL).
