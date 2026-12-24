# SR-1 Kestrel
### Avionics-Centric Design, Simulation and Flight Software for a Small Sounding Rocket

SR-1 Kestrel is an end-to-end, simulation-based engineering study of a 2 m, 3 km-apogee sounding rocket. It connects propulsion design, CAD, trajectory analysis, CFD, structural analysis and
flight-software development in a single reproducible pipeline, and uses only open-source tools. The central contribution is the **avionics chain** - sensor models, a Kalman-filter state estimator,
a flight state machine and a CRC-protected telemetry link - flown in closed loop with the simulated vehicle and stress-tested with a 200-flight Monte Carlo campaign that includes injected sensor faults.

![Closed-loop flight](media/figures_for_linkedin/flight_animation.gif)

---

## Contents
1. [Key results](#1-key-results) 2. [System architecture](#2-system-architecture) 3. [Output gallery](#3-output-gallery) 4. [Repository structure](#4-repository-structure) 5. [Getting started](#5-getting-started)
6. [Verification and validation](#6-verification-and-validation) 7. [Engineering findings](#7-engineering-findings) 8. [Toolchain and platform status](#8-toolchain-and-platform-status) 9. [Limitations](#9-limitations)
10. [Roadmap](#10-roadmap) 11. [Documentation index](#11-documentation-index) 12. [License](#12-license)

---

## 1. Key results

| Area | Result |
|---|---|
| Vehicle | 2.0 m long, 100 mm diameter, tangent-ogive nose, four trapezoidal fins, dual-event recovery, 1 kg payload; liftoff mass 7.92 kg, CG 1.18 m from the nose |
| Propulsion | AP/Al/HTPB solid motor designed from NASA CEA data: L-class, 2895 N s total impulse, 3.5 s burn, I<sub>sp</sub> 238 s, peak chamber pressure 60 bar, thrust-to-weight 4.9 |
| Apogee | RocketPy 6-DoF 3005 m - fast 2-D simulation 3001 m - OpenRocket 2814 m (-6.4 %, see [Limitations](#9-limitations)) |
| Stability | static margin 2.24 calibers at liftoff, 3.28 at burnout; Barrowman hand calculation, RocketPy and OpenRocket agree within 10 % |
| Flight envelope | max Mach 1.00, max dynamic pressure 67 kPa, rail-exit speed 19.9 m/s |
| Structures | fin safety factor 8.6, thrust-bulkhead safety factor 39.2, minimum fin-flutter margin 1.68; FEM verification case within 2 % of closed-form theory |
| State estimation | Kalman-filter altitude error 1.25 m RMS during ascent |
| Recovery | drogue 0.55 s after true apogee, main at about 290 m, touchdown 6.5 m/s |
| Monte Carlo | 200 dispersed flights, 22 with injected sensor faults: **100 % correct recovery** (95 % confidence lower bound 98 %); apogee 2989 +/- 140 m |
| Verification | all 10 design requirements met; 28 cross-checks passed, 1 open finding, 2 informational ([log](docs/validation_log.md)) |

---

## 2. System architecture

```mermaid
flowchart LR
  P[1 Propulsion<br/>NASA CEA + BATES grain] --> C[2 CAD and mass properties<br/>FreeCAD]
  C --> T[3 Trajectory and stability<br/>RocketPy / OpenRocket]
  T --> F[4 CFD<br/>Gmsh + SU2 + ParaView]
  F --> S[5 Structures<br/>FreeCAD FEM + CalculiX]
  S --> A[6 Avionics software<br/>sensors, Kalman filter, state machine, telemetry]
  A --> M[7 Monte Carlo<br/>200 flights with faults]
  M --> V[8 Verification and report]
```

All stages read a single parameter file (`common/params.py`), so geometry, masses and mission limits cannot diverge between tools. Each stage hands its results to the next
(thrust curve - mass and CG - trajectory - drag and loads - sensor inputs - dispersions) and every result is cross-checked against a second, independent method.

![Pipeline](docs/images/diagram_pipeline.png)

---

## 3. Output gallery

### 3.1 CAD (FreeCAD)
| | |
|---|---|
| ![](02_cad/screenshots/freecad_xray.png) | ![](02_cad/screenshots/freecad_tail_closeup.png) |
| *Assembly with transparent shell: bulkheads BH1-BH3, centering rings, motor mount tube* | *Tail section: four fins, centering rings, motor mount tube* |

![General arrangement](02_cad/drawings/SR1_general_arrangement.png)

### 3.2 Propulsion (NASA CEA)
| | |
|---|---|
| ![](01_propulsion/motor_curves.png) | ![](01_propulsion/cea/cea_isp_vs_al.png) |
| *Thrust curve and chamber pressure (quasi-steady internal ballistics)* | *Specific impulse versus aluminium content and chamber pressure* |

### 3.3 Trajectory and flight simulation (OpenRocket, RocketPy)
![OpenRocket vertical motion](03_trajectory/openrocket/images/openrocket_plot_vertical.png)
| | |
|---|---|
| ![](03_trajectory/openrocket/images/openrocket_plot_stability.png) | ![](03_trajectory/outputs/compare_trajectories.png) |
| *OpenRocket stability along the flight* | *RocketPy versus the fast 2-D simulation* |

### 3.4 CFD (SU2 solutions rendered in ParaView)
![Mach number, M = 2.0](04_cfd/paraview/paraview_mach_M2.0.png)
![Pressure coefficient, M = 2.0](04_cfd/paraview/paraview_cp_M2.0.png)
| | |
|---|---|
| ![](04_cfd/paraview/paraview_mesh_nose.png) | ![](04_cfd/paraview/paraview_mach_sweep.gif) |
| *Unstructured mesh at the nose (fine level)* | *Mach field, M = 1.1 to 2.0* |

![Drag coefficient versus Mach](04_cfd/cd_vs_mach.png)

### 3.5 Structures (FreeCAD FEM workbench, CalculiX)
| | |
|---|---|
| ![](05_fea/screenshots/freecad_fem_A_vm.png) | ![](05_fea/screenshots/freecad_fem_B_vm.png) |
| *Fin, von Mises stress at limit load x 1.5 (peak 28 MPa at the root)* | *Thrust bulkhead, von Mises stress (peak 7 MPa)* |
| ![](docs/images/user_screenshots/freecad_fem_fin_windows.png) | ![](docs/images/user_screenshots/freecad_model_windows.png) |
| *FEM set-up on Windows: mesh, constraints, load, result* | *FreeCAD model tree and 3-D view on Windows* |

### 3.6 Avionics and Monte Carlo
![Closed-loop flight](06_avionics/outputs/avionics_nominal.png)
![Monte Carlo overview](07_monte_carlo/plots/mc_overview.png)

### 3.7 Fin aerodynamics cross-check (XFLR5, OpenVSP/VSPAERO)
Reference: the project's vortex-lattice code, C<sub>L,alpha</sub> = 1.74 per rad ([inputs and instructions](08_extensions/aircraft_openvsp/vsp_xflr5_inputs/README_OPENVSP_XFLR5_AVL.md)).

| | | |
|---|---|---|
| ![](docs/images/user_screenshots/xflr5_foil_analysis_windows.png) | ![](docs/images/user_screenshots/xflr5_plane_vlm2_windows.png) | ![](docs/images/user_screenshots/vspaero_results_windows.png) |
| *XFLR5 direct foil analysis of the fin section* | *XFLR5 plane analysis (VLM2, 30 m/s)* | *OpenVSP VSPAERO sweep (M = 0.3)* |

| Case | Reading from the plot | C<sub>L,alpha</sub> | Difference to reference | Status |
|---|---|---|---|---|
| XFLR5 plane, VLM2 | C<sub>L</sub> = 0.29 at 10 deg | 1.66 /rad | -4.7 % | agrees |
| XFLR5 foil, 2-D | linear C<sub>l</sub>-alpha, thin symmetric section | about 2 pi /rad | - | consistent with thin-airfoil theory |
| OpenVSP VSPAERO | C<sub>L</sub> = 0.178 at 4 deg, 0.355 at 8 deg | 2.54 /rad | +46 % | open - reference settings under review |

Compressibility at M = 0.3 accounts for only about 5 % of the VSPAERO difference. The remaining factor points to the span/reference-area set-up of that case (the OpenVSP *Span* field of a symmetric
section is the semi-span, 0.070 m); the verification checklist is in the inputs folder. AVL input files are provided but AVL was not run.

### 3.8 Orbital extension (GMAT)
| | |
|---|---|
| ![](docs/images/user_screenshots/gmat_hohmann_windows.png) | ![](08_extensions/orbital/delta_v_budget.png) |
| *GMAT executing the LEO-to-GEO Hohmann transfer script* | *Delta-v budget: this rocket versus orbital requirements* |

The rocket provides about 398 m/s of ideal delta-v; a 400 km orbit needs about 8715 m/s (22 times more).

A complete picture index is in [`docs/GALLERY.md`](docs/GALLERY.md).

---

## 4. Repository structure
```
common/            single source of truth: parameters, atmosphere, drag model, 2-D simulator, stability, validation logger
00_setup/          environment check
01_propulsion/     NASA CEA analysis, BATES motor sizing -> thrust_curve.csv, capstone_K.eng, motor_design.json
02_cad/            FreeCAD build script -> .FCStd, STEP, STL, mass properties; screenshots/, renders/, drawings/
03_trajectory/     fast simulation, RocketPy, OpenRocket (BuildSR1.java, SR1_Kestrel.ork), cross-validation
04_cfd/            Gmsh mesher, SU2 configuration/driver, post-processing, ParaView render script, su2_cases/
05_fea/            FreeCAD FEM + CalculiX script, .inp decks, fin-flutter analysis, screenshots/
06_avionics/       sensors, Kalman filter, state machine, telemetry, closed-loop runner, 13 pytest cases
07_monte_carlo/    dispersion configuration, runner, results and plots
08_extensions/     orbital analysis and GMAT script; fin aerodynamics (vortex lattice) with OpenVSP/XFLR5/AVL inputs
docs/              report, validation log, requirements, assumptions, scope coverage, CFD notes, step-by-step guide
scripts/           run_all.py (pipeline), make_gallery.py, sync_freecad_scripts.py
results/           results.json (headline numbers), validation.json
```

---

## 5. Getting started

**Requirements:** Python 3.9+ (3.12 tested). Optional external tools unlock further stages: FreeCAD (CAD and FEM), SU2 (CFD), ParaView (renders), Java 17+ with the OpenRocket jar.

```bash
pip install -r requirements.txt
python scripts/run_all.py --check       # report installed / missing tools
python scripts/run_all.py --install     # optional: install missing Python packages
python scripts/run_all.py               # run every stage whose tools are available
pytest tests 06_avionics/tests -q       # 21 automated tests
```
`run_all.py` detects tools on `PATH` and in the usual install folders; stages whose tools are missing are skipped with a reason, and a status table is printed at the end. Locations can be set explicitly:

```powershell
$env:FREECADCMD = "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe"
$env:SU2_CFD    = "C:\SU2\bin\SU2_CFD.exe"
$env:PVBATCH    = "C:\Program Files\ParaView 5.13\bin\pvbatch.exe"
$env:OPENROCKET_JAR = "C:\Tools\OpenRocket-23.09.jar"
python scripts/run_all.py --only 2,3,5,9
```
Stages: 1 propulsion, 2 CAD, 3 trajectory, 4 CFD, 5 FEA, 6 avionics, 7 Monte Carlo, 8 extensions, 9 report, 10 gallery. Full-pipeline run time is about 15-20 minutes (CFD 6 min, Monte Carlo 3-7 min).
The FreeCAD scripts can also be pasted into the FreeCAD Python console; see the [step-by-step guide](docs/STEP_BY_STEP_GUIDE.md) (FreeCAD, SU2, ParaView, GMAT, OpenVSP, XFLR5, AVL, OpenRocket).
All generated artefacts (STEP/STL/FCStd, FEM decks, SU2 meshes and solutions, `.eng` motor file, `.ork` rocket file, figures) are included in the repository.

---

## 6. Verification and validation

### 6.1 Requirements
| ID | Requirement | Result |
|---|---|---|
| R1 | Apogee 3000 m +/- 300 m | 2999-3005 m (three simulators: 3001 / 3005 / 2814 m) |
| R2 | Payload >= 1 kg | 1.0 kg |
| R3 | Static margin >= 1.5 cal (liftoff), <= 4.0 cal (burnout) | 2.24 / 3.28 cal |
| R4 | Rail-exit speed >= 15 m/s | 19.9 m/s |
| R5 | Max Mach <= 1.2 | 1.00 nominal, 1.11 worst Monte Carlo case |
| R6 | Fin flutter margin >= 1.5 | 1.68 |
| R7 | Structural safety factor >= 2 | 8.6 (fin), 39.2 (bulkhead) |
| R8 | Correct recovery in >= 95 % of dispersed flights with sensor faults | 100 % of 200 |
| R9 | Kalman altitude error < 3 m RMS | 1.25 m nominal, 2.00 m Monte Carlo mean |
| R10 | Chamber pressure <= 80 bar | 60 bar |

### 6.2 Cross-checks (extract; full list in [`docs/validation_log.md`](docs/validation_log.md))
| Check | Reference | Difference |
|---|---|---|
| CAD structure mass | analytic mass budget | -0.2 % |
| Apogee: fast simulation vs RocketPy 6-DoF | RocketPy | -0.2 % |
| Static margin | Barrowman hand calculation vs RocketPy | within 1 % |
| Liftoff mass and CG | OpenRocket vs FreeCAD | 0 % / under 3 % |
| FEM clamped plate deflection | closed-form plate theory with shear | -1.7 % |
| Fin lift slope | XFLR5 VLM2 vs project vortex lattice | -4.7 % |
| Isp consistency | CEA-based prediction vs sized motor | under 1 % |

---

## 7. Engineering findings
Cross-checking surfaced several real design issues, each now fixed and covered by a regression test or validation entry:
* **Drag model.** Comparison with OpenRocket exposed an unjustified base-drag reduction and missing fin-edge drag in the empirical Cd; after correction the Cd agrees within about 10 % over the subsonic range.
* **Fin load case.** A vortex-lattice check showed the first fin load used the single-fin aspect ratio instead of the reflection-plane value; the load rose by 90 % and the FEA was re-run.
* **Frozen barometer.** A stale barometer pulled the Kalman filter to a wrong altitude and fired the drogue about 3 s early; fixed with a frozen-value monitor and innovation gating.
* **False apogee from noise.** Barometer noise combined with a running maximum could mimic a descent; fixed with smoothing and a hold time.
* **Transonic pressure spike.** A static-port disturbance near Mach 1 can look like apogee; fixed with a speed lock-out that times out so that a failed estimator cannot block deployment.

---

## 8. Toolchain and platform status
| Component | Status |
|---|---|
| NASA CEA, motor sizing, fast simulation, RocketPy, avionics, Monte Carlo, vortex lattice, orbital analysis | executed on Linux and Windows (Python 3.12) |
| FreeCAD 26.3 (CAD build, FEM workbench), CalculiX 2.24 | executed headless on Linux; CAD/FEM models and results also opened on Windows |
| Gmsh 4.15, SU2 8.x, ParaView 5.13 | executed on Linux (SU2 viscous path generated but not used) |
| OpenRocket 23.09 | simulation and plots produced through its Java API; the saved `.ork` file opens in the GUI |
| GMAT | included script executed on Windows |
| XFLR5 6.47, OpenVSP/VSPAERO | executed on Windows (see 3.7) |
| AVL | input files provided, not run |
| Hardware or flight testing | none |

---

## 9. Limitations
* **Simulation-only study.** No static-fire, wind-tunnel or flight data exist. Propellant burn rate, material allowables, parachute drag and sensor noise are documented assumptions ([`docs/assumptions.md`](docs/assumptions.md)); this is not a flight-qualified design.
* **Apogee uncertainty.** OpenRocket predicts -6.4 % relative to RocketPy and the fast simulation (higher transonic drag). The apogee should be treated as uncertain by roughly -6 %; the Monte Carlo drag dispersion (7 %) covers this.
* **CFD scope.** Axisymmetric Euler solutions of the body without fins; only the supersonic nose wave drag is taken from CFD. Skin friction, base drag and fin drag are empirical. The mesh study (0.020 / 0.048 / 0.058 at M = 2) shows the result is not fully converged (about 15 %). The viscous (RANS) set-up converges slowly and is not used. See [`docs/cfd_notes.md`](docs/cfd_notes.md).
* **Flight model.** The fast simulator is a 2-D point-mass model with an attitude lag law; RocketPy provides the 6-DoF cross-check but is not coupled to the avionics loop. Roll dynamics, thrust misalignment and parachute opening shock are not modelled.
* **Avionics.** Verified in software against simulated sensors; not yet run on embedded hardware. The success rate describes the software, not a physical flight computer.
* **Structures.** Linear static FEM with isotropic approximations of fibre-glass; no fin-body joint design, thermal or fatigue analysis.
* **Fin aerodynamics cross-check.** XFLR5 agrees with the reference; the OpenVSP/VSPAERO sweep (+46 %) is open pending a check of its span and reference-area settings; AVL not run.

---

## 10. Roadmap
1. Replay the RocketPy 6-DoF trajectory through the same sensor and avionics code.
2. Port the Kalman filter and state machine to C on a microcontroller (plain scalar code, already portable) and run hardware-in-the-loop with a real IMU and barometer.
3. Viscous CFD with fins at transonic Mach numbers to replace the empirical drag terms.
4. Close the VSPAERO reference-area check and run AVL.
5. Static-fire data to calibrate the motor model.

---

## 11. Documentation index
| Document | Content |
|---|---|
| [`docs/report/Capstone_Report.html`](docs/report/Capstone_Report.html) | Full technical report with figures (open in a browser; print to PDF) |
| [`docs/validation_log.md`](docs/validation_log.md) | Every cross-check with reference value, result, tolerance and status |
| [`docs/requirements.md`](docs/requirements.md), [`docs/requirements_verification.md`](docs/requirements_verification.md) | Requirements and their verification |
| [`docs/assumptions.md`](docs/assumptions.md) | Register of assumptions and their influence |
| [`docs/cfd_notes.md`](docs/cfd_notes.md) | What the CFD results can and cannot be used for |
| [`docs/scope_coverage.md`](docs/scope_coverage.md) | Coverage of the nine engineering topics and depth of each |
| [`docs/STEP_BY_STEP_GUIDE.md`](docs/STEP_BY_STEP_GUIDE.md) | Installation and tool-by-tool instructions |
| [`docs/GALLERY.md`](docs/GALLERY.md) | All figures |

---

## 12. License
MIT (see `LICENSE`). The tools used retain their own licenses: NASA CEA, FreeCAD (LGPL), SU2 (LGPL), ParaView (BSD), RocketPy (MIT), OpenRocket (GPL), Gmsh (GPL), CalculiX (GPL), XFLR5, OpenVSP and GMAT.
