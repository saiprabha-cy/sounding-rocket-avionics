# Validation log (auto-generated - do not edit by hand)

Every cross-check in the project. A PASS means agreement within the stated tolerance; it does NOT mean the design is flight-qualified.

| Stage | Check | Reference | Value | Diff | Tol | Status |
|---|---|---|---|---|---|---|
| 02_CAD | Body tube mass: CAD vs analytic | analytic: 1.88 kg | CAD: 1.88 kg | -0.00 % | ±1.0 % | PASS |
| 02_CAD | Fin mass (4x): CAD vs analytic | analytic: 0.1865 kg | CAD: 0.1865 kg | +0.00 % | ±1.0 % | PASS |
| 02_CAD | Structure mass: CAD vs analytic budget | analytic: 3.532 kg | CAD: 3.523 kg | -0.23 % | ±3.0 % | PASS |
| 03_OR | Apogee AGL: OpenRocket vs RocketPy | RocketPy: 3005 m | OpenRocket: 2814 m | -6.38 % | ±6.0 % | FAIL |
| 03_OR | Apogee gap OpenRocket vs RocketPy/sim2d | - | OpenRocket's drag (incl. transonic rise and AoA effects) is higher than the empirical Cd used by sim2d/RocketPy; treat the apogee as uncertain by about -6 %. MC cd_scale sigma = 7 % covers this. | - | - | INFO |
| 03_OR | CG at liftoff: OpenRocket vs FreeCAD | FreeCAD: 1.177 m | OpenRocket: 1.178 m | +0.13 % | ±3.0 % | PASS |
| 03_OR | CP position (AoA<1 deg): OpenRocket vs Barrowman | Barrowman: 1.402 m | OpenRocket: 1.382 m | -1.45 % | ±3.0 % | PASS |
| 03_OR | Liftoff mass: OpenRocket vs FreeCAD | FreeCAD: 7.915 kg | OpenRocket: 7.915 kg | -0.00 % | ±2.0 % | PASS |
| 03_OR | Max Mach: OpenRocket vs RocketPy | RocketPy: 1.001 | OpenRocket: 0.9676 | -3.29 % | ±6.0 % | PASS |
| 03_OR | Rail-exit speed: OpenRocket vs RocketPy | RocketPy: 19.85 m/s | OpenRocket: 19.88 m/s | +0.15 % | ±3.0 % | PASS |
| 03_OR | Static margin (AoA<1 deg): OpenRocket vs Barrowman | Barrowman: 2.42 cal | OpenRocket: 2.217 cal | -8.38 % | ±10.0 % | PASS |
| 03_TRAJ | Apogee AGL: 2-D sim vs RocketPy 6-DoF | RocketPy: 3005 m | sim2d: 3001 m | -0.13 % | ±2.0 % | PASS |
| 03_TRAJ | Max Mach: 2-D sim vs RocketPy | RocketPy: 1.001 | sim2d: 0.9997 | -0.08 % | ±3.0 % | PASS |
| 03_TRAJ | Max dynamic pressure: 2-D sim vs RocketPy | RocketPy: 6.687e+04 Pa | sim2d: 6.683e+04 Pa | -0.07 % | ±6.0 % | PASS |
| 03_TRAJ | Stability requirement (>=1.5 cal at liftoff, <=4 at burnout) | - | liftoff 2.26 cal, burnout 3.28 cal | - | - | PASS |
| 03_TRAJ | Static margin (burnout): Barrowman vs RocketPy | RocketPy: 3.28 cal | Barrowman: 3.283 cal | +0.07 % | ±5.0 % | PASS |
| 03_TRAJ | Static margin (liftoff): Barrowman vs RocketPy | RocketPy: 2.24 cal | Barrowman: 2.258 cal | +0.80 % | ±5.0 % | PASS |
| 03_TRAJ | Time to apogee: 2-D sim vs RocketPy | RocketPy: 23.65 s | sim2d: 23.6 s | -0.20 % | ±3.0 % | PASS |
| 03_TRAJ | Touchdown speed: 2-D sim vs RocketPy | RocketPy: 6.53 m/s | sim2d: 6.538 m/s | +0.12 % | ±15.0 % | PASS |
| 04_CFD | Mesh study M=2: coarse mesh trend | - | coarse 0.0203 -> medium 0.0476 -> fine 0.0580 (not fully converged; coarse is NOT usable) | - | - | INFO |
| 04_CFD | Mesh study M=2: medium vs fine nose wave CDp | fine: 0.05802 | medium: 0.04757 | -18.02 % | ±25.0 % | PASS |
| 04_CFD | Nose wave drag M=2: SU2 Euler vs empirical | empirical: 0.05255 | SU2: 0.05802 | +10.41 % | ±30.0 % | PASS |
| 05_FEA | Clamped plate deflection: FEM vs closed form (thin plate + shear) | analytic: 0.01554 mm | FEM: 0.01527 mm | -1.74 % | ±5.0 % | PASS |
| 05_FEA | Clamped plate edge stress: FEM vs thin-plate theory | analytic: 17.28 MPa | FEM von Mises: 17.22 MPa | -0.36 % | ±5.0 % | PASS |
| 05_FEA | Fin flutter (Martin/NACA TN D-4197), min V_f/V along trajectory | - | min margin 1.7 at t=3.5 s, h=491 m, V=338 m/s (requirement >= 1.5) | - | - | PASS |
| 05_FEA | Safety factor A_fin_limit_load | - | sigma_vm 28.0 MPa vs allowable 240 MPa -> SF 8.6 (requirement >= 2) | - | - | PASS |
| 05_FEA | Safety factor B_thrust_bulkhead | - | sigma_vm 7.0 MPa vs allowable 276 MPa -> SF 39.2 (requirement >= 2) | - | - | PASS |
| 07_MC | Avionics success rate over 200 dispersed flights (incl. injected faults) | - | 100.0 % (95 % CI 98.1-100.0 %), requirement >= 95 % | - | - | PASS |
| 08_EXT | Fin CLalpha (fin alone): Barrowman vs VLM | VLM: 1.743 /rad | Barrowman: 1.678 /rad | -3.75 % | ±10.0 % | PASS |
| 08_EXT | Fin CLalpha (with reflection): VLM vs Helmbold | Helmbold: 1.699 /rad | VLM: 1.743 /rad | +2.62 % | ±15.0 % | PASS |
| 08_EXT | VLM rectangular wing AR=5 CLalpha vs Helmbold | Helmbold: 4.254 /rad | VLM: 4.114 /rad | -3.29 % | ±5.0 % | PASS |
