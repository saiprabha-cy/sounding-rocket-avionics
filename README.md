# SR-1 Kestrel
### Avionics-Centric Design, Simulation and Flight Software for a Small Sounding Rocket

![Closed-loop flight simulation](media/figures_for_linkedin/flight_animation.gif)

SR-1 Kestrel is a complete, simulation-based design study of a 3 km, 2 m-long solid-propellant sounding rocket. It couples propulsion sizing, parametric CAD, trajectory simulation, CFD, structural FEA and
**flight software flown in a closed loop** with the simulated vehicle, and verifies the whole chain with a 200-flight Monte Carlo that includes injected sensor faults. The project is built entirely on open-source
tools (NASA CEA, FreeCAD with FEM/CalculiX, Gmsh, SU2, ParaView, RocketPy, OpenRocket, XFLR5, OpenVSP, GMAT, Python) and is driven from a single parameter file so that every discipline always works on the same vehicle.

> **Scope.** This is a low-fidelity design study validated against independent tools and closed-form solutions. It is **not** a flight-qualified design: propellant burn rate, material allowables, parachute
> coefficients and sensor noise are documented assumptions (`docs/assumptions.md`), and no static-fire or flight data were used.

## Contents
1. [Key results](#1-key-results) 2. [Requirements and verification](#2-requirements-and-verification) 3. [System architecture](#3-system-architecture)
4. [Results by discipline](#4-results-by-discipline) 5. [Verification and validation](#5-verification-and-validation) 6. [Installation and usage](#6-installation-and-usage)
7. [Repository structure](#7-repository-structure) 8. [Assumptions, limitations and open items](#8-assumptions-limitations-and-open-items) 9. [Documentation](#9-documentation) 10. [License](#10-license-and-acknowledgements)

---
## 1. Key results

| Item | Result |
|---|---|
| Vehicle | 2.00 m long, 100 mm diameter, tangent-ogive nose, 4 trapezoidal fins, dual-event recovery, 1 kg payload; liftoff mass 7.92 kg, CG 1.18 m from the nose |
| Propulsion | L-class AP/Al/HTPB solid motor (BATES grain): 2895 N·s, burn time 3.5 s, I<sub>sp</sub> 238 s, peak chamber pressure 60 bar; CEA: T<sub>c</sub> 3252 K, c* 1576 m/s |
| Apogee (AGL) | RocketPy 6-DoF **3005 m** · fast 2-D model 3001 m · OpenRocket 2814 m (-6.4 %, see §8) |
| Flight envelope | max Mach 1.00, max dynamic pressure 67 kPa, max acceleration 13.7 g, rail-exit speed 19.9 m/s (4 m rail) |
| Stability | 2.24 calibres at liftoff, 3.28 at burnout (Barrowman, RocketPy and OpenRocket agree) |
| Structure | fin safety factor 8.6, thrust bulkhead 39.2, fin-flutter margin 1.68 |
| Avionics | Kalman altitude error 1.25 m RMS during ascent; drogue fires 0.55 s after apogee; touchdown 6.5 m/s |
| Monte Carlo | 200 dispersed flights, 22 with injected sensor faults: **100 % correct recovery** (95 % CI ≥ 98 %); apogee 2989 ± 140 m |
| Verification | 28 cross-checks passed, 1 open discrepancy, 2 informational entries (`docs/validation_log.md`) |

---
## 2. Requirements and verification

| ID | Requirement | Result | Status | Where |
|---|---|---|---|---|
| R1 | Nominal apogee 3000 m AGL ± 300 m | sim2d 3001 m, RocketPy 3005 m, OpenRocket 2814 m | PASS | 03_trajectory |
| R2 | Payload >= 1 kg in the nose | 1.0 kg lumped payload | PASS | common/params.py |
| R3 | Static margin >= 1.5 cal at liftoff and <= 4.0 cal at burnout | 2.24 / 3.28 cal (RocketPy) | PASS | 03_trajectory |
| R4 | Rail-exit speed >= 15 m/s | 19.9 m/s on a 4 m rail | PASS | 03_trajectory |
| R5 | Max Mach <= 1.2 (fin / supersonic effects not modelled beyond this) | nominal 1.00, Monte-Carlo max 1.11 | PASS | 07_monte_carlo |
| R6 | Fin flutter margin >= 1.5 over the trajectory | 1.68 | PASS | 05_fea/fin_flutter.py |
| R7 | Structural safety factor >= 2 on limit load x 1.5 | fin 8.6, thrust bulkhead 39.2 | PASS | 05_fea |
| R8 | Avionics: correct drogue/main/touchdown in >= 95 % of dispersed flights incl. injected sensor faults | 100.0 % of 200 (95 % CI 98.1-100.0 %) | PASS | 07_monte_carlo |
| R9 | Kalman altitude RMS error < 3 m during ascent | nominal 1.25 m, MC mean 2.00 m | PASS | 06_avionics |
| R10 | Chamber pressure <= 80 bar | 60.3 bar | PASS | 01_propulsion |

Requirement definitions: `docs/requirements.md`.

---
## 3. System architecture

All disciplines read the same parameter set (`common/params.py`); each stage writes its headline numbers to `results/results.json`, and every cross-check is recorded in `docs/validation_log.md`.

```mermaid
flowchart LR
    P["common/params.py<br/>single source of truth"] --> A["01 Propulsion<br/>NASA CEA, BATES grain"]
    P --> C["02 CAD<br/>FreeCAD"]

    T["03 Trajectory<br/>fast 2-D, RocketPy, OpenRocket"]
    F["04 CFD<br/>Gmsh, SU2, ParaView"]
    S["05 Structures<br/>FreeCAD FEM, CalculiX"]
    V["06 Avionics in the loop<br/>sensors, Kalman, state machine, telemetry"]
    M["07 Monte Carlo<br/>dispersions + sensor faults"]
    X["08 Extensions<br/>orbital, fin aerodynamics"]

    A -->|"thrust curve, .eng"| T
    C -->|"mass, CG, inertia"| T
    F -->|"Cd(M)"| T
    T -->|"q_max, thrust"| S
    T -->|"truth flight"| V
    V -->|"parachute commands"| T
    V --> M
    T --> X
```

---
## 4. Results by discipline

### 4.1 Vehicle design and CAD (FreeCAD)
The parametric FreeCAD model (12 parts: nose cone, body tube, three aluminium bulkheads, motor-mount tube, two centering rings, four fins) is built by `02_cad/build_rocket_cad.py`, which exports STEP, STL, an
`.FCStd` document, mass properties (mass, CG and inertia for the dry and loaded vehicle) and an interference check (0 mm³ overlap). CAD structural mass (3.523 kg) agrees with an independent analytic budget to 0.2 %.

| | |
|:--:|:--:|
| ![Assembly, transparent shell](02_cad/screenshots/freecad_xray.png) | ![Tail section](02_cad/screenshots/freecad_tail_closeup.png) |
| *FreeCAD: transparent shell showing bulkheads BH1–BH3, centering rings and motor-mount tube* | *FreeCAD: fins, centering rings and motor-mount tube* |
| ![FreeCAD model tree and 3-D view](docs/images/user_screenshots/freecad_model_windows.png) | ![General arrangement](02_cad/drawings/SR1_general_arrangement.png) |
| *FreeCAD 26.3 on Windows: model tree and 3-D view* | *General-arrangement drawing (dimensions in mm)* |

![CAD rotation](02_cad/renders/cad_rotation.gif)
![Exploded view](02_cad/renders/cad_exploded.png)

### 4.2 Propulsion (NASA CEA, BATES grain design)
The propellant (AP/Al/HTPB 70/15/15 wt %, p<sub>c</sub> = 50 bar, ε = 6) is analysed with the NASA CEA Python package. A three-grain BATES motor is designed with quasi-steady internal ballistics and the grain length
is solved so that the simulated apogee meets the 3 000 m requirement. Delivered I<sub>sp</sub> (238 s) is consistent with the CEA prediction (235 s, +1.0 %). The thrust curve is exported as a RASP `.eng` file for RocketPy and OpenRocket.

| | |
|:--:|:--:|
| ![Thrust and chamber pressure](01_propulsion/motor_curves.png) | ![CEA performance](01_propulsion/cea/cea_isp_vs_al.png) |
| *Thrust curve and chamber pressure (limit 80 bar)* | *NASA CEA: I<sub>sp</sub> versus aluminium content and chamber pressure* |

Motor data: propellant mass 1.24 kg, grain length 135 mm × 3, throat Ø 12.4 mm, exit Ø 30.4 mm, liftoff thrust-to-weight 4.9.

### 4.3 Trajectory and stability (fast 2-D model, RocketPy, OpenRocket)
Three independent simulators fly the same vehicle. Stability is also computed by hand (Barrowman) and agrees with RocketPy to better than 1 %.

![Trajectory comparison](03_trajectory/outputs/compare_trajectories.png)

OpenRocket 23.09 (run through its Java API; the resulting `SR1_Kestrel.ork` opens in the OpenRocket GUI) provides the independent reference:

| | |
|:--:|:--:|
| ![OpenRocket vertical motion](03_trajectory/openrocket/images/openrocket_plot_vertical.png) | ![OpenRocket stability](03_trajectory/openrocket/images/openrocket_plot_stability.png) |
| *OpenRocket: altitude, velocity and acceleration with ignition, burnout, apogee and parachute events* | *OpenRocket: stability margin and CP/CG versus time* |

### 4.4 Computational fluid dynamics (Gmsh, SU2, ParaView)
Axisymmetric Euler solutions of the body (without fins) at Mach 1.1, 1.3, 1.6 and 2.0 supply the nose wave drag, which calibrates the transonic/supersonic part of the drag model. Skin friction and base drag are added
from correlations (inviscid flow cannot predict them), and fin drag remains empirical (`docs/cfd_notes.md`). A mesh study at Mach 2 (coarse 0.020 → medium 0.048 → fine 0.058) shows the result is converging; treat it as ±15 %.

![Mach field at M=2.0](04_cfd/paraview/paraview_mach_M2.0.png)
![Pressure coefficient at M=2.0](04_cfd/paraview/paraview_cp_M2.0.png)

| | |
|:--:|:--:|
| ![Mesh at the nose](04_cfd/paraview/paraview_mesh_nose.png) | ![Mach sweep](04_cfd/paraview/paraview_mach_sweep.gif) |
| *Fine mesh at the nose (ParaView)* | *Mach field, M = 1.1 → 2.0 (ParaView)* |
| ![Cd versus Mach](04_cfd/cd_vs_mach.png) | ![Flow field, matplotlib](04_cfd/flowfield_M2.0.png) |
| *Body drag coefficient: SU2-calibrated vs. empirical model* | *Mach and C<sub>p</sub> fields (Python post-processing)* |

### 4.5 Structural analysis (FreeCAD FEM, CalculiX)
Three linear-static cases with second-order tetrahedra (Gmsh): the fin at 1.5 × limit aerodynamic load (peak 28 MPa), the thrust bulkhead at 1.5 × maximum thrust, and a verification disc
compared with closed-form plate theory including shear deformation (deflection −1.7 %, edge stress −0.4 %). Fin flutter is evaluated with the NACA TN D-4197 boundary along the trajectory (minimum margin 1.68).

| | |
|:--:|:--:|
| ![FEM fin von Mises](05_fea/screenshots/freecad_fem_A_vm.png) | ![FEM bulkhead von Mises](05_fea/screenshots/freecad_fem_B_vm.png) |
| *FreeCAD FEM: fin, von Mises stress (Pa), peak near the root* | *FreeCAD FEM: thrust bulkhead, von Mises stress (Pa)* |
| ![FEM fin model](docs/images/user_screenshots/freecad_fem_fin_windows.png) | ![FEM verification](05_fea/figures/fea_verification.png) |
| *FreeCAD 26.3 on Windows: fin mesh, constraints, load and result* | *Verification case versus closed-form theory* |

### 4.6 Avionics and flight software (in the loop)
The flight software is written in plain scalar Python so that it can be ported to a microcontroller: two-axis accelerometer, gyro and barometer models (bias, noise, clipping, dropouts); a pad-calibrated pitch estimator;
a three-state Kalman filter (height, vertical velocity, accelerometer bias) with innovation gating; a PAD → BOOST → COAST → DROGUE → MAIN → LANDED state machine with launch, burnout, speed and time lock-outs and fallbacks;
and 24-byte telemetry packets with CRC-16 over a lossy link. The commands are fed back into the simulation, so the flight depends on the avionics. 21 automated tests cover units and fault injection.

![Closed-loop flight](06_avionics/outputs/avionics_nominal.png)

Fault-injection testing exposed and fixed three real defects, each now a regression test: a frozen barometer driving the filter to a stale altitude (early drogue), barometer noise combined with a running maximum producing a false apogee, and a transonic static-port disturbance mimicking apogee.

### 4.7 Monte Carlo (200 flights)
Dispersions: thrust 3 %, C<sub>d</sub> 7 %, mass 2 %, wind 0–8 m/s in either direction, launch angle 1.5°, plus random barometer dropouts, accelerometer failures and transonic pressure disturbances. Apogee 2989 ± 140 m
(97.5 % inside the 2 700–3 300 m window); 95 % of landings within 1196 m of the pad; maximum drogue-deployment airspeed 39 m/s (limit 40 m/s).

![Monte Carlo overview](07_monte_carlo/plots/mc_overview.png)

### 4.8 Extensions
**Orbital analysis (GMAT).** The rocket delivers about 398 m/s of ideal Δv; a 400 km orbit needs about 8715 m/s (22× more), i.e. a single-stage mass ratio near 24.
`08_extensions/gmat/leo_hohmann_to_geo.script` models a 400 km LEO → GEO Hohmann transfer (Δv = 2.40 + 1.46 km/s) and executes in GMAT.

| | |
|:--:|:--:|
| ![GMAT mission](docs/images/user_screenshots/gmat_hohmann_windows.png) | ![Hohmann transfer](08_extensions/orbital/hohmann_transfer.png) |
| *GMAT: execution of the included script ("Mission run completed")* | *LEO → GEO transfer (same numbers, Python)* |

**Fin aerodynamics (XFLR5, OpenVSP/VSPAERO, vortex lattice).** The fin and its mirror image about the body (full wing: semi-span 70 mm, root chord 180 mm, tip chord 60 mm, 90 mm leading-edge sweep) was analysed with the
project's vortex-lattice code (C<sub>L,α</sub> = 1.74 per rad; Helmbold 1.70, Barrowman 1.68), with XFLR5 and with OpenVSP/VSPAERO. Input files are in `08_extensions/aircraft_openvsp/vsp_xflr5_inputs/`.

| | | |
|:--:|:--:|:--:|
| ![XFLR5 foil analysis](docs/images/user_screenshots/xflr5_foil_analysis_windows.png) | ![XFLR5 plane analysis](docs/images/user_screenshots/xflr5_plane_vlm2_windows.png) | ![VSPAERO results](docs/images/user_screenshots/vspaero_results_windows.png) |
| *XFLR5 6.47, Direct Foil Analysis of the fin section (Re = 100 000, viscous)* | *XFLR5 6.47, plane analysis (3-D panels/VLM2, 30 m/s, S<sub>ref</sub> = 0.017 m², span 0.140 m)* | *OpenVSP VSPAERO results manager: C<sub>L,tot</sub> vs. α at M = 0.3* |

| Tool | Reading | C<sub>L,α</sub> (per rad) | Relative to project VLM (1.74) | Status |
|---|---|---|---|---|
| Project vortex lattice | reference | 1.74 | – | reference |
| XFLR5 plane (VLM2) | C<sub>L</sub> ≈ 0.29 at 10° | ≈ 1.66 | −4.7 % | agrees |
| OpenVSP VSPAERO | C<sub>L</sub> ≈ 0.18 at 4°, ≈ 0.355 at 8° | ≈ 2.54 | +46 % | **open** – see §8 |
| AVL (`fin.avl` provided) | – | – | – | not run |

Readings are taken from the plots (≈ ±0.01 in C<sub>L</sub>).

---
## 5. Verification and validation

Every cross-check is logged with its reference, value, difference and tolerance in `docs/validation_log.md` (28 PASS, 1 FAIL, 2 INFO). Highlights:

| Check | Result |
|---|---|
| CAD structural mass vs. analytic budget | −0.2 % |
| Fast 2-D model vs. RocketPy 6-DoF: apogee / time to apogee / max dynamic pressure | −0.1 % / −0.2 % / −0.1 % |
| Static margin, Barrowman vs. RocketPy (liftoff / burnout) | +0.8 % / +0.1 % |
| OpenRocket vs. FreeCAD: liftoff mass / CG | 0.0 % / +0.1 % |
| OpenRocket vs. Barrowman: CP position / static margin (α < 1°) | −1.4 % / −8.4 % |
| OpenRocket vs. RocketPy: rail-exit speed / max Mach | +0.2 % / −3.3 % |
| **OpenRocket vs. RocketPy: apogee** | **-6.4 % (tolerance 6 %) – open item** |
| SU2 nose wave drag at M = 2 vs. empirical estimate | +10.4 % |
| FEM verification plate vs. closed form: deflection / edge stress | −1.7 % / −0.4 % |
| Vortex lattice vs. Helmbold (rectangular wing AR 5; SR-1 fin) | −3.3 % / +2.6 % |
| XFLR5 vs. project vortex lattice (fin C<sub>L,α</sub>) | ≈ −5 % |
| Monte Carlo recovery success (200 flights) | 100 % (95 % CI 98.1–100 %) |

---
## 6. Installation and usage

**Requirements.** Python 3.9+ and `pip install -r requirements.txt` (NumPy, SciPy, Matplotlib, PyYAML, pytest, `cea`, RocketPy, Gmsh, meshio, Pillow). Optional external tools (stages are skipped with an explanatory message if absent):
FreeCAD ≥ 0.21 (CAD and FEM; includes CalculiX and Gmsh on Windows/macOS), SU2 ≥ 7.5, ParaView, a Java JDK 17+ with the OpenRocket 23.09 jar, GMAT, OpenVSP, XFLR5.

```bash
python scripts/run_all.py --check        # report installed / missing packages and tools
python scripts/run_all.py --install      # install missing Python packages, then run
python scripts/run_all.py                # run every stage whose tools are available; prints a status table
python scripts/run_all.py --only 1,2,3   # selected stages (1 propulsion, 2 CAD, 3 trajectory, 4 CFD, 5 FEA, 6 avionics, 7 Monte Carlo, 8 extensions, 9 report, 10 gallery)
python scripts/run_all.py --mc-runs 50   # shorter Monte Carlo
pytest tests 06_avionics/tests -q        # 21 unit and fault-injection tests
```
Tool locations are detected on `PATH` and in the usual install folders; override with `FREECADCMD`, `FREECAD_GUI`, `SU2_CFD`, `PVBATCH`, `CCX_BIN`, `GMSH_BIN`, `JAVA`, `OPENROCKET_JAR`.
On Windows, for example: `$env:FREECADCMD = "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe"`.

**Running the FreeCAD scripts from the Python console** (GUI):
```python
import os
os.environ["ROCKET_OUT"] = r"C:\path\to\project\02_cad"
exec(open(r"C:\path\to\project\02_cad\build_rocket_cad.py").read())
# FEM: set ROCKET_OUT to ...\05_fea and exec 05_fea\fem_analysis_freecad.py
```
**Changing the design.** Edit `common/params.py`, then `python scripts/sync_freecad_scripts.py` (re-embeds the dimensions into the FreeCAD scripts) and re-run the pipeline.
Detailed per-tool instructions (FreeCAD, SU2, ParaView, OpenRocket, GMAT, OpenVSP, XFLR5, AVL) are in `docs/STEP_BY_STEP_GUIDE.md`.

**Outputs.** STEP/STL/FCStd (`02_cad`), FEM decks and results (`05_fea`), SU2 meshes, configurations and `.vtu` solutions (`04_cfd`), `SR1_Kestrel.ork` and the RASP motor file, all figures, the report
(`docs/report/Capstone_Report.html`; open in a browser and print to PDF), `results/results.json` (headline numbers) and `docs/GALLERY.md` (all pictures).

---
## 7. Repository structure
```
common/            parameters, atmosphere, drag model, 2-D simulator, stability, validation logger
00_setup/          environment check
01_propulsion/     cea_run.py, motor_sizing.py → thrust_curve.csv, capstone_K.eng, motor_design.json
02_cad/            build_rocket_cad.py (FreeCAD) → FCStd, step/, stl/, mass_properties.*, screenshots/, renders/, drawings/
03_trajectory/     trajectory_sim.py, rocketpy_sim.py, openrocket/ (BuildSR1.java, SR1_Kestrel.ork, images/), comparison script
04_cfd/            make_mesh.py, su2_cfg.py, run_sweep.py, postprocess.py, su2_cases/, paraview_render.py, paraview/
05_fea/            fem_analysis_freecad.py (FreeCAD FEM + CalculiX), calculix_inp/, fin_flutter.py, screenshots/, figures/
06_avionics/       sensors, kalman, state_machine, telemetry, run_avionics_in_loop.py, tests/
07_monte_carlo/    mc_config.yaml, run_mc.py, mc_results.csv, plots/
08_extensions/     orbital/ (analysis, GMAT script), aircraft_openvsp/ (vortex lattice; OpenVSP, XFLR5, AVL inputs)
docs/              report, gallery, validation log, requirements, assumptions, scope coverage, CFD notes, step-by-step guide, images/
scripts/           run_all.py, make_gallery.py, sync_freecad_scripts.py
tests/             core-library tests
results/           results.json, validation.json
```
Screenshots of external tools are stored in `docs/images/user_screenshots/` (`freecad_model_windows.png`, `freecad_fem_fin_windows.png`, `gmat_hohmann_windows.png`, `xflr5_foil_analysis_windows.png`, `xflr5_plane_vlm2_windows.png`, `vspaero_results_windows.png`).

**Verified environments.** Windows (FreeCAD 26.3, GMAT, XFLR5 6.47, OpenVSP) and Linux (Python 3.12, FreeCAD 26.3, CalculiX 2.24, SU2 8.x, ParaView 5.13, OpenRocket 23.09 on OpenJDK 21). The FreeCAD API calls used are standard Part/FEM workbench calls; versions other than 26.3 have not been tested.

---
## 8. Assumptions, limitations and open items

**Assumptions** (full register in `docs/assumptions.md`): propellant formulation and burn-rate law (6 mm/s at 50 bar, n = 0.35), propellant density, c* and C<sub>f</sub> efficiencies, material allowables (G10, Al 6061-T6), parachute C<sub>d</sub>·A, sensor noise levels, ISA atmosphere with constant wind.

**Limitations.**
- Models are validated against other models and closed-form solutions only; there is no static-fire, wind-tunnel or flight data.
- CFD is inviscid, axisymmetric and body-only; it provides nose wave drag only. A viscous (RANS) configuration is generated but not converged and is not used for any result.
- The fast simulator is a 2-D point-mass model with an attitude lag law; RocketPy provides the 6-DoF cross-check but is not coupled to the avionics loop.
- Avionics success rates describe the software against simulated sensors, not hardware.
- Not modelled: fin–body joint design, aerodynamic heating, roll dynamics, parachute opening shock.

**Open items.**
1. *OpenRocket apogee 2814 m vs. 3005 m (-6.4 %).* OpenRocket's drag (transonic rise, angle-of-attack effects) exceeds the empirical model. After correcting two modelling flaws found through this comparison the drag agrees to about 10 % in the subsonic range; the apogee should be treated as uncertain by roughly −6 %, which the 7 % drag dispersion in the Monte Carlo covers.
2. *VSPAERO fin lift slope.* The OpenVSP run gives C<sub>L,α</sub> ≈ 2.5 per rad against 1.7 from the vortex-lattice code, XFLR5 and Helmbold. Compressibility at M = 0.3 explains only about 5 %. The most likely cause is a geometry or reference-area setting. To resolve: confirm that the total span reads 0.140 m (the OpenVSP `Span` field of a symmetric section is the semi-span, 0.070 m), that Sref = 0.0168 m², bref = 0.140 m and cref = 0.12 m in the VSPAERO setup, and re-run at Mach 0.01 (expected ≈ 1.74).
3. *AVL* input (`fin.avl`) is provided but has not been run.
4. *CFD mesh convergence:* medium and fine meshes differ by 18 % at Mach 2; further refinement would tighten the nose-wave-drag value.

---
## 9. Documentation
| Document | Content |
|---|---|
| `docs/report/Capstone_Report.html` | Full technical report with figures and the validation table |
| `docs/GALLERY.md` | All output images, grouped by tool output and by generated plots |
| `docs/validation_log.md` | Every cross-check with reference, value, difference, tolerance |
| `docs/requirements.md`, `docs/requirements_verification.md` | Requirements and verification status |
| `docs/assumptions.md` | Assumptions register |
| `docs/scope_coverage.md` | Mapping of the nine programme topics to project modules with depth of coverage |
| `docs/cfd_notes.md` | CFD method, limits and mesh study |
| `docs/STEP_BY_STEP_GUIDE.md` | Installation and operation of each tool |
| `docs/outreach/` | Email, post and CV-bullet drafts |

---
## 10. License and acknowledgements
Released under the MIT License (`LICENSE`). The project builds on NASA CEA, FreeCAD (LGPL), CalculiX (GPL), Gmsh (GPL), SU2 (LGPL), ParaView (BSD), RocketPy (MIT), OpenRocket (GPL), XFLR5, OpenVSP/VSPAERO (NASA Open Source Agreement) and GMAT (Apache 2.0); each keeps its own licence.
